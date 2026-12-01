import pygame
import math
import random
from config import SCREEN_W, SCREEN_H, FPS
from core.utils import get_ip
from core.display import handle_display_event
from net.discovery import DiscoveryListener
from core.characters import character_list
from render import _get_head
import os
from pathlib import Path


# ---------------------------------------------------------------------------
# Username persistence
# ---------------------------------------------------------------------------
_USERNAME_FILE = Path.home() / ".bytefall_username"


def _load_username() -> str:
    try:
        if _USERNAME_FILE.exists():
            return _USERNAME_FILE.read_text(encoding="utf-8").strip() or "Player"
    except OSError:
        pass
    return "Player"


def _save_username(name: str):
    try:
        _USERNAME_FILE.write_text(name.strip(), encoding="utf-8")
    except OSError as error:
        print(f"[PREFERENCES] Username was not saved: {error}")


# ---------------------------------------------------------------------------
# Floating background head with gentle orbital motion.
# ---------------------------------------------------------------------------
class FloatingHead:
    def __init__(self, char, rel_x, rel_y, size, orbit_rx, orbit_ry,
                 orbit_speed, bob_speed, bob_amp, depth, alpha=255):
        self.char = char
        self.rel_x = rel_x      # 0.0–1.0 home position fraction
        self.rel_y = rel_y
        self.size = size
        self.orbit_rx = orbit_rx
        self.orbit_ry = orbit_ry
        self.orbit_speed = orbit_speed
        self.bob_speed = bob_speed
        self.bob_amp = bob_amp
        self.depth = depth      # parallax multiplier
        self.alpha = alpha
        self.time = random.random() * 100
        self._home_x = 0
        self._home_y = 0

    def update(self, dt, screen_w, screen_h):
        self.time += dt
        self._home_x = self.rel_x * screen_w
        self._home_y = self.rel_y * screen_h

    @property
    def x(self):
        return self._home_x + math.cos(self.time * self.orbit_speed) * self.orbit_rx

    @property
    def y(self):
        bob = math.sin(self.time * self.bob_speed) * self.bob_amp
        return self._home_y + math.sin(self.time * self.orbit_speed * 0.6) * self.orbit_ry + bob

    def draw(self, screen, mouse_parallax):
        bx = self.x + mouse_parallax[0] * self.depth
        by = self.y + mouse_parallax[1] * self.depth

        # Soft radial glow with three thin rings.
        for r, alpha in ((self.size + 18, 12), (self.size + 10, 18), (self.size + 4, 25)):
            glow_color = (*self.char.color[:3], alpha)
            pygame.draw.ellipse(screen, glow_color,
                (bx - r, by - r, r * 2, r * 2), width=2)

        head = _get_head(self.char.id, self.size)
        if head:
            rect = head.get_rect(center=(bx, by))
            if self.alpha < 255:
                tmp = head.copy()
                tmp.set_alpha(self.alpha)
                screen.blit(tmp, rect)
            else:
                screen.blit(head, rect)
        else:
            # Fallback: colored circle with white border
            r = self.size // 2
            pygame.draw.ellipse(screen, self.char.color, (bx - r, by - r, self.size, self.size))
            pygame.draw.ellipse(screen, (255, 255, 255), (bx - r, by - r, self.size, self.size), width=2)


# ---------------------------------------------------------------------------
# UI Helpers
# ---------------------------------------------------------------------------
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


def _draw_input_field(screen, rect, text, font, active=False, placeholder="", cursor_visible=False):
    bg = (30, 30, 42)
    pygame.draw.rect(screen, bg, rect, border_radius=8)

    if active:
        border = (80, 180, 255)
        pygame.draw.rect(screen, border, rect, 2, border_radius=8)
        for i in range(2, 0, -1):
            glow_r = rect.inflate(i * 6, i * 6)
            gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
            pygame.draw.rect(gs, (80, 180, 255, 15), (0, 0, glow_r.w, glow_r.h), border_radius=10)
            screen.blit(gs, glow_r.topleft)
    else:
        border = (50, 50, 65)
        pygame.draw.rect(screen, border, rect, 2, border_radius=8)

    col = (255, 255, 255) if text else (100, 100, 115)
    display = text if text else placeholder
    txt = font.render(display, True, col)
    text_x = rect.x + 14
    text_y = rect.centery - txt.get_height() // 2
    screen.blit(txt, (text_x, text_y))

    if active and cursor_visible:
        cursor_x = text_x + txt.get_width() + 1
        cursor_y1 = text_y + 2
        cursor_y2 = text_y + txt.get_height() - 2
        pygame.draw.line(screen, (255, 255, 255), (cursor_x, cursor_y1), (cursor_x, cursor_y2), 2)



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


