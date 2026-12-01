import pygame
import math
import time
from config import FPS, PORT
from core.maps import get_map
from core.characters import get_character
from net.host import HostNet, CLIENT_TIMEOUT
from net.client import ClientNet
from net.protocol import decode, encode
from core.display import handle_display_event
from render import _get_head
from core.session import can_join, can_start, MIN_PLAYERS, MAX_PLAYERS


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


def _draw_glow_button(screen, rect, text, font, base_color, glow_color, hover=False, enabled=True):
    if hover and enabled:
        for i in range(3, 0, -1):
            glow_r = rect.inflate(i * 6, i * 6)
            alpha = max(8, int(45 - i * 10))
            gs = pygame.Surface((glow_r.w, glow_r.h), pygame.SRCALPHA)
            pygame.draw.rect(gs, (*glow_color[:3], alpha), (0, 0, glow_r.w, glow_r.h), border_radius=12)
            screen.blit(gs, glow_r.topleft)

    if enabled:
        pygame.draw.rect(screen, base_color, rect, border_radius=10)
        border = tuple(min(255, c + 50) for c in base_color[:3])
    else:
        pygame.draw.rect(screen, (40, 40, 50), rect, border_radius=10)
        border = (55, 55, 65)
    pygame.draw.rect(screen, border, rect, 2, border_radius=10)

    txt_col = (255, 255, 255) if enabled else (120, 120, 120)
    txt = font.render(text, True, txt_col)
    screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


