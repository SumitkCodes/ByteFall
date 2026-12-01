import pygame
import math
from config import FPS
from core.characters import character_list
from core.display import handle_display_event
from render import _get_head


# ---------------------------------------------------------------------------
# UI helpers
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
# Character Select Scene
# ---------------------------------------------------------------------------
class CharSelectScene:
    def __init__(self, screen, clock, is_host: bool, host_ip: str = None, username: str = "Player"):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.is_host = is_host
        self.host_ip = host_ip
        self.username = username

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 22)
        self.font_tiny = pygame.font.Font(None, 18)

        chars = character_list()
        self.cards = [{"char": ch, "rect": pygame.Rect(0, 0, 0, 0)} for ch in chars]
        self.selected_idx = 0
        self.skin = 0
        self.skin_buttons = [pygame.Rect(0, 0, 78, 30) for _ in range(3)]

        self.confirm_btn = pygame.Rect(0, 0, 220, 56)
        self.back_btn = pygame.Rect(0, 0, 200, 48)
        self.grid_offset = 0.0
        self._pulse = 0.0

    def _layout(self, w, h):
        """Center the whole UI block vertically."""
        card_w = 160
        card_h = 240
        card_gap = 22
        total_cards_w = len(self.cards) * card_w + (len(self.cards) - 1) * card_gap

        title_h = 55
        title_gap = 35
        cards_h = card_h
        cards_to_buttons = 82
        confirm_h = 56
        btn_gap = 14
        back_h = 48
        block_h = title_h + title_gap + cards_h + cards_to_buttons + confirm_h + btn_gap + back_h

        block_top = max(40, h // 2 - block_h // 2)

        title_y = block_top
        cards_y = title_y + title_h + title_gap
        confirm_y = cards_y + cards_h + cards_to_buttons
        back_y = confirm_y + confirm_h + btn_gap

        start_x = w // 2 - total_cards_w // 2
        for i, card in enumerate(self.cards):
            card["rect"] = pygame.Rect(start_x + i * (card_w + card_gap), cards_y, card_w, card_h)

        for index, button in enumerate(self.skin_buttons):
            button.center = (w // 2 - 94 + index * 94, cards_y + card_h + 39)

        self.confirm_btn.center = (w // 2, confirm_y + confirm_h // 2)
        self.back_btn.center = (w // 2, back_y + back_h // 2)

    def _draw_card(self, card, selected, hover, pulse):
        rect = card["rect"]
        ch = card["char"]
        screen = self.screen

        if selected:
            glow_alpha = int(25 + math.sin(pulse) * 12)
            for r in range(14, 0, -4):
                gs = pygame.Surface((rect.w + r * 2, rect.h + r * 2), pygame.SRCALPHA)
                pygame.draw.rect(gs, (*ch.color[:3], glow_alpha),
                                 (0, 0, rect.w + r * 2, rect.h + r * 2), border_radius=14)
                screen.blit(gs, (rect.x - r, rect.y - r))
        elif hover:
            for r in range(8, 0, -4):
                gs = pygame.Surface((rect.w + r * 2, rect.h + r * 2), pygame.SRCALPHA)
                pygame.draw.rect(gs, (*ch.color[:3], 12),
                                 (0, 0, rect.w + r * 2, rect.h + r * 2), border_radius=14)
                screen.blit(gs, (rect.x - r, rect.y - r))

        bg = (28, 28, 40) if selected else (22, 22, 32)
        pygame.draw.rect(screen, bg, rect, border_radius=12)

        border_col = ch.color if selected else ((55, 55, 70) if hover else (40, 40, 55))
        pygame.draw.rect(screen, border_col, rect, 3, border_radius=12)

        # Head sprite
        head_size = 60
        head = _get_head(ch.id, head_size, self.skin if selected else 0)
        head_y = rect.y + 14
        if head:
            hr = head.get_rect(center=(rect.centerx, head_y + head_size // 2))
            screen.blit(head, hr)
        else:
            r = head_size // 2
            pygame.draw.ellipse(screen, ch.color,
                                (rect.centerx - r, head_y, head_size, head_size))
            pygame.draw.ellipse(screen, (255, 255, 255),
                                (rect.centerx - r, head_y, head_size, head_size), width=2)

        # Name
        y_cursor = head_y + head_size + 10
        name = self.font_medium.render(ch.name, True, (255, 255, 255))
        screen.blit(name, (rect.centerx - name.get_width() // 2, y_cursor))
        y_cursor += name.get_height() + 6

        # Ability name
        ab_name = self.font_small.render(ch.ability_name, True, ch.color)
        screen.blit(ab_name, (rect.centerx - ab_name.get_width() // 2, y_cursor))
        y_cursor += ab_name.get_height() + 4

        # Ability desc (tiny font, word-wrapped to card width)
        desc_color = (188, 198, 215)
        desc_lines = self._wrap_text(ch.ability_desc, self.font_tiny, rect.w - 16)
        for line in desc_lines:
            line_surf = self.font_tiny.render(line, True, desc_color)
            screen.blit(line_surf, (rect.centerx - line_surf.get_width() // 2, y_cursor))
            y_cursor += line_surf.get_height() + 2

        if selected:
            ready = self.font_small.render("SELECTED", True, (100, 255, 100))
            screen.blit(ready, (rect.centerx - ready.get_width() // 2, rect.bottom - 22))

    def _wrap_text(self, text, font, max_width):
        """Simple word wrap for descriptions."""
        words = text.split()
        lines = []
        current = ""
        for word in words:
            test = current + (" " if current else "") + word
            if font.size(test)[0] <= max_width:
                current = test
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines if lines else [text]

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()
            for i, card in enumerate(self.cards):
                if card["rect"].collidepoint(mx, my):
                    self.selected_idx = i
            for i, button in enumerate(self.skin_buttons):
                if button.collidepoint(mx, my):
                    self.skin = i
            if self.confirm_btn.collidepoint(mx, my):
                self._confirm()
            if self.back_btn.collidepoint(mx, my):
                self.running = False
                from scenes.menu import MenuScene
                self.next_scene = MenuScene(self.screen, self.clock)
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                step = -1 if event.key == pygame.K_LEFT else 1
                self.selected_idx = (self.selected_idx + step) % len(self.cards)
            elif pygame.K_1 <= event.key <= pygame.K_6:
                self.selected_idx = event.key - pygame.K_1
            elif event.key == pygame.K_TAB:
                self.skin = (self.skin + 1) % 3
            elif event.key == pygame.K_RETURN:
                self._confirm()

    def _confirm(self):
        char_id = self.cards[self.selected_idx]["char"].id
        self.running = False
        if self.is_host:
            from scenes.map_select import MapSelectScene
            self.next_scene = MapSelectScene(self.screen, self.clock, char_id, self.username, self.skin)
        else:
            from scenes.lobby import ClientLobby
            self.next_scene = ClientLobby(self.screen, self.clock, self.host_ip, char_id, self.username, self.skin)

    def draw(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()
        self._layout(w, h)

        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        # Title
        title_text = "SELECT YOUR CHARACTER"
        title_surf = self.font_large.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = self.cards[0]["rect"].top - 78
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.font_large.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))

        # Cards
        for i, card in enumerate(self.cards):
            hover = card["rect"].collidepoint(mx, my)
            selected = i == self.selected_idx
            self._draw_card(card, selected, hover, self._pulse)

        labels = ("DARK", "STEEL", "LIGHT")
        small_label = self.font_small.render("SUIT COLOR", True, (205, 219, 233))
        self.screen.blit(small_label, small_label.get_rect(midright=(self.skin_buttons[0].left - 14, self.skin_buttons[0].centery)))
        for i, button in enumerate(self.skin_buttons):
            chosen = i == self.skin
            pygame.draw.rect(self.screen, (31, 43, 60) if i == 0 else (76, 89, 108) if i == 1 else (190, 205, 217), button, border_radius=6)
            pygame.draw.rect(self.screen, (100, 230, 245) if chosen else (95, 110, 130), button, 2, border_radius=6)
            label_color = (240, 250, 255) if i < 2 else (15, 25, 35)
            label = self.font_tiny.render(labels[i], True, label_color)
            self.screen.blit(label, label.get_rect(center=button.center))

        # Buttons
        c_hover = self.confirm_btn.collidepoint(mx, my)
        b_hover = self.back_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.confirm_btn, "CONFIRM", self.font_medium,
                         (50, 160, 60), (80, 255, 100), hover=c_hover)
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
