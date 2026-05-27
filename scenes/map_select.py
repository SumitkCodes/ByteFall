import pygame
import math
from config import FPS
from core.maps import MAPS
from core.display import handle_display_event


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

    # Draw walls — skip border walls that extend outside the arena bounds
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
    def __init__(self, screen, clock, char_id: str = "sonny", username: str = "Player"):
        self.screen = screen
        self.clock = clock
        self.char_id = char_id
        self.username = username
        self.running = True

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 26)

        self.cards = []
        for map_id, m in MAPS.items():
            self.cards.append({"id": map_id, "map": m, "rect": pygame.Rect(0, 0, 0, 0)})

        self.back_btn = pygame.Rect(0, 0, 200, 48)
        self.selected = None
        self.grid_offset = 0.0
        self._pulse = 0.0

    def _layout(self, w, h):
        """Compute card positions dynamically."""
        cols = 2
        card_w = 290
        card_h = 160
        gap_x = 40
        gap_y = 70
        total_w = cols * card_w + (cols - 1) * gap_x
        rows = (len(self.cards) + cols - 1) // cols
        total_h = rows * card_h + (rows - 1) * gap_y
        start_x = w // 2 - total_w // 2
        # Keep grid below title — reserve 150px at top for title + gap
        start_y = max(150, (h - total_h) // 2)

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

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            for card in self.cards:
                if card["rect"].collidepoint(mx, my):
                    self.selected = card["id"]
                    self.running = False
                    from scenes.lobby import HostLobby
                    self.next_scene = HostLobby(self.screen, self.clock, self.selected, self.char_id, self.username)
                    return
            if self.back_btn.collidepoint(mx, my):
                self.running = False
                from scenes.menu import MenuScene
                self.next_scene = MenuScene(self.screen, self.clock)

    def draw(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()
        self._layout(w, h)

        # Background
        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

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