# ---------------------------------------------------------------------------
# Host Lobby
# ---------------------------------------------------------------------------
class HostLobby:
    def __init__(self, screen, clock, map_id: str, char_id: str, username: str = "Player", skin: int = 0):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.map_id = map_id
        self.map = get_map(map_id)
        self.char_id = char_id
        self.username = username
        self.skin = skin

        char = get_character(char_id)

        self.net = HostNet()
        self.players = {
            0: {"pid": 0, "char_id": char_id, "name": username,
                "color": char.color, "ready": True, "skin": skin}
        }
        self.ready = {0: True}

        from net.discovery import DiscoveryBeacon
        self.beacon = DiscoveryBeacon(port=PORT)
        self._update_beacon()

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 34)
        self.font_small = pygame.font.Font(None, 24)

        self.start_btn = pygame.Rect(0, 0, 240, 56)
        self.back_btn = pygame.Rect(0, 0, 200, 48)
        self.grid_offset = 0.0
        self._pulse = 0.0

    def handle_packets(self):
        for data, addr in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "join":
                existing_pid = self.net.pid_for_addr(addr)
                if existing_pid is not None:
                    self.net.send(addr, {"t": "assign", "id": existing_pid})
                    self._broadcast_lobby()
                    continue
                if not can_join(len(self.players)):
                    self.net.send(addr, {"t": "reject", "reason": "BYTEFALL session is full (4 players)."})
                    continue
                pid = self.net.add_client(addr)
                char_id = msg.get("ch", "vector")
                name = msg.get("n", "Player")
                ch = get_character(char_id)
                self.players[pid] = {
                    "pid": pid, "char_id": char_id, "name": name,
                    "color": ch.color, "ready": False, "skin": msg.get("sk", 0)
                }
                self.ready[pid] = False
                self.net.send(addr, {"t": "assign", "id": pid})
                self._broadcast_lobby()
            elif t == "ready":
                pid = self.net.pid_for_addr(addr)
                r = msg.get("r", False)
                if pid in self.ready:
                    self.ready[pid] = r
                    self.players[pid]["ready"] = r
                    self._broadcast_lobby()
            elif t == "leave":
                pid = self.net.pid_for_addr(addr)
                if pid is not None:
                    self.net.remove_client(pid)
                    self.players.pop(pid, None)
                    self.ready.pop(pid, None)
                    self._broadcast_lobby()
            elif t == "heartbeat":
                self._broadcast_lobby()

    def _check_timeouts(self):
        now = time.time()
        stale = [pid for pid, seen in self.net.last_seen.items() if now - seen > CLIENT_TIMEOUT]
        for pid in stale:
            self.net.remove_client(pid)
            self.players.pop(pid, None)
            self.ready.pop(pid, None)
        if stale:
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
        return can_start(self.ready)

    def _start(self):
        from core.entities import Player
        game_players = {}
        for pid, lp in self.players.items():
            ch = get_character(lp["char_id"])
            sx, sy = self.map.spawns[pid % len(self.map.spawns)]
            game_players[pid] = Player(pid, sx, sy, ch.color, lp["char_id"], lp.get("skin", 0))
            game_players[pid].name = lp.get("name", "Player")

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
            self.next_scene = MapSelectScene(self.screen, self.clock, self.char_id, self.username, self.skin)

    def _layout(self, w, h):
        """Center the UI block vertically."""
        card_w = 140
        card_h = 170
        card_gap = 22
        total_cards_w = len(self.players) * card_w + (len(self.players) - 1) * card_gap

        title_h = 55
        title_gap = 25
        info_h = 25
        info_gap = 30
        cards_h = card_h
        cards_to_buttons = 40
        start_h = 56
        btn_gap = 14
        back_h = 48
        block_h = title_h + title_gap + info_h + info_gap + cards_h + cards_to_buttons + start_h + btn_gap + back_h

        block_top = max(30, h // 2 - block_h // 2)

        title_y = block_top
        info_y = title_y + title_h + title_gap
        cards_y = info_y + info_h + info_gap
        start_y = cards_y + cards_h + cards_to_buttons
        back_y = start_y + start_h + btn_gap

        start_x = w // 2 - total_cards_w // 2
        self._player_start_x = start_x
        self._player_card_y = cards_y
        self._player_card_w = card_w
        self._player_card_h = card_h
        self._player_gap = card_gap

        self.start_btn.center = (w // 2, start_y + start_h // 2)
        self.back_btn.center = (w // 2, back_y + back_h // 2)

    def _draw_player_card(self, p, x, y, is_host=False, pulse=0.0):
        rect = pygame.Rect(x, y, self._player_card_w, self._player_card_h)
        screen = self.screen
        is_ready = p.get("ready", False)

        if is_ready:
            glow_alpha = int(20 + math.sin(pulse) * 10)
            for r in range(12, 0, -4):
                gs = pygame.Surface((rect.w + r * 2, rect.h + r * 2), pygame.SRCALPHA)
                pygame.draw.rect(gs, (100, 255, 100, glow_alpha),
                                 (0, 0, rect.w + r * 2, rect.h + r * 2), border_radius=14)
                screen.blit(gs, (rect.x - r, rect.y - r))

        bg = (28, 28, 40) if is_ready else (22, 22, 32)
        pygame.draw.rect(screen, bg, rect, border_radius=12)

        border_col = (100, 255, 100) if is_ready else (200, 60, 60)
        pygame.draw.rect(screen, border_col, rect, 3, border_radius=12)

        # Head
        head_size = 64
        head = _get_head(p.get("char_id", "vector"), head_size, p.get("skin", 0))
        head_y = rect.y + 12
        if head:
            hr = head.get_rect(center=(rect.centerx, head_y + head_size // 2))
            screen.blit(head, hr)
        else:
            col = tuple(p.get("color", (255, 255, 255)))
            r = head_size // 2
            pygame.draw.ellipse(screen, col, (rect.centerx - r, head_y, head_size, head_size))
            pygame.draw.ellipse(screen, (255, 255, 255), (rect.centerx - r, head_y, head_size, head_size), width=2)

        # Name
        name = self.font_small.render(p["name"], True, (255, 255, 255))
        screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 84))

        # Status
        status_text = "READY" if is_ready else "NOT READY"
        status_col = (100, 255, 100) if is_ready else (255, 80, 80)
        status = self.font_small.render(status_text, True, status_col)
        screen.blit(status, (rect.centerx - status.get_width() // 2, rect.y + 108))

        if is_host:
            host_label = self.font_small.render("(HOST)", True, (255, 215, 0))
            screen.blit(host_label, (rect.centerx - host_label.get_width() // 2, rect.bottom - 22))

    def draw(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()
        self._layout(w, h)

        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        # Title
        title_text = "LOBBY"
        title_surf = self.font_large.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = max(20, h // 2 - 230)
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.font_large.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))

        # Map / Mode info
        info = self.font_medium.render(f"Map: {self.map.name}  |  Mode: Deathmatch", True, (160, 160, 180))
        self.screen.blit(info, (w // 2 - info.get_width() // 2, ty + title_surf.get_height() + 12))

        # Player cards
        for i, (pid, p) in enumerate(self.players.items()):
            x = self._player_start_x + i * (self._player_card_w + self._player_gap)
            self._draw_player_card(p, x, self._player_card_y, is_host=(pid == 0), pulse=self._pulse)

        # Start button
        can_start = self._all_ready()
        s_hover = self.start_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.start_btn, "START GAME", self.font_medium,
                         (50, 160, 60), (80, 255, 100), hover=s_hover, enabled=can_start)

        # Back button
        b_hover = self.back_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.back_btn, "BACK", self.font_medium,
                         (120, 50, 50), (255, 80, 80), hover=b_hover)

        # Waiting text
        if not can_start:
            wait = self.font_small.render(f"Waiting for {MIN_PLAYERS}-{MAX_PLAYERS} players to ready up...", True, (140, 140, 155))
            self.screen.blit(wait, (w // 2 - wait.get_width() // 2, self.start_btn.bottom + 8))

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
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_click()
            self.handle_packets()
            self._check_timeouts()
            self.beacon.tick()
            self.draw()
            pygame.display.flip()
        self.beacon.close()
        return self.next_scene


# ---------------------------------------------------------------------------
# Client Lobby
# ---------------------------------------------------------------------------
class ClientLobby:
    def __init__(self, screen, clock, host_ip: str, char_id: str, username: str = "Player", skin: int = 0):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.host_ip = host_ip
        self.char_id = char_id
        self.username = username
        self.skin = skin
        self.my_pid = None

        self.net = ClientNet(host_ip)
        # Reuse this socket in the arena so the host still recognizes its
        # (IP, source port) as the same player after the join handshake.
        self.net.join(char_id, username, skin)

        self.lobby_data = None
        self.error = None
        self.ready = False
        self._network_timer = 0.0

        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 34)
        self.font_small = pygame.font.Font(None, 24)

        self.ready_btn = pygame.Rect(0, 0, 240, 56)
        self.leave_btn = pygame.Rect(0, 0, 200, 48)
        self.grid_offset = 0.0
        self._pulse = 0.0

    def handle_packets(self):
        # assign gives us an ID; start or a live state enters the match.
        for data in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "assign":
                self.my_pid = msg.get("id")
            elif t == "reject":
                self.error = msg.get("reason", "Unable to join this BYTEFALL session.")
            elif t == "lobby":
                self.lobby_data = msg
            elif t == "start":
                self._enter_arena()
            elif t == "state":
                self._enter_arena()

    def _enter_arena(self):
        if not self.running or self.my_pid is None:
            return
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
            self.net.send({"t": "leave"})
            self.running = False
            from scenes.menu import MenuScene
            self.next_scene = MenuScene(self.screen, self.clock)

    def _layout(self, w, h, player_count):
        card_w = 140
        card_h = 170
        card_gap = 22
        total_cards_w = player_count * card_w + (player_count - 1) * card_gap

        title_h = 55
        title_gap = 25
        info_h = 25
        info_gap = 30
        cards_h = card_h
        cards_to_buttons = 40
        ready_h = 56
        btn_gap = 14
        leave_h = 48
        block_h = title_h + title_gap + info_h + info_gap + cards_h + cards_to_buttons + ready_h + btn_gap + leave_h

        block_top = max(30, h // 2 - block_h // 2)

        title_y = block_top
        info_y = title_y + title_h + title_gap
        cards_y = info_y + info_h + info_gap
        ready_y = cards_y + cards_h + cards_to_buttons
        leave_y = ready_y + ready_h + btn_gap

        start_x = w // 2 - total_cards_w // 2
        self._player_start_x = start_x
        self._player_card_y = cards_y
        self._player_card_w = card_w
        self._player_card_h = card_h
        self._player_gap = card_gap

        self.ready_btn.center = (w // 2, ready_y + ready_h // 2)
        self.leave_btn.center = (w // 2, leave_y + leave_h // 2)

    def _draw_player_card(self, p, x, y, is_me=False, pulse=0.0):
        rect = pygame.Rect(x, y, self._player_card_w, self._player_card_h)
        screen = self.screen
        is_ready = p.get("ready", False)

        if is_ready:
            glow_alpha = int(20 + math.sin(pulse) * 10)
            for r in range(12, 0, -4):
                gs = pygame.Surface((rect.w + r * 2, rect.h + r * 2), pygame.SRCALPHA)
                pygame.draw.rect(gs, (100, 255, 100, glow_alpha),
                                 (0, 0, rect.w + r * 2, rect.h + r * 2), border_radius=14)
                screen.blit(gs, (rect.x - r, rect.y - r))

        bg = (28, 28, 40) if is_ready else (22, 22, 32)
        pygame.draw.rect(screen, bg, rect, border_radius=12)

        border_col = (255, 215, 0) if is_me else ((100, 255, 100) if is_ready else (200, 60, 60))
        pygame.draw.rect(screen, border_col, rect, 3, border_radius=12)

        # Head
        head_size = 64
        head = _get_head(p.get("char_id", "vector"), head_size, p.get("skin", 0))
        head_y = rect.y + 12
        if head:
            hr = head.get_rect(center=(rect.centerx, head_y + head_size // 2))
            screen.blit(head, hr)
        else:
            col = tuple(p.get("color", (255, 255, 255)))
            r = head_size // 2
            pygame.draw.ellipse(screen, col, (rect.centerx - r, head_y, head_size, head_size))
            pygame.draw.ellipse(screen, (255, 255, 255), (rect.centerx - r, head_y, head_size, head_size), width=2)

        # Name
        name = self.font_small.render(p.get("name", ""), True, (255, 255, 255))
        screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 84))

        # Status
        status_text = "READY" if is_ready else "NOT READY"
        status_col = (100, 255, 100) if is_ready else (255, 80, 80)
        status = self.font_small.render(status_text, True, status_col)
        screen.blit(status, (rect.centerx - status.get_width() // 2, rect.y + 108))

        if is_me:
            me_label = self.font_small.render("(YOU)", True, (255, 215, 0))
            screen.blit(me_label, (rect.centerx - me_label.get_width() // 2, rect.bottom - 22))

    def draw(self):
        w, h = self.screen.get_size()
        mx, my = pygame.mouse.get_pos()

        self.screen.fill((12, 12, 18))
        _draw_bg_grid(self.screen, self.grid_offset)

        # Title
        title_text = "LOBBY"
        title_surf = self.font_large.render(title_text, True, (255, 255, 255))
        tx = w // 2 - title_surf.get_width() // 2
        ty = max(20, h // 2 - 230)
        for r in range(6, 0, -2):
            alpha = max(10, int(60 - r * 8))
            shadow = self.font_large.render(title_text, True, (0, 200, 230))
            shadow.set_alpha(alpha)
            self.screen.blit(shadow, (tx + r, ty + r))
        self.screen.blit(title_surf, (tx, ty))

        if not self.lobby_data:
            text = self.error or "Connecting to lobby..."
            color = (255, 90, 90) if self.error else (160, 160, 180)
            wait = self.font_medium.render(text, True, color)
            self.screen.blit(wait, (w // 2 - wait.get_width() // 2, h // 2))
            self.leave_btn.center = (w // 2, h // 2 + 70)
            _draw_glow_button(self.screen, self.leave_btn, "BACK", self.font_medium,
                              (120, 50, 50), (255, 80, 80), hover=self.leave_btn.collidepoint(mx, my))
            return

        # Map / Mode
        map_name = self.lobby_data.get("map", {}).get("name", "")
        info = self.font_medium.render(f"Map: {map_name}  |  Mode: Deathmatch", True, (160, 160, 180))
        self.screen.blit(info, (w // 2 - info.get_width() // 2, ty + title_surf.get_height() + 12))

        # Player cards
        players = self.lobby_data.get("players", [])
        self._layout(w, h, len(players))
        for i, p in enumerate(players):
            x = self._player_start_x + i * (self._player_card_w + self._player_gap)
            self._draw_player_card(p, x, self._player_card_y, is_me=(p.get("pid") == self.my_pid), pulse=self._pulse)

        # Ready button
        r_hover = self.ready_btn.collidepoint(mx, my)
        ready_col = (50, 160, 60) if self.ready else (180, 60, 60)
        ready_glow = (80, 255, 100) if self.ready else (255, 80, 80)
        _draw_glow_button(self.screen, self.ready_btn, "READY" if self.ready else "NOT READY",
                         self.font_medium, ready_col, ready_glow, hover=r_hover)

        # Leave button
        l_hover = self.leave_btn.collidepoint(mx, my)
        _draw_glow_button(self.screen, self.leave_btn, "LEAVE", self.font_medium,
                         (120, 50, 50), (255, 80, 80), hover=l_hover)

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
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._handle_click()
            self.handle_packets()
            self._network_timer += dt
            if self._network_timer >= 0.5:
                self._network_timer = 0.0
                if self.my_pid is None:
                    self.net.join(self.char_id, self.username, self.skin)
                else:
                    self.net.send({"t": "heartbeat"})
            self.draw()
            pygame.display.flip()
        return self.next_scene
