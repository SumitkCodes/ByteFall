import pygame
import math
from config import FPS
from core.maps import MAPS
from core.display import handle_display_event
from core.mapgen import MapGenerator, GenConfig


# ---------------------------------------------------------------------------
# UI helpers (shared style)
# ---------------------------------------------------------------------------
def _draw_bg_grid(screen, offset):
    w, h = screen.get_size()
    spacing = 60
    ox = int(offset) % spacing
    oy = int(offset * 0.7) % spacing
    col = (32, 32, 48)
    x = -spacing + ox
    while x < w + spacing:
        pygame.draw.line(screen, col, (x, 0), (x, h))
        x += spacing
    y = -spacing + oy
    while y < h + spacing:
        pygame.draw.line(screen, col, (0, y), (w, y))
        y += spacing


def _draw_glow_button(screen, rect, text, font, base_color, glow_color, hover=False):
    if hover:
        for i in range(3, 0, -1):
            glow_r = rect.inflate(i * 6, i * 6)
            alpha = max(8, int(45 - i * 10))
            gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
            pygame.draw.rect(gs, (*glow_color[:3], alpha), (0, 0, glow_r.w, glow_r.h), border_radius=12)
            screen.blit(gs, glow_r.topleft)

    pygame.draw.rect(screen, base_color, rect, border_radius=10)
    border = tuple(min(255, c + 50) for c in base_color[:3])
    pygame.draw.rect(screen, border, rect, 2, border_radius=10)

    txt = font.render(text, True, (255, 255, 255))
    screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


# ---------------------------------------------------------------------------
# Map preview renderer
# ---------------------------------------------------------------------------
def _draw_map_preview(screen, rect, walls, spawns, selected=False, hover=False):
    """Draw a mini map preview inside a card."""
    # Card background
    bg = (25, 25, 38) if not selected else (30, 32, 48)
    pygame.draw.rect(screen, bg, rect, border_radius=12)

    # Border
    if selected:
        border_col = (80, 180, 255)
        for i in range(3, 0, -1):
            glow_r = rect.inflate(i * 6, i * 6)
            gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
            pygame.draw.rect(gs, (80, 180, 255, 20), (0, 0, glow_r.w, glow_r.h), border_radius=14)
            screen.blit(gs, glow_r.topleft)
    elif hover:
        border_col = (100, 100, 140)
    else:
        border_col = (45, 45, 60)
    pygame.draw.rect(screen, border_col, rect, 3, border_radius=12)

    # Inner preview area
    pad = 14
    inner = pygame.Rect(rect.x + pad, rect.y + pad, rect.w - pad * 2, rect.h - pad * 2)
    arena_w, arena_h = 1280, 720
    scale_x = inner.w / arena_w
    scale_y = inner.h / arena_h

    # Draw walls; skip border walls outside the arena bounds.
    for w in walls:
        if w[0] < 0 or w[1] < 0 or w[0] + w[2] > 1280 or w[1] + w[3] > 720:
            continue  # skip border / out-of-bounds walls
        wx = int(inner.x + w[0] * scale_x)
        wy = int(inner.y + w[1] * scale_y)
        ww = max(3, int(w[2] * scale_x))
        wh = max(3, int(w[3] * scale_y))
        pygame.draw.rect(screen, (65, 65, 85), (wx, wy, ww, wh), border_radius=2)
        pygame.draw.rect(screen, (85, 85, 110), (wx, wy, ww, wh), 1, border_radius=2)

    # Draw spawn points as small colored dots (on top of walls)
    spawn_cols = [(0, 255, 255), (255, 0, 128), (50, 255, 50), (255, 200, 0), (255, 80, 80), (180, 100, 255)]
    for i, (sx, sy) in enumerate(spawns):
        px = int(inner.x + sx * scale_x)
        py = int(inner.y + sy * scale_y)
        col = spawn_cols[i % len(spawn_cols)]
        # Outer dark ring for contrast
        pygame.draw.circle(screen, (12, 12, 18), (px, py), 5)
        pygame.draw.circle(screen, col, (px, py), 4)
        pygame.draw.circle(screen, (255, 255, 255), (px, py), 4, width=1)


