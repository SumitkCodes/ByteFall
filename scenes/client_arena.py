import pygame
from config import SCREEN_W, SCREEN_H, FPS
from net.client import ClientNet
from net.protocol import decode
from core.display import handle_display_event
from render import draw_arena, draw_pause_menu
from core.chat import ChatOverlay


class ClientArena:
    def __init__(self, screen, clock, host_ip: str = None, char_id: str = "vector",
                 existing_net=None, existing_pid=None, skin: int = 0):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.char_id = char_id

        if existing_net:
            self.net = existing_net
            self.my_pid = existing_pid
            self.connected = existing_pid is not None
        else:
            self.net = ClientNet(host_ip)
            self.net.join(char_id, skin=skin)
            self.my_pid = None
            self.connected = False
        self.state = None
        self._timeout_accum = 0.0
        self.damage_numbers = []
        self.flash_intensity = 0.0
        self.chat = ChatOverlay()

        # Footstep timing (local player only)
        self._footstep_timer = 0.0
        self._footstep_interval = 0.32

        # Pause menu
        self.paused = False
        self.pause_buttons = {
            "Resume": {"rect": pygame.Rect(540, 260, 200, 50)},
            "Return to Menu": {"rect": pygame.Rect(540, 330, 200, 50)},
        }
        self.game_over_buttons = {
            "Return to Menu": {"rect": pygame.Rect(540, 490, 200, 50)},
        }

    def handle_packets(self):
        # Apply the host's player ID and most recent accepted world snapshot.
        for data in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "assign":
                self.my_pid = msg.get("id")
                self.connected = True
            elif t == "state":
                self.state = msg
                for hit in msg.get("hits", []):
                    self.damage_numbers.append({
                        "text": f"-{hit['d']}",
                        "x": hit['x'],
                        "y": hit['y'],
                        "life": 0.5,
                        "max_life": 0.5,
                    })
                    if hit.get("v") == self.my_pid:
                        self.flash_intensity = 1.0

    def update(self, dt: float):
        if self.paused:
            # A paused client still owns a live UDP seat. Send neutral input as
            # a heartbeat so the authoritative host does not time it out.
            if self.my_pid is not None:
                self.net.send({
                    "t": "input", "i": self.my_pid, "k": "", "m": [0, 0],
                    "f": False, "u": False, "r": False, "sp": False,
                })
            return

        # Update damage numbers
        for dn in self.damage_numbers:
            dn["y"] -= 45 * dt
            dn["life"] -= dt
        self.damage_numbers = [dn for dn in self.damage_numbers if dn["life"] > 0]

        # Decay hit flash
        if self.flash_intensity > 0:
            self.flash_intensity = max(0, self.flash_intensity - 4 * dt)

        if self.my_pid is not None:
            keys = pygame.key.get_pressed()
            mx, my = pygame.mouse.get_pos()
            fire = pygame.mouse.get_pressed()[0]
            from core.utils import keys_to_str
            # Send controls, aim, fire, ability, reload, and dash; the host
            # performs the actual movement and combat calculations.
            self.net.send({
                "t": "input",
                "i": self.my_pid,
                "k": "" if self.chat.active else keys_to_str(keys),
                "m": [mx, my],
                "f": False if self.chat.active else fire,
                "u": False if self.chat.active else keys[pygame.K_e],
                "r": False if self.chat.active else keys[pygame.K_r],
                "sp": False if self.chat.active else keys[pygame.K_SPACE],
            })

            # Footsteps (local player, based on input + alive state from server)
            is_moving = keys[pygame.K_w] or keys[pygame.K_a] or keys[pygame.K_s] or keys[pygame.K_d]
            me = self.state.get("p", {}).get(str(self.my_pid)) if self.state else None
            spawn_protected = me and me.get("sp", 0) > 0 if me else False
            if is_moving and me and me.get("al", True) and not spawn_protected:
                self._footstep_timer -= dt
                if self._footstep_timer <= 0:
                    self._footstep_timer = self._footstep_interval
                    from core.sounds import play_footstep
                    play_footstep()

    def _handle_pause_click(self):
        mx, my = pygame.mouse.get_pos()
        is_over = self.state and self.state.get("game_over")
        buttons = self.game_over_buttons if is_over else self.pause_buttons
        for label, data in buttons.items():
            if data["rect"].collidepoint(mx, my):
                if label == "Resume":
                    self.paused = False
                elif label == "Return to Menu":
                    self.net.send({"t": "leave"})
                    self.running = False
                    from scenes.menu import MenuScene
                    self.next_scene = MenuScene(self.screen, self.clock)

    def draw(self):
        is_over = self.state and self.state.get("game_over")
        draw_arena(self.screen, self.state, local_pid=self.my_pid, show_scores=not is_over,
                   damage_numbers=self.damage_numbers, flash_intensity=self.flash_intensity)
        if not self.connected:
            font = pygame.font.Font(None, 44)
            t = font.render("Connecting...", True, (255, 255, 255))
            self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2 + 50))

        if self.net.is_timed_out():
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            font = pygame.font.Font(None, 48)
            t = font.render("Connection lost", True, (255, 80, 80))
            self.screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2 - 30))
            t2 = font.render("Returning to menu...", True, (200, 200, 200))
            self.screen.blit(t2, (SCREEN_W // 2 - t2.get_width() // 2, SCREEN_H // 2 + 20))

        if is_over:
            mx, my = pygame.mouse.get_pos()
            from render import draw_win_screen
            draw_win_screen(self.screen, self.state["game_over"], self.game_over_buttons, (mx, my))
        elif self.paused:
            mx, my = pygame.mouse.get_pos()
            draw_pause_menu(self.screen, self.pause_buttons, (mx, my))
        self.chat.draw(self.screen, self.state.get("chat", []) if self.state else [])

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
                consumed, submitted = self.chat.handle_event(event)
                if submitted:
                    # Chat follows the same client-to-host UDP path as controls.
                    self.net.send({"t": "chat", "text": submitted})
                if consumed:
                    continue
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.paused = not self.paused
                is_over = self.state and self.state.get("game_over")
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and (self.paused or is_over):
                    self._handle_pause_click()

            self.handle_packets()
            self.update(dt)

            if self.net.is_timed_out():
                self._timeout_accum += dt
                if self._timeout_accum > 3.0:
                    self.running = False
                    from scenes.menu import MenuScene
                    self.next_scene = MenuScene(self.screen, self.clock)
            else:
                self._timeout_accum = 0.0

            self.draw()
            pygame.display.flip()
        return self.next_scene
