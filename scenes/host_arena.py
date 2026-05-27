import math
import time
import pygame
from config import FPS, PLAYER_SIZE, PLAYER_SPEED, RESPAWN_TIME, PORT
from core.entities import Player, Bullet
from core.physics import resolve_walls
from core.utils import keys_to_str, get_ip
from core.weapon import WEAPONS
from core.maps import get_map
from core.gamemode import get_mode
from net.host import HostNet, CLIENT_TIMEOUT
from net.discovery import DiscoveryBeacon
from net.protocol import decode, build_state
from core.display import handle_display_event
from render import draw_arena, draw_pause_menu


class HostArena:
    def __init__(self, screen, clock, map_id: str = "warehouse", char_id: str = "sonny",
                 existing_net=None, existing_players=None):
        self.screen = screen
        self.clock = clock
        self.running = True
        self.map_id = map_id
        self.map = get_map(map_id)
        self.walls = [pygame.Rect(*r) for r in self.map.walls]

        from core.characters import get_character
        char = get_character(char_id)

        if existing_net:
            self.net = existing_net
            self.players = existing_players or {0: Player(0, *self.map.spawns[0], char.color, char_id)}
            for p in self.players.values():
                p.alive = True
                p.hp = p.max_hp
                p.x, p.y = self.map.spawns[p.pid % len(self.map.spawns)]
        else:
            self.net = HostNet()
            self.players = {0: Player(0, *self.map.spawns[0], char.color, char_id)}
        self.bullets = []
        self.next_bid = 1

        self.mode = get_mode("deathmatch")
        self.mode.setup(self)

        self.local_input = {"k": "", "m": [0, 0], "f": False}

        # LAN discovery
        self.beacon = DiscoveryBeacon(port=PORT)
        self._update_beacon()

        # Broadcast rate limiting (30 Hz)
        self._broadcast_interval = 1.0 / 30.0
        self._broadcast_accum = 0.0

        # Pause / game over
        self.paused = False
        self.game_over_data = None
        self.pause_buttons = {
            "Resume": {"rect": pygame.Rect(540, 260, 200, 50)},
            "Return to Menu": {"rect": pygame.Rect(540, 330, 200, 50)},
        }
        self.game_over_buttons = {
            "REMATCH": {"rect": pygame.Rect(540, 430, 200, 50)},
            "Return to Menu": {"rect": pygame.Rect(540, 500, 200, 50)},
        }

    # ------------------------------------------------------------------
    # Network
    # ------------------------------------------------------------------
    def handle_packets(self):
        for data, addr in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "join":
                pid = self.net.add_client(addr)
                char_id = msg.get("ch", "mate" + str(pid))
                from core.characters import get_character
                char = get_character(char_id)
                sx, sy = self.map.spawns[pid % len(self.map.spawns)]
                self.players[pid] = Player(pid, sx, sy, char.color, char_id)
                self.net.send(addr, {"t": "assign", "id": pid})
            elif t == "input":
                pid = msg.get("i")
                if pid in self.net.inputs:
                    self.net.inputs[pid] = msg

    def _check_timeouts(self):
        now = time.time()
        stale = [pid for pid, t in self.net.last_seen.items()
                 if now - t > CLIENT_TIMEOUT]
        for pid in stale:
            self.net.remove_client(pid)
            if pid in self.players:
                del self.players[pid]

    def _update_beacon(self):
        self.beacon.set_extra(
            map=self.map.name,
            players=len(self.players),
            mode=self.mode.name,
        )

    # ------------------------------------------------------------------
    # Simulation
    # ------------------------------------------------------------------
    def _spawn_bullet(self, owner_pid: int, angle: float, weapon):
        p = self.players[owner_pid]
        bx = p.x + math.cos(angle) * 22
        by = p.y + math.sin(angle) * 22
        bid = self.next_bid
        self.next_bid += 1
        self.bullets.append(Bullet(bid, bx, by, angle, owner_pid, weapon))

    def _fire_weapon(self, pid: int, angle: float):
        p = self.players[pid]
        weapon = WEAPONS.get(p.weapon_id, WEAPONS["glock"])

        if weapon.pellets == 1:
            self._spawn_bullet(pid, angle, weapon)
        else:
            base = math.degrees(angle)
            half_spread = weapon.spread * (weapon.pellets - 1) / 2
            for i in range(weapon.pellets):
                off = math.radians(base - half_spread + i * weapon.spread)
                self._spawn_bullet(pid, off, weapon)

    def update(self, dt: float):
        self._check_timeouts()

        if self.paused or not self.mode.running:
            return

        winner = self.mode.update(dt, self)
        if winner:
            self.paused = True
            self.game_over_data = winner
            return

        # Gather local input
        keys = pygame.key.get_pressed()
        mx, my = pygame.mouse.get_pos()
        self.local_input = {
            "k": keys_to_str(keys),
            "m": [mx, my],
            "f": pygame.mouse.get_pressed()[0],
        }

        # Update players
        for pid, p in self.players.items():
            if not p.alive:
                p.respawn_timer -= dt
                if p.respawn_timer <= 0 and self.mode.on_death(p, self):
                    p.alive = True
                    p.hp = p.max_hp
                    p.x, p.y = self.map.spawns[pid % len(self.map.spawns)]
                continue

            inp = self.local_input if pid == 0 else self.net.inputs.get(pid, {})
            k = inp.get("k", "")
            m = inp.get("m", [p.x, p.y])

            vx, vy = 0, 0
            if "w" in k:
                vy -= 1
            if "s" in k:
                vy += 1
            if "a" in k:
                vx -= 1
            if "d" in k:
                vx += 1
            if vx and vy:
                f = 0.70710678
                vx *= f
                vy *= f

            p.x += vx * PLAYER_SPEED * dt
            p.y += vy * PLAYER_SPEED * dt
            p.x, p.y = resolve_walls(p.x, p.y, PLAYER_SIZE, self.walls)
            p.angle = math.atan2(m[1] - p.y, m[0] - p.x)

            if p.cooldown > 0:
                p.cooldown -= dt
            if inp.get("f") and p.cooldown <= 0:
                self._fire_weapon(pid, p.angle)
                weapon = WEAPONS.get(p.weapon_id, WEAPONS["glock"])
                p.cooldown = weapon.cooldown

        # Update bullets
        new_bullets = []
        for b in self.bullets:
            b.update(dt)
            if b.life <= 0:
                continue

            br = pygame.Rect(b.x - 3, b.y - 3, 6, 6)
            if any(br.colliderect(w) for w in self.walls):
                continue

            hit = False
            for pid, p in self.players.items():
                if p.pid == b.owner or not p.alive:
                    continue
                if p.rect().collidepoint(b.x, b.y):
                    p.hp -= b.damage
                    hit = True
                    if p.hp <= 0:
                        p.alive = False
                        killer = self.players.get(b.owner)
                        self.mode.on_kill(killer, p, self)
                        if self.mode.on_death(p, self):
                            p.respawn_timer = RESPAWN_TIME
                        else:
                            p.respawn_timer = 999999
                    break
            if hit and not b.pierce:
                continue
            new_bullets.append(b)
        self.bullets = new_bullets

    def _get_map_state(self):
        return {
            "id": self.map_id,
            "name": self.map.name,
            "walls": self.map.walls,
        }

    def _build_state(self):
        state = build_state(self.players, self.bullets, self._get_map_state())
        state["mode"] = self.mode.name
        state["timer"] = self.mode.timer
        if self.game_over_data:
            state["game_over"] = self.game_over_data
        return state

    # ------------------------------------------------------------------
    # Pause menu
    # ------------------------------------------------------------------
    def _rematch(self):
        """Reset match state without disconnecting anyone."""
        self.mode = get_mode("deathmatch")
        self.mode.setup(self)
        self.game_over_data = None
        self.paused = False
        self.bullets = []
        for pid, p in self.players.items():
            p.alive = True
            p.hp = p.max_hp
            p.score = 0
            p.kills = 0
            p.deaths = 0
            p.cooldown = 0.0
            p.x, p.y = self.map.spawns[pid % len(self.map.spawns)]

    def _handle_pause_click(self):
        mx, my = pygame.mouse.get_pos()
        buttons = self.game_over_buttons if self.game_over_data else self.pause_buttons
        for label, data in buttons.items():
            if data["rect"].collidepoint(mx, my):
                if label == "Resume":
                    self.paused = False
                elif label == "REMATCH":
                    self._rematch()
                elif label == "Return to Menu":
                    self.running = False
                    from scenes.menu import MenuScene
                    self.next_scene = MenuScene(self.screen, self.clock)

    # ------------------------------------------------------------------
    # Frame
    # ------------------------------------------------------------------
    def draw(self):
        state = self._build_state()
        draw_arena(self.screen, state, local_pid=0, show_scores=True)

        tip_font = pygame.font.Font(None, 26)
        ip = get_ip()
        tip = tip_font.render(
            f"HOSTING on {ip}:{PORT}  —  tell friends this IP",
            True, (255, 255, 255)
        )
        self.screen.blit(tip, (12, 720 - 28))

        if self.game_over_data:
            mx, my = pygame.mouse.get_pos()
            from render import draw_win_screen
            draw_win_screen(self.screen, self.game_over_data, self.game_over_buttons, (mx, my))
        elif self.paused:
            mx, my = pygame.mouse.get_pos()
            draw_pause_menu(self.screen, self.pause_buttons, (mx, my))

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
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.paused = not self.paused
                if event.type == pygame.MOUSEBUTTONDOWN and self.paused:
                    self._handle_pause_click()

            self.handle_packets()
            self.update(dt)
            self.draw()

            self._broadcast_accum += dt
            if self._broadcast_accum >= self._broadcast_interval:
                self._broadcast_accum -= self._broadcast_interval
                self.net.broadcast(self._build_state())

            self.beacon.tick()
            self._update_beacon()
            pygame.display.flip()
        self.beacon.close()
        return self.next_scene
