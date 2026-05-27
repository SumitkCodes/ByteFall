import pygame
from config import SCREEN_W, SCREEN_H, FPS
from core.utils import get_ip


class MenuScene:
    def __init__(self, screen, clock):
        self.screen = screen
        self.clock = clock
        self.running = True

        self.font = pygame.font.Font(None, 44)
        self.small_font = pygame.font.Font(None, 26)

        self.host_btn = pygame.Rect(SCREEN_W // 2 - 110, 240, 220, 52)
        self.join_btn = pygame.Rect(SCREEN_W // 2 - 110, 330, 220, 52)
        self.ip_box = pygame.Rect(SCREEN_W // 2 - 130, 420, 260, 40)
        self.ip_text = ""
        self.active = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            if self.host_btn.collidepoint(mx, my):
                self.running = False
                from scenes.char_select import CharSelectScene
                self.next_scene = CharSelectScene(self.screen, self.clock, is_host=True)
            elif self.join_btn.collidepoint(mx, my):
                if self.ip_text.strip():
                    self.running = False
                    from scenes.char_select import CharSelectScene
                    self.next_scene = CharSelectScene(self.screen, self.clock, is_host=False, host_ip=self.ip_text.strip())
            self.active = self.ip_box.collidepoint(mx, my)

        elif event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.ip_text = self.ip_text[:-1]
            elif event.key == pygame.K_RETURN:
                if self.ip_text.strip():
                    self.running = False
                    from scenes.client_arena import ClientArena
                    self.next_scene = ClientArena(self.screen, self.clock, self.ip_text.strip())
            else:
                if len(self.ip_text) < 15 and event.unicode.isprintable():
                    self.ip_text += event.unicode

    def draw(self):
        self.screen.fill((20, 20, 30))

        title = self.font.render("LAN ARENA", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 130))

        # Host button
        pygame.draw.rect(self.screen, (80, 80, 140), self.host_btn, border_radius=6)
        ht = self.small_font.render("HOST GAME", True, (255, 255, 255))
        self.screen.blit(ht, (self.host_btn.centerx - ht.get_width() // 2, self.host_btn.centery - ht.get_height() // 2))

        # Join button
        pygame.draw.rect(self.screen, (80, 140, 80), self.join_btn, border_radius=6)
        jt = self.small_font.render("JOIN GAME", True, (255, 255, 255))
        self.screen.blit(jt, (self.join_btn.centerx - jt.get_width() // 2, self.join_btn.centery - jt.get_height() // 2))

        # IP input
        pygame.draw.rect(self.screen, (55, 55, 65), self.ip_box, border_radius=4)
        col = (255, 255, 255) if self.active else (180, 180, 180)
        if self.active:
            pygame.draw.rect(self.screen, (255, 255, 255), self.ip_box, 2, border_radius=4)
        ipt = self.small_font.render(self.ip_text or "Enter host IP (e.g. 192.168.1.5)", True, col)
        self.screen.blit(ipt, (self.ip_box.x + 10, self.ip_box.y + 9))

        # IP hint
        local_ip = get_ip()
        lip = self.small_font.render(f"Your IP: {local_ip}", True, (150, 150, 150))
        self.screen.blit(lip, (SCREEN_W // 2 - lip.get_width() // 2, 500))

        hint = self.small_font.render("If hosting: give friends 'Your IP'. If joining: ask host for their IP.", True, (110, 110, 110))
        self.screen.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 540))

    def run(self):
        self.next_scene = None
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return None
                self.handle_event(event)
            self.draw()
            pygame.display.flip()
        return self.next_scene
