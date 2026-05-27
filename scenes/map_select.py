import pygame
from config import SCREEN_W, SCREEN_H, FPS
from core.maps import MAPS
from core.display import handle_display_event
from render import draw_map_preview


class MapSelectScene:
    def __init__(self, screen, clock, char_id: str = "sonny"):
        self.screen = screen
        self.clock = clock
        self.char_id = char_id
        self.running = True

        self.font = pygame.font.Font(None, 44)
        self.medium = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 26)

        # Build map cards
        self.cards = []
        card_w = 320
        card_h = 240
        gap = 40
        total_w = len(MAPS) * card_w + (len(MAPS) - 1) * gap
        start_x = SCREEN_W // 2 - total_w // 2
        y = 200

        for i, (map_id, m) in enumerate(MAPS.items()):
            rect = pygame.Rect(start_x + i * (card_w + gap), y, card_w, card_h)
            self.cards.append({
                "id": map_id,
                "map": m,
                "rect": rect,
            })

        self.back_btn = pygame.Rect(SCREEN_W // 2 - 80, 560, 160, 44)
        self.selected = None

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = pygame.mouse.get_pos()
            for card in self.cards:
                if card["rect"].collidepoint(mx, my):
                    self.selected = card["id"]
                    self.running = False
                    from scenes.lobby import HostLobby
                    self.next_scene = HostLobby(self.screen, self.clock, self.selected, self.char_id)
                    return
            if self.back_btn.collidepoint(mx, my):
                self.running = False
                from scenes.menu import MenuScene
                self.next_scene = MenuScene(self.screen, self.clock)

    def draw(self):
        self.screen.fill((20, 20, 30))

        title = self.font.render("SELECT MAP", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 100))

        mx, my = pygame.mouse.get_pos()
        for card in self.cards:
            hover = card["rect"].collidepoint(mx, my)
            draw_map_preview(
                self.screen,
                card["rect"],
                card["map"].walls,
                card["map"].spawns,
                selected=hover,
            )
            # Map name below card
            name = self.medium.render(card["map"].name, True, (255, 255, 255))
            self.screen.blit(
                name,
                (card["rect"].centerx - name.get_width() // 2, card["rect"].bottom + 10)
            )
            if hover:
                hint = self.small.render("Click to host", True, (180, 180, 255))
                self.screen.blit(
                    hint,
                    (card["rect"].centerx - hint.get_width() // 2, card["rect"].bottom + 36)
                )

        pygame.draw.rect(self.screen, (80, 60, 60), self.back_btn, border_radius=6)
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
