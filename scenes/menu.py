import pygame
from config import SCREEN_W, SCREEN_H, FPS
from core.utils import get_ip
from core.display import handle_display_event
from net.discovery import DiscoveryListener


class MenuScene:
    def __init__(self, screen, clock):
        self.screen = screen
        self.clock = clock
        self.running = True

        self.font = pygame.font.Font(None, 44)
        self.small_font = pygame.font.Font(None, 26)

        self.host_btn = pygame.Rect(SCREEN_W // 2 - 110, 200, 220, 52)
        self.join_btn = pygame.Rect(SCREEN_W // 2 - 110, 280, 220, 52)
        self.ip_box = pygame.Rect(SCREEN_W // 2 - 130, 360, 260, 40)
        self.ip_text = ""
        self.active = False

        self.scan_btn = pygame.Rect(SCREEN_W // 2 - 110, 412, 220, 38)
        self.discovery = None
        self.show_browser = False
        self.back_btn = pygame.Rect(SCREEN_W // 2 - 110, 620, 220, 40)

    def _enter_join(self, host_ip: str):
        if not host_ip:
            return
        self.running = False
        from scenes.char_select import CharSelectScene
        self.next_scene = CharSelectScene(self.screen, self.clock, is_host=False, host_ip=host_ip)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()

            if self.show_browser:
                if self.back_btn.collidepoint(mx, my):
                    self.show_browser = False
                    if self.discovery:
                        self.discovery.close()
                        self.discovery = None
                    return

                # Clickable discovered servers
                if self.discovery:
                    hosts = list(self.discovery.hosts.items())
                    y = 160
                    for i, (hid, info) in enumerate(hosts[:8]):
                        rect = pygame.Rect(SCREEN_W // 2 - 140, y + i * 48, 280, 40)
                        if rect.collidepoint(mx, my):
                            self._enter_join(info["ip"])
                            return

                # Manual join from IP box (Enter key) is handled in KEYDOWN
                return

            if self.host_btn.collidepoint(mx, my):
                self.running = False
                from scenes.char_select import CharSelectScene
                self.next_scene = CharSelectScene(self.screen, self.clock, is_host=True)
            elif self.join_btn.collidepoint(mx, my):
                self._enter_join(self.ip_text.strip())
            elif self.scan_btn.collidepoint(mx, my):
                self.show_browser = True
                if self.discovery is None:
                    self.discovery = DiscoveryListener()
            self.active = self.ip_box.collidepoint(mx, my)

        elif event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.ip_text = self.ip_text[:-1]
            elif event.key == pygame.K_RETURN:
                self._enter_join(self.ip_text.strip())
            else:
                if len(self.ip_text) < 15 and event.unicode.isprintable():
                    self.ip_text += event.unicode

    def _draw_browser(self):
        mx, my = pygame.mouse.get_pos()
        self.screen.fill((20, 20, 30))

        title = self.font.render("LAN SERVERS", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 80))

        if self.discovery:
            self.discovery.pump()
            hosts = list(self.discovery.hosts.items())
            y = 160
            for i, (hid, info) in enumerate(hosts[:8]):
                rect = pygame.Rect(SCREEN_W // 2 - 140, y + i * 48, 280, 40)
                hover = rect.collidepoint(mx, my)
                bg = (70, 70, 100) if hover else (50, 50, 70)
                pygame.draw.rect(self.screen, bg, rect, border_radius=6)

                name = info.get("name", "Unknown")
                players = info.get("players", "?")
                map_name = info.get("map", "")
                line = f"{name}  ({players}p)"
                t1 = self.small_font.render(line, True, (255, 255, 255))
                self.screen.blit(t1, (rect.x + 10, rect.y + 4))

                t2 = self.small_font.render(f"{info['ip']}:{info['port']}  {map_name}", True, (180, 180, 180))
                self.screen.blit(t2, (rect.x + 10, rect.y + 22))

            if not hosts:
                wait = self.small_font.render(
                    "Scanning... click SCAN again if nothing appears.", True, (150, 150, 150)
                )
                self.screen.blit(wait, (SCREEN_W // 2 - wait.get_width() // 2, 300))

        # Manual IP
        manual = self.small_font.render("Or enter IP manually:", True, (180, 180, 180))
        self.screen.blit(manual, (SCREEN_W // 2 - manual.get_width() // 2, 520))

        pygame.draw.rect(self.screen, (55, 55, 65), self.ip_box, border_radius=4)
        col = (255, 255, 255) if self.active else (180, 180, 180)
        ipt = self.small_font.render(self.ip_text or "192.168.x.x", True, col)
        self.screen.blit(ipt, (self.ip_box.x + 10, self.ip_box.y + 9))

        if self.active:
            pygame.draw.rect(self.screen, (255, 255, 255), self.ip_box, 2, border_radius=4)

        # Back button
        b_hover = self.back_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (140, 60, 60) if b_hover else (100, 60, 60), self.back_btn, border_radius=6)
        bt = self.small_font.render("BACK", True, (255, 255, 255))
        self.screen.blit(bt, (self.back_btn.centerx - bt.get_width() // 2, self.back_btn.centery - bt.get_height() // 2))

        hint = self.small_font.render("Make sure Windows Firewall allows LAN Arena.", True, (110, 110, 110))
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 680))

    def _draw_main(self):
        mx, my = pygame.mouse.get_pos()
        self.screen.fill((20, 20, 30))

        title = self.font.render("LAN ARENA", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 100))

        # Host button
        h_hover = self.host_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (100, 100, 180) if h_hover else (80, 80, 140), self.host_btn, border_radius=6)
        ht = self.small_font.render("HOST GAME", True, (255, 255, 255))
        self.screen.blit(ht, (self.host_btn.centerx - ht.get_width() // 2, self.host_btn.centery - ht.get_height() // 2))

        # Join button
        j_hover = self.join_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (100, 180, 100) if j_hover else (80, 140, 80), self.join_btn, border_radius=6)
        jt = self.small_font.render("JOIN GAME", True, (255, 255, 255))
        self.screen.blit(jt, (self.join_btn.centerx - jt.get_width() // 2, self.join_btn.centery - jt.get_height() // 2))

        # IP input
        pygame.draw.rect(self.screen, (55, 55, 65), self.ip_box, border_radius=4)
        col = (255, 255, 255) if self.active else (180, 180, 180)
        if self.active:
            pygame.draw.rect(self.screen, (255, 255, 255), self.ip_box, 2, border_radius=4)
        ipt = self.small_font.render(self.ip_text or "Enter host IP (e.g. 192.168.1.5)", True, col)
        self.screen.blit(ipt, (self.ip_box.x + 10, self.ip_box.y + 9))

        # Scan button
        s_hover = self.scan_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (100, 100, 120) if s_hover else (70, 70, 90), self.scan_btn, border_radius=4)
        st = self.small_font.render("SCAN LAN", True, (255, 255, 255))
        self.screen.blit(st, (self.scan_btn.centerx - st.get_width() // 2, self.scan_btn.centery - st.get_height() // 2))

        # IP hint
        local_ip = get_ip()
        lip = self.small_font.render(f"Your IP: {local_ip}", True, (150, 150, 150))
        self.screen.blit(lip, (SCREEN_W // 2 - lip.get_width() // 2, 480))

        hint = self.small_font.render("If hosting: click HOST. If joining: SCAN LAN or type IP.", True, (110, 110, 110))
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 520))

    def draw(self):
        if self.show_browser:
            self._draw_browser()
        else:
            self._draw_main()

    def run(self):
        self.next_scene = None
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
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
