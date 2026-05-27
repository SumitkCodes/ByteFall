import pygame
from config import SCREEN_W, SCREEN_H, FPS, PORT
from core.maps import get_map
from core.characters import get_character
from net.host import HostNet
from net.client import ClientNet
from net.protocol import decode, encode
from core.display import handle_display_event
from render import _get_head, _fonts


# ---------------------------------------------------------------------------
# Host Lobby
# ---------------------------------------------------------------------------
class HostLobby:
    def __init__(self, screen, clock, map_id: str, char_id: str):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.map_id = map_id
        self.map = get_map(map_id)
        self.char_id = char_id

        char = get_character(char_id)

        self.net = HostNet()
        self.players = {
            0: {"pid": 0, "char_id": char_id, "name": char.name,
                "color": char.color, "ready": True}
        }
        self.ready = {0: True}

        from net.discovery import DiscoveryBeacon
        self.beacon = DiscoveryBeacon(port=PORT)
        self._update_beacon()

        self.font = pygame.font.Font(None, 44)
        self.medium = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 26)

        self.start_btn = pygame.Rect(SCREEN_W // 2 - 110, 520, 220, 52)
        self.back_btn = pygame.Rect(SCREEN_W // 2 - 110, 590, 220, 44)

    def handle_packets(self):
        for data, addr in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "join":
                pid = self.net.add_client(addr)
                char_id = msg.get("ch", "sonny")
                ch = get_character(char_id)
                self.players[pid] = {
                    "pid": pid, "char_id": char_id, "name": ch.name,
                    "color": ch.color, "ready": False
                }
                self.ready[pid] = False
                self.net.send(addr, {"t": "assign", "id": pid})
                self._broadcast_lobby()
            elif t == "ready":
                pid = msg.get("i")
                r = msg.get("r", False)
                if pid in self.ready:
                    self.ready[pid] = r
                    self.players[pid]["ready"] = r
                    self._broadcast_lobby()

    def _update_beacon(self):
        self.beacon.set_extra(
            map=self.map.name,
            players=len(self.players),
            mode="Deathmatch",
        )

    def _broadcast_lobby(self):
        self.net.broadcast({
            "t": "lobby",
            "players": list(self.players.values()),
            "map": {"id": self.map_id, "name": self.map.name},
            "mode": "Deathmatch",
        })
        self._update_beacon()

    def _all_ready(self) -> bool:
        return len(self.players) >= 1 and all(self.ready.values())

    def _start(self):
        from core.entities import Player
        # Convert lobby players to game Players
        game_players = {}
        for pid, lp in self.players.items():
            ch = get_character(lp["char_id"])
            sx, sy = self.map.spawns[pid % len(self.map.spawns)]
            game_players[pid] = Player(pid, sx, sy, ch.color, lp["char_id"])

        self.net.broadcast({"t": "start"})
        self.running = False
        from scenes.host_arena import HostArena
        self.next_scene = HostArena(
            self.screen, self.clock, self.map_id, self.char_id,
            existing_net=self.net, existing_players=game_players
        )

    def _handle_click(self):
        mx, my = pygame.mouse.get_pos()
        if self.start_btn.collidepoint(mx, my) and self._all_ready():
            self._start()
        if self.back_btn.collidepoint(mx, my):
            self.running = False
            from scenes.map_select import MapSelectScene
            self.next_scene = MapSelectScene(self.screen, self.clock, self.char_id)

    def draw(self):
        self.screen.fill((20, 20, 30))

        # Title
        title = self.font.render("LOBBY", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 60))

        # Map / Mode info
        info = self.medium.render(f"Map: {self.map.name}  |  Mode: Deathmatch", True, (180, 180, 200))
        self.screen.blit(info, (SCREEN_W // 2 - info.get_width() // 2, 110))

        # Player list
        card_w = 140
        card_h = 160
        gap = 30
        total_w = len(self.players) * card_w + (len(self.players) - 1) * gap
        start_x = SCREEN_W // 2 - total_w // 2
        y = 180

        for i, (pid, p) in enumerate(self.players.items()):
            rect = pygame.Rect(start_x + i * (card_w + gap), y, card_w, card_h)
            is_ready = p.get("ready", False)
            border = (100, 255, 100) if is_ready else (200, 60, 60)
            bg = (35, 35, 50)
            pygame.draw.rect(self.screen, bg, rect, border_radius=10)
            pygame.draw.rect(self.screen, border, rect, 3, border_radius=10)

            head = _get_head(p["char_id"], 48)
            if head:
                hr = head.get_rect(center=(rect.centerx, rect.y + 50))
                self.screen.blit(head, hr)
            else:
                col = tuple(p["color"])
                pygame.draw.ellipse(self.screen, col, (rect.centerx - 24, rect.y + 26, 48, 48))
                ini = self.small.render(p["name"][:2].upper(), True, (255, 255, 255))
                self.screen.blit(ini, (rect.centerx - ini.get_width() // 2, rect.y + 40))

            name = self.small.render(p["name"], True, (255, 255, 255))
            self.screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 80))

            status = self.small.render("READY" if is_ready else "NOT READY", True,
                                        (100, 255, 100) if is_ready else (255, 80, 80))
            self.screen.blit(status, (rect.centerx - status.get_width() // 2, rect.y + 105))

            if pid == 0:
                host_label = self.small.render("(HOST)", True, (255, 215, 0))
                self.screen.blit(host_label, (rect.centerx - host_label.get_width() // 2, rect.y + 128))

        # Start button
        can_start = self._all_ready()
        mx, my = pygame.mouse.get_pos()
        s_hover = self.start_btn.collidepoint(mx, my)
        s_bg = (80, 180, 80) if (can_start and s_hover) else ((60, 120, 60) if can_start else (50, 50, 60))
        pygame.draw.rect(self.screen, s_bg, self.start_btn, border_radius=6)
        st = self.medium.render("START GAME", True, (255, 255, 255) if can_start else (120, 120, 120))
        self.screen.blit(st, (self.start_btn.centerx - st.get_width() // 2,
                               self.start_btn.centery - st.get_height() // 2))

        # Back button
        b_hover = self.back_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (140, 60, 60) if b_hover else (100, 60, 60), self.back_btn, border_radius=6)
        bt = self.medium.render("BACK", True, (255, 255, 255))
        self.screen.blit(bt, (self.back_btn.centerx - bt.get_width() // 2, self.back_btn.centery - bt.get_height() // 2))

        # Waiting text
        if not can_start:
            wait = self.small.render("Waiting for all players to ready up...", True, (180, 180, 180))
            self.screen.blit(wait, (SCREEN_W // 2 - wait.get_width() // 2, 490))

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
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_click()
            self.handle_packets()
            self.beacon.tick()
            self.draw()
            pygame.display.flip()
        self.beacon.close()
        return self.next_scene


# ---------------------------------------------------------------------------
# Client Lobby
# ---------------------------------------------------------------------------
class ClientLobby:
    def __init__(self, screen, clock, host_ip: str, char_id: str):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.host_ip = host_ip
        self.char_id = char_id
        self.my_pid = None

        self.net = ClientNet(host_ip)
        self.net.join(char_id)

        self.lobby_data = None
        self.ready = False

        self.font = pygame.font.Font(None, 44)
        self.medium = pygame.font.Font(None, 32)
        self.small = pygame.font.Font(None, 26)

        self.ready_btn = pygame.Rect(SCREEN_W // 2 - 110, 520, 220, 52)
        self.leave_btn = pygame.Rect(SCREEN_W // 2 - 110, 590, 220, 44)

    def handle_packets(self):
        for data in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "assign":
                self.my_pid = msg.get("id")
            elif t == "lobby":
                self.lobby_data = msg
            elif t == "start":
                self.running = False
                from scenes.client_arena import ClientArena
                self.next_scene = ClientArena(
                    self.screen, self.clock,
                    existing_net=self.net, existing_pid=self.my_pid
                )

    def _toggle_ready(self):
        self.ready = not self.ready
        if self.my_pid is not None:
            self.net.send({"t": "ready", "i": self.my_pid, "r": self.ready})

    def _handle_click(self):
        mx, my = pygame.mouse.get_pos()
        if self.ready_btn.collidepoint(mx, my):
            self._toggle_ready()
        if self.leave_btn.collidepoint(mx, my):
            self.running = False
            from scenes.menu import MenuScene
            self.next_scene = MenuScene(self.screen, self.clock)

    def draw(self):
        self.screen.fill((20, 20, 30))

        title = self.font.render("LOBBY", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 60))

        if not self.lobby_data:
            wait = self.medium.render("Connecting to lobby...", True, (180, 180, 180))
            self.screen.blit(wait, (SCREEN_W // 2 - wait.get_width() // 2, 300))
            pygame.display.flip()
            return

        # Map / Mode
        map_name = self.lobby_data.get("map", {}).get("name", "")
        info = self.medium.render(f"Map: {map_name}  |  Mode: Deathmatch", True, (180, 180, 200))
        self.screen.blit(info, (SCREEN_W // 2 - info.get_width() // 2, 110))

        # Players
        players = self.lobby_data.get("players", [])
        card_w = 140
        card_h = 160
        gap = 30
        total_w = len(players) * card_w + (len(players) - 1) * gap
        start_x = SCREEN_W // 2 - total_w // 2
        y = 180

        for i, p in enumerate(players):
            rect = pygame.Rect(start_x + i * (card_w + gap), y, card_w, card_h)
            is_ready = p.get("ready", False)
            is_me = p.get("pid") == self.my_pid
            border = (100, 255, 100) if is_ready else (200, 60, 60)
            if is_me:
                border = (255, 215, 0)  # gold ring for self
            bg = (35, 35, 50)
            pygame.draw.rect(self.screen, bg, rect, border_radius=10)
            pygame.draw.rect(self.screen, border, rect, 3, border_radius=10)

            head = _get_head(p.get("char_id", "sonny"), 48)
            if head:
                hr = head.get_rect(center=(rect.centerx, rect.y + 50))
                self.screen.blit(head, hr)
            else:
                col = tuple(p.get("color", (255, 255, 255)))
                pygame.draw.ellipse(self.screen, col, (rect.centerx - 24, rect.y + 26, 48, 48))
                ini = self.small.render(p.get("name", "")[:2].upper(), True, (255, 255, 255))
                self.screen.blit(ini, (rect.centerx - ini.get_width() // 2, rect.y + 40))

            name = self.small.render(p.get("name", ""), True, (255, 255, 255))
            self.screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 80))

            status = self.small.render("READY" if is_ready else "NOT READY", True,
                                        (100, 255, 100) if is_ready else (255, 80, 80))
            self.screen.blit(status, (rect.centerx - status.get_width() // 2, rect.y + 105))

            if is_me:
                me_label = self.small.render("(YOU)", True, (255, 215, 0))
                self.screen.blit(me_label, (rect.centerx - me_label.get_width() // 2, rect.y + 128))

        # Ready button
        mx, my = pygame.mouse.get_pos()
        r_hover = self.ready_btn.collidepoint(mx, my)
        r_bg = (80, 180, 80) if self.ready else (180, 60, 60)
        if r_hover:
            r_bg = tuple(min(255, c + 30) for c in r_bg)
        pygame.draw.rect(self.screen, r_bg, self.ready_btn, border_radius=6)
        rt = self.medium.render("READY" if self.ready else "NOT READY", True, (255, 255, 255))
        self.screen.blit(rt, (self.ready_btn.centerx - rt.get_width() // 2,
                               self.ready_btn.centery - rt.get_height() // 2))

        # Leave button
        l_hover = self.leave_btn.collidepoint(mx, my)
        pygame.draw.rect(self.screen, (140, 60, 60) if l_hover else (100, 60, 60), self.leave_btn, border_radius=6)
        lt = self.medium.render("LEAVE", True, (255, 255, 255))
        self.screen.blit(lt, (self.leave_btn.centerx - lt.get_width() // 2, self.leave_btn.centery - lt.get_height() // 2))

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
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_click()
            self.handle_packets()
            self.draw()
            pygame.display.flip()
        return self.next_scene