# ---------------------------------------------------------------------------
# Main Menu Scene
# ---------------------------------------------------------------------------
class MenuScene:
    def __init__(self, screen, clock):
        self.screen = screen
        self.clock = clock
        self.running = True

        # Fonts
        self.title_font = pygame.font.Font(None, 110)
        self.tag_font = pygame.font.Font(None, 32)
        self.btn_font = pygame.font.Font(None, 42)
        self.small_font = pygame.font.Font(None, 26)

        # Background heads orbit near fixed positions.
        chars = character_list()
        self.heads = self._build_heads(chars)
        self.grid_offset = 0.0

        # Username
        self.username = _load_username()
        self.username_box = pygame.Rect(0, 0, 280, 44)
        self.username_active = False

        # Layout rects
        self.host_btn = pygame.Rect(0, 0, 240, 64)
        self.join_btn = pygame.Rect(0, 0, 240, 64)

        # Browser state
        self.discovery = None
        self.show_browser = False
        self.back_btn = pygame.Rect(0, 0, 200, 44)
        self.manual_ip = ""
        self.manual_active = False
        self.manual_ip_box = pygame.Rect(0, 0, 220, 36)
        self.manual_join_btn = pygame.Rect(0, 0, 100, 36)

    def _build_heads(self, chars):
        """6 heads in fixed orbit positions around the title."""
        configs = [
            # char, rel_x, rel_y, size, orbit_x, orbit_y, orbit_spd, bob_spd, bob_amp, depth, alpha
            # Pushed inward so heads don't clip at screen edges
            (0, 0.14, 0.20, 70,  20,  12, 0.35, 1.2,  8, 0.85, 210),
            (1, 0.42, 0.14, 38,  14,   8, 0.50, 1.8,  5, 0.45, 150),
            (2, 0.78, 0.18, 55,  18,  10, 0.40, 1.5,  6, 0.65, 180),
            (3, 0.13, 0.74, 65,  22,  12, 0.38, 1.3,  9, 0.75, 190),
            (4, 0.45, 0.80, 35,  12,   6, 0.55, 2.0,  4, 0.35, 130),
            (5, 0.79, 0.72, 60,  18,  10, 0.42, 1.4,  7, 0.55, 180),
        ]
        heads = []
        for ci, rx, ry, sz, orx, ory, ospd, bspd, ba, d, a in configs:
            char = chars[ci % len(chars)]
            heads.append(FloatingHead(char, rx, ry, sz, orx, ory, ospd, bspd, ba, d, a))
        return heads

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def _enter_join(self, host_ip: str):
        if not host_ip:
            return
        _save_username(self.username)
        self.running = False
        from scenes.char_select import CharSelectScene
        self.next_scene = CharSelectScene(self.screen, self.clock, is_host=False, host_ip=host_ip, username=self.username)

    def _open_browser(self):
        self.show_browser = True
        if self.discovery is None:
            self.discovery = DiscoveryListener()

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()

            if self.show_browser:
                if self.back_btn.collidepoint(mx, my):
                    self.show_browser = False
                    self.manual_ip = ""
                    self.manual_active = False
                    if self.discovery:
                        self.discovery.close()
                        self.discovery = None
                    return
                if self.discovery:
                    hosts = list(self.discovery.hosts.items())
                    y = 160
                    for i, (hid, info) in enumerate(hosts[:8]):
                        rect = pygame.Rect(self.screen.get_width() // 2 - 160, y + i * 56, 320, 48)
                        if rect.collidepoint(mx, my):
                            self._enter_join(info["ip"])
                            return
                self.manual_active = self.manual_ip_box.collidepoint(mx, my)
                if self.manual_join_btn.collidepoint(mx, my) and self.manual_ip.strip():
                    self._enter_join(self.manual_ip.strip())
                return

            self.username_active = self.username_box.collidepoint(mx, my)
            if self.host_btn.collidepoint(mx, my):
                _save_username(self.username)
                self.running = False
                from scenes.char_select import CharSelectScene
                self.next_scene = CharSelectScene(self.screen, self.clock, is_host=True, username=self.username)
            elif self.join_btn.collidepoint(mx, my):
                self._open_browser()

        elif event.type == pygame.KEYDOWN:
            if self.username_active:
                if event.key == pygame.K_BACKSPACE:
                    self.username = self.username[:-1]
                elif event.key == pygame.K_RETURN:
                    self.username_active = False
                else:
                    if len(self.username) < 14 and event.unicode.isprintable():
                        self.username += event.unicode
            elif self.manual_active:
                if event.key == pygame.K_BACKSPACE:
                    self.manual_ip = self.manual_ip[:-1]
                elif event.key == pygame.K_RETURN and self.manual_ip.strip():
                    self._enter_join(self.manual_ip.strip())
                else:
                    if len(self.manual_ip) < 15 and event.unicode.isprintable():
                        self.manual_ip += event.unicode

    # ------------------------------------------------------------------
    # Draw main menu.
    # ------------------------------------------------------------------
    def _layout_main(self, w, h):
        cx = w // 2
        self.username_box.center = (cx, h // 2 - 20)
        self.host_btn.center = (cx - 140, h // 2 + 70)
        self.join_btn.center = (cx + 140, h // 2 + 70)

    def _draw_main(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()
        self._layout_main(w, h)

        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        # Mouse parallax
        cx, cy = w // 2, h // 2
        ppx = (mx - cx) / max(cx, 1) * 20
        ppy = (my - cy) / max(cy, 1) * 20

        for head in self.heads:
            head.draw(self.screen, (ppx, ppy))

        panel = pygame.Rect(cx - 340, h // 2 - 96, 680, 245)
        pygame.draw.rect(self.screen, (17, 25, 38), panel, border_radius=14)
        pygame.draw.rect(self.screen, (48, 91, 116), panel, 2, border_radius=14)
        pygame.draw.line(self.screen, (75, 210, 230), (panel.left + 22, panel.top), (panel.left + 148, panel.top), 3)
        pygame.draw.line(self.screen, (75, 210, 230), (panel.right - 148, panel.bottom), (panel.right - 22, panel.bottom), 3)

        # Title
        title_text = "BYTEFALL"
        title_surf = self.title_font.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = h // 2 - 190
        for r in range(8, 0, -2):
            alpha = max(10, int(80 - r * 8))
            shadow = self.title_font.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))
        pygame.draw.line(self.screen, (43, 91, 115), (tx, ty + title_surf.get_height() + 7),
                         (tx + title_surf.get_width(), ty + title_surf.get_height() + 7), 2)

        # Username field
        label = self.small_font.render("Your Name:", True, (195, 205, 220))
        self.screen.blit(label, (self.username_box.x, self.username_box.y - 22))
        cursor_vis = (pygame.time.get_ticks() // 530) % 2 == 0
        _draw_input_field(self.screen, self.username_box, self.username, self.small_font,
                         active=self.username_active, placeholder="Enter your name...",
                         cursor_visible=cursor_vis)

        # Buttons
        h_hover = self.host_btn.collidepoint(mx, my)
        j_hover = self.join_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.host_btn, "HOST GAME", self.btn_font,
                         (50, 160, 60), (80, 255, 100), hover=h_hover)
        _draw_glow_button(self.screen, self.join_btn, "JOIN GAME", self.btn_font,
                         (30, 100, 200), (60, 160, 255), hover=j_hover)

        # IP hint
        local_ip = get_ip()
        credit = self.small_font.render("Game Made by LAYERFIVE", True, (190, 210, 225))
        self.screen.blit(credit, credit.get_rect(midbottom=(w // 2, h - 16)))
        lip = self.small_font.render(f"Your IP: {local_ip}", True, (155, 175, 195))
        self.screen.blit(lip, (w - lip.get_width() - 18, h - 28))

    # ------------------------------------------------------------------
    # Draw server browser.
    # ------------------------------------------------------------------
    def _draw_browser(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()

        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        # Title
        title = self.title_font.render("LAN SERVERS", True, (255, 255, 255))
        tx = w // 2 - title.get_width() // 2
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.title_font.render("LAN SERVERS", True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, 72 + r))
        self.screen.blit(title, (tx, 72))

        # Server list
        server_area_top = 155
        server_area_height = 280
        if self.discovery:
            self.discovery.pump()
            hosts = list(self.discovery.hosts.items())
            y = server_area_top
            for i, (hid, info) in enumerate(hosts[:6]):
                rect = pygame.Rect(w // 2 - 160, y + i * 56, 320, 48)
                hover = rect.collidepoint(mx, my)

                if hover:
                    for j in range(3, 0, -1):
                        glow_r = rect.inflate(j * 6, j * 6)
                        gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
                        pygame.draw.rect(gs, (60, 160, 255, 18), (0, 0, glow_r.w, glow_r.h), border_radius=10)
                        self.screen.blit(gs, glow_r.topleft)

                bg = (35, 38, 55) if hover else (25, 27, 40)
                pygame.draw.rect(self.screen, bg, rect, border_radius=8)
                border = (80, 140, 220) if hover else (45, 48, 65)
                pygame.draw.rect(self.screen, border, rect, 2, border_radius=8)

                name = info.get("name", "Unknown")
                players = info.get("players", "?")
                map_name = info.get("map", "")
                line = f"{name}  ({players}p)"
                t1 = self.small_font.render(line, True, (255, 255, 255))
                self.screen.blit(t1, (rect.x + 14, rect.y + 6))

                t2 = self.small_font.render(f"{info['ip']}:{info['port']}  {map_name}", True, (185, 200, 215))
                self.screen.blit(t2, (rect.x + 14, rect.y + 26))

            if not hosts:
                wait = self.small_font.render("Scanning your local network...", True, (205, 215, 225))
                self.screen.blit(wait, (w // 2 - wait.get_width() // 2, 250))
                hint = self.small_font.render("Make sure the host is on the same Wi-Fi.", True, (175, 195, 210))
                self.screen.blit(hint, (w // 2 - hint.get_width() // 2, 280))

        # --- Manual IP section ---
        sep_y = server_area_top + server_area_height + 20
        manual = self.small_font.render("Or enter an IP address manually:", True, (150, 150, 165))
        self.screen.blit(manual, (w // 2 - manual.get_width() // 2, sep_y))

        self.manual_ip_box.center = (w // 2 - 60, sep_y + 40)
        cursor_vis = (pygame.time.get_ticks() // 530) % 2 == 0
        _draw_input_field(self.screen, self.manual_ip_box, self.manual_ip, self.small_font,
                         active=self.manual_active, placeholder="192.168.x.x",
                         cursor_visible=cursor_vis)

        self.manual_join_btn.center = (w // 2 + 100, sep_y + 40)
        j_hover = self.manual_join_btn.collidepoint(mx, my)
        can_join = bool(self.manual_ip.strip())
        join_col = (50, 140, 60) if can_join else (40, 40, 50)
        join_glow = (80, 220, 100) if can_join else (60, 60, 60)
        _draw_glow_button(self.screen, self.manual_join_btn, "JOIN", self.small_font,
                         join_col, join_glow, hover=j_hover and can_join)

        # Back button
        self.back_btn.center = (w // 2, h - 70)
        b_hover = self.back_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.back_btn, "BACK", self.btn_font,
                         (120, 50, 50), (255, 80, 80), hover=b_hover)

        # Hint
        hint = self.small_font.render("Allow UDP ports 5554 and 5555 on the local network.", True, (160, 180, 200))
        self.screen.blit(hint, (w // 2 - hint.get_width() // 2, h - 28))

    def draw(self):
        if self.show_browser:
            self._draw_browser()
        else:
            self._draw_main()

    # ------------------------------------------------------------------
    # Loop
    # ------------------------------------------------------------------
    def run(self):
        self.next_scene = None
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.grid_offset += 8 * dt

            w, h = self.screen.get_size()
            for head in self.heads:
                head.update(dt, w, h)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return None
                if handle_display_event(event):
                    self.screen = pygame.display.get_surface()
                self.handle_event(event)
            self.draw()
            pygame.display.flip()
        if self.discovery:
            self.discovery.close()
        return self.next_scene
