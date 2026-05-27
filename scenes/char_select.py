import pygame
from config import SCREEN_W, SCREEN_H, FPS
from core.characters import character_list
from core.display import handle_display_event
from render import draw_char_card


class CharSelectScene:
    def __init__(self, screen, clock, is_host: bool, host_ip: str = None):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.is_host = is_host
        self.host_ip = host_ip

        self.font = pygame.font.Font(None, 44)
        self.medium = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 26)

        chars = character_list()
        card_w = 160
        card_h = 160
        gap = 30
        total_w = len(chars) * card_w + (len(chars) - 1) * gap
        start_x = SCREEN_W // 2 - total_w // 2
        y = 200

        self.cards = []
        for i, ch in enumerate(chars):
            rect = pygame.Rect(start_x + i * (card_w + gap), y, card_w, card_h)
            self.cards.append({"char": ch, "rect": rect})

        self.selected_idx = 0
        self.confirm_btn = pygame.Rect(SCREEN_W // 2 - 100, 420, 200, 50)
        self.back_btn = pygame.Rect(SCREEN_W // 2 - 100, 490, 200, 50)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            for i, card in enumerate(self.cards):
                if card["rect"].collidepoint(mx, my):
                    self.selected_idx = i
            if self.confirm_btn.collidepoint(mx, my):
                self._confirm()
            if self.back_btn.collidepoint(mx, my):
                self.running = False
                from scenes.menu import MenuScene
                self.next_scene = MenuScene(self.screen, self.clock)

    def _confirm(self):
        char_id = self.cards[self.selected_idx]["char"].id
        self.running = False
        if self.is_host:
            from scenes.map_select import MapSelectScene
            self.next_scene = MapSelectScene(self.screen, self.clock, char_id)
        else:
            from scenes.lobby import ClientLobby
            self.next_scene = ClientLobby(self.screen, self.clock, self.host_ip, char_id)

    def draw(self):
        self.screen.fill((20, 20, 30))

        title = self.font.render("SELECT YOUR CHARACTER", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 100))

        mx, my = pygame.mouse.get_pos()
        for i, card in enumerate(self.cards):
            hover = card["rect"].collidepoint(mx, my)
            selected = i == self.selected_idx
            draw_char_card(self.screen, card["rect"], card["char"], selected=selected, hover=hover)

        # Confirm
        c_hover = self.confirm_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (80, 140, 80) if c_hover else (60, 100, 60), self.confirm_btn, border_radius=6)
        ct = self.medium.render("CONFIRM", True, (255, 255, 255))
        self.screen.blit(ct, (self.confirm_btn.centerx - ct.get_width() // 2, self.confirm_btn.centery - ct.get_height() // 2))

        # Back
        b_hover = self.back_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (140, 60, 60) if b_hover else (100, 60, 60), self.back_btn, border_radius=6)
        bt = self.medium.render("BACK", True, (255, 255, 255))
        self.screen.blit(bt, (self.back_btn.centerx - bt.get_width() // 2, self.back_btn.centery - bt.get_height() // 2))

    def run(self):
        self.next_scene = None
        while self.running:
            self.clock.tick(FPS)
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