# ---------------------------------------------------------------------------
# Map Select Scene
# ---------------------------------------------------------------------------
class MapSelectScene:
    def __init__(self, screen, clock, char_id: str = "vector", username: str = "Player", skin: int = 0):
        self.screen = screen
        self.clock = clock
        self.char_id = char_id
        self.username = username
        self.skin = skin
        self.running = True

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 26)

        self.cards = []
        for map_id, m in MAPS.items():
            self.cards.append({"id": map_id, "map": m, "rect": pygame.Rect(0, 0, 0, 0)})
        # Add the procedural generator card
        self.cards.append({"id": "__generate__", "map": None, "rect": pygame.Rect(0, 0, 0, 0)})

        self.back_btn = pygame.Rect(0, 0, 200, 48)
        self.selected = None
        self.error = ""
        self.grid_offset = 0.0
        self._pulse = 0.0

        # Generator mode state
        self.generator_mode = False
        self.gen_config = GenConfig()
        self.generated_map = None
        self.gen_seed = 0
        self.gen_preview_rect = pygame.Rect(0, 0, 0, 0)
        self.gen_reroll_btn = pygame.Rect(0, 0, 140, 42)
        self.gen_play_btn = pygame.Rect(0, 0, 140, 42)
        self.gen_back_btn = pygame.Rect(0, 0, 140, 42)
        # Option button rects: created lazily in layout
        self._gen_option_rects = {}  # key -> list of rects

    def _layout(self, w, h):
        if self.generator_mode:
            self._layout_generator(w, h)
            return

        """Compute card positions dynamically."""
        # Use 3 columns when we have 5+ cards so nothing goes offscreen
        cols = 3 if len(self.cards) >= 5 else 2
        card_w = 260 if cols == 3 else 290
        card_h = 145 if cols == 3 else 160
        gap_x = 30 if cols == 3 else 40
        gap_y = 55 if cols == 3 else 70
        total_w = cols * card_w + (cols - 1) * gap_x
        rows = (len(self.cards) + cols - 1) // cols
        total_h = rows * card_h + (rows - 1) * gap_y
        start_x = w // 2 - total_w // 2
        # Reserve 140px above the grid for the title.
        start_y = max(140, (h - total_h) // 2)

        for i, card in enumerate(self.cards):
            col = i % cols
            row = i // cols
            card["rect"] = pygame.Rect(
                start_x + col * (card_w + gap_x),
                start_y + row * (card_h + gap_y),
                card_w, card_h
            )

        # Back button below the grid
        grid_bottom = start_y + rows * (card_h + gap_y) - gap_y
        self.back_btn.center = (w // 2, min(h - 35, grid_bottom + 55))

    def _layout_generator(self, w, h):
        """Layout for procedural generator mode."""
        # Preview: left side, large
        prev_w = 720
        prev_h = 405
        self.gen_preview_rect = pygame.Rect(40, 130, prev_w, prev_h)

        # Controls panel on the right
        panel_x = self.gen_preview_rect.right + 35
        panel_w = w - panel_x - 40
        panel_top = 130

        # Build option rows
        options = [
            ("size", ["small", "medium", "large"]),
            ("symmetry", ["none", "horizontal", "vertical", "both"]),
            ("density", ["sparse", "normal", "dense"]),
            ("spawn_spread", ["corners", "spread", "random"]),
        ]
        self._gen_option_rects = {}
        btn_h = 34
        btn_gap = 6
        row_h = 52
        for i, (key, vals) in enumerate(options):
            row_y = panel_top + i * row_h
            rects = []
            # Option buttons span the panel width
            total_btn_w = panel_w
            btn_w = (total_btn_w - (len(vals) - 1) * btn_gap) // len(vals)
            for j, val in enumerate(vals):
                r = pygame.Rect(panel_x + j * (btn_w + btn_gap), row_y + 18, btn_w, btn_h)
                rects.append((val, r))
            self._gen_option_rects[key] = rects

        # Action buttons below preview
        btn_y = self.gen_preview_rect.bottom + 30
        self.gen_reroll_btn.center = (w // 2 - 160, btn_y)
        self.gen_play_btn.center = (w // 2, btn_y)
        self.gen_back_btn.center = (w // 2 + 160, btn_y)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()
            if self.generator_mode:
                self._handle_generator_click(mx, my)
                return
            for card in self.cards:
                if card["rect"].collidepoint(mx, my):
                    if card["id"] == "__generate__":
                        self._enter_generator_mode()
                        return
                    self._start_host(card["id"])
                    return
            if self.back_btn.collidepoint(mx, my):
                self.running = False
                from scenes.menu import MenuScene
                self.next_scene = MenuScene(self.screen, self.clock)

    def _start_host(self, map_id):
        try:
            from scenes.host_arena import HostArena
            next_scene = HostArena(self.screen, self.clock, map_id, self.char_id, username=self.username, skin=self.skin)
        except OSError as error:
            self.error = f"Could not host: {error}. Close the other BYTEFALL host and try again."
            return False
        self.error = ""
        self.selected = map_id
        self.next_scene = next_scene
        self.running = False
        return True

    def draw(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()
        self._layout(w, h)

        # Background
        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        if self.generator_mode:
            self._draw_generator(mx, my)
            return

        # Title
        title_text = "SELECT MAP"
        title_surf = self.font_large.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = 55
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.font_large.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))

        # Cards
        for card in self.cards:
            hover = card["rect"].collidepoint(mx, my)
            selected = card["id"] == self.selected
            if card["id"] == "__generate__":
                self._draw_generate_card(card["rect"], hover=hover, selected=selected)
                continue

            _draw_map_preview(self.screen, card["rect"], card["map"].walls,
                             card["map"].spawns, selected=selected, hover=hover)

            # Map name below card
            name = self.font_medium.render(card["map"].name, True, (255, 255, 255))
            self.screen.blit(name,
                (card["rect"].centerx - name.get_width() // 2, card["rect"].bottom + 8))

            if hover:
                hint = self.font_small.render("Click to host", True, (140, 180, 255))
                self.screen.blit(hint,
                    (card["rect"].centerx - hint.get_width() // 2, card["rect"].bottom + 28))

        # Back button
        b_hover = self.back_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.back_btn, "BACK", self.font_medium,
                         (120, 50, 50), (255, 80, 80), hover=b_hover)
        if self.error:
            error = self.font_small.render(self.error, True, (255, 100, 110))
            self.screen.blit(error, error.get_rect(center=(w // 2, h - 16)))

    # ------------------------------------------------------------------
    # Generator UI helpers
    # ------------------------------------------------------------------
    def _enter_generator_mode(self):
        self.generator_mode = True
        self.gen_seed = pygame.time.get_ticks()
        self._regenerate()

    def _exit_generator_mode(self):
        self.generator_mode = False
        self.generated_map = None

    def _regenerate(self):
        self.gen_seed += 1
        gen = MapGenerator(config=self.gen_config, seed=self.gen_seed)
        self.generated_map = gen.generate()

    def _handle_generator_click(self, mx, my):
        # Option buttons
        for key, rects in self._gen_option_rects.items():
            for val, r in rects:
                if r.collidepoint(mx, my):
                    setattr(self.gen_config, key, val)
                    self._regenerate()
                    return
        # Action buttons
        if self.gen_reroll_btn.collidepoint(mx, my):
            self._regenerate()
        elif self.gen_play_btn.collidepoint(mx, my) and self.generated_map:
            # Inject into MAPS so the authoritative host arena can resolve it
            map_id = f"gen_{self.gen_seed}"
            from core.maps import MAPS
            MAPS[map_id] = self.generated_map
            self._start_host(map_id)
        elif self.gen_back_btn.collidepoint(mx, my):
            self._exit_generator_mode()

    def _draw_generate_card(self, rect, hover=False, selected=False):
        """The special '+ Generate' card in the normal grid."""
        bg = (28, 28, 42) if not selected else (30, 32, 48)
        pygame.draw.rect(self.screen, bg, rect, border_radius=12)

        if selected:
            border_col = (80, 180, 255)
            for i in range(3, 0, -1):
                glow_r = rect.inflate(i * 6, i * 6)
                gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
                pygame.draw.rect(gs, (80, 180, 255, 20), (0, 0, glow_r.w, glow_r.h), border_radius=14)
                self.screen.blit(gs, glow_r.topleft)
        elif hover:
            border_col = (100, 100, 140)
        else:
            border_col = (45, 45, 60)
        pygame.draw.rect(self.screen, border_col, rect, 3, border_radius=12)

        # Big plus icon
        cx, cy = rect.center
        col = (120, 220, 120) if hover else (80, 160, 80)
        pygame.draw.line(self.screen, col, (cx - 18, cy), (cx + 18, cy), 4)
        pygame.draw.line(self.screen, col, (cx, cy - 18), (cx, cy + 18), 4)

        label = self.font_medium.render("GENERATE", True, col)
        self.screen.blit(label, (rect.centerx - label.get_width() // 2, rect.bottom - 36))

        if hover:
            hint = self.font_small.render("Procedural map", True, (140, 180, 255))
            self.screen.blit(hint,
                (rect.centerx - hint.get_width() // 2, rect.bottom + 28))

    def _draw_generator(self, mx, my):
        w, h = self.screen.get_size()

        # Title
        title_text = "GENERATE MAP"
        title_surf = self.font_large.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = 55
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.font_large.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))

        # Large preview
        if self.generated_map:
            _draw_map_preview(
                self.screen, self.gen_preview_rect,
                self.generated_map.walls, self.generated_map.spawns,
                selected=True, hover=False
            )

        # Controls panel
        panel_x = self.gen_preview_rect.right + 35
        panel_w = w - panel_x - 40
        labels = {
            "size": "Map Size",
            "symmetry": "Symmetry",
            "density": "Cover Density",
            "spawn_spread": "Spawn Spread",
        }
        for key, rects in self._gen_option_rects.items():
            # Label
            lbl = self.font_small.render(labels[key], True, (160, 160, 180))
            self.screen.blit(lbl, (panel_x, rects[0][1].y - 18))
            current_val = getattr(self.gen_config, key)
            for val, r in rects:
                is_current = val == current_val
                hover = r.collidepoint(mx, my)
                base = (55, 120, 180) if is_current else (40, 40, 55)
                glow = (80, 180, 255) if is_current else (70, 70, 90)
                if hover and not is_current:
                    base = (55, 55, 75)
                    glow = (90, 90, 120)
                _draw_glow_button(self.screen, r, val.title(), self.font_small,
                                 base, glow, hover=hover)

        # Hint
        hint = self.font_small.render("Click any option to regenerate instantly", True, (110, 110, 130))
        self.screen.blit(hint, (panel_x, self.gen_preview_rect.bottom - 18))

        # Action buttons
        rr_hover = self.gen_reroll_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.gen_reroll_btn, "REROLL", self.font_medium,
                         (70, 70, 90), (140, 140, 180), hover=rr_hover)

        p_hover = self.gen_play_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.gen_play_btn, "PLAY", self.font_medium,
                         (50, 160, 60), (80, 255, 100), hover=p_hover)

        b_hover = self.gen_back_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.gen_back_btn, "BACK", self.font_medium,
                         (120, 50, 50), (255, 80, 80), hover=b_hover)

    def run(self):
        self.next_scene = None
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.grid_offset += 6 * dt
            self._pulse += 3 * dt

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return None
                if handle_display_event(event):
                    self.screen = pygame.display.get_surface()
                self.handle_event(event)
            self.draw()
            pygame.display.flip()
        return self.next_scene
