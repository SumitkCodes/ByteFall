import math
import os
import time
import random
import pygame
from config import FPS, PLAYER_SIZE, PLAYER_SPEED, RESPAWN_TIME, PORT, KNOCKBACK_FORCE, CHARGE_PASSIVE, CHARGE_DAMAGE, CHARGE_KILL_BONUS
from core.entities import Player, Bullet
from core.physics import resolve_walls
from core.utils import keys_to_str, get_ip
from core.weapon import WEAPONS
from core.maps import get_map
from core.gamemode import get_mode
from net.host import HostNet, CLIENT_TIMEOUT
from core.session import can_join
from net.discovery import DiscoveryBeacon
from net.protocol import decode, build_state
from core.display import handle_display_event
from core.abilities import ABILITIES, cancel_ability, cleanup_reels
from core.chat import ChatOverlay, sanitize_message
from render import draw_arena, draw_pause_menu


class HostArena:
    def __init__(self, screen, clock, map_id: str = "warehouse", char_id: str = "vector",
                 existing_net=None, existing_players=None, username: str = "Host", skin: int = 0):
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
            self.players = existing_players or {0: Player(0, *self.map.spawns[0], char.color, char_id, skin)}
            for p in self.players.values():
                p.alive = True
                p.hp = p.max_hp
                p.x, p.y = self.map.spawns[p.pid % len(self.map.spawns)]
        else:
            self.net = HostNet()
            self.players = {0: Player(0, *self.map.spawns[0], char.color, char_id, skin)}
        self.players[0].name = username
        self.bullets = []
        self.next_bid = 1
        self.hits = []
        self.damage_numbers = []
        self.flash_intensity = 0.0
        self.hack_packets = []
        self.beams = []
        self.reels = []
        self.vfx = []
        self.particles = []
        self.ground_decals = []
        self.bombs = []
        self.buffs = []
        self.buff_spawn_timer = 6.0
        self._next_buff_id = 1
        self._buff_spots = self._make_buff_spots()
        self.shake = None
        self.screen_effect = None
        self.ability_popup = None
        self.chat = ChatOverlay()
        self.chat_messages = []
        self._next_chat_id = 1
        self._chat_last_at = {}

        # Set ability IDs and test-mode charge
        for p in self.players.values():
            from core.characters import get_character
            ch = get_character(p.char_id)
            p.ability_id = ch.ability_id
            if os.environ.get("BYTEFALL_TEST"):
                p.charge = 100.0

        self.mode = get_mode("deathmatch")
        self.mode.setup(self)

        self.local_input = {"k": "", "m": [0, 0], "f": False}

        # LAN discovery
        self.beacon = DiscoveryBeacon(port=PORT)
        self._update_beacon()

        # Broadcast rate limiting (30 Hz)
        self._broadcast_interval = 1.0 / 30.0
        self._broadcast_accum = 0.0

        # Footstep timing (local player only)
        self._footstep_timer = 0.0
        self._footstep_interval = 0.32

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
        # All remote commands arrive here. The host maps the sender's UDP
        # endpoint to a player before accepting controls, chat, or leave.
        for data, addr in self.net.pump():
            try:
                msg = decode(data)
            except Exception:
                continue
            t = msg.get("t")
            if t == "join":
                # A late join enters the running match after ID assignment.
                existing_pid = self.net.pid_for_addr(addr)
                if existing_pid is not None:
                    self.net.send(addr, {"t": "assign", "id": existing_pid})
                    self.net.send(addr, {"t": "start"})
                    continue
                if not can_join(len(self.players)):
                    self.net.send(addr, {"t": "reject", "reason": "BYTEFALL session is full (4 players)."})
                    continue
                pid = self.net.add_client(addr)
                char_id = msg.get("ch", "mate" + str(pid))
                name = msg.get("n", "Player")
                from core.characters import get_character
                char = get_character(char_id)
                sx, sy = self.map.spawns[pid % len(self.map.spawns)]
                self.players[pid] = Player(pid, sx, sy, char.color, char_id, msg.get("sk", 0))
                self.players[pid].ability_id = char.ability_id
                self.players[pid].name = name
                self.players[pid].spawn_timer = 2.0
                if os.environ.get("BYTEFALL_TEST"):
                    self.players[pid].charge = 100.0
                self.net.send(addr, {"t": "assign", "id": pid})
                # Mid-game join: tell client to go straight to arena
                self.net.send(addr, {"t": "start"})
                # Notify everyone that a player joined
                self.vfx.append({
                    "type": "join_popup",
                    "name": name,
                    "color": char.color,
                    "life": 2.0, "max_life": 2.0,
                })
            elif t == "input":
                pid = self.net.pid_for_addr(addr)
                if pid in self.net.inputs:
                    # Keep the latest controls; the host simulates the result.
                    self.net.inputs[pid] = msg
            elif t == "chat":
                pid = self.net.pid_for_addr(addr)
                self._add_chat(pid, msg.get("text"))
            elif t == "leave":
                pid = self.net.pid_for_addr(addr)
                if pid is not None:
                    player = self.players.get(pid)
                    if player:
                        cancel_ability(player, self)
                    self.net.remove_client(pid)
                    self.players.pop(pid, None)

    def _add_chat(self, pid, text):
        # The host validates, rate-limits, orders, and echoes chat in snapshots.
        if pid not in self.players:
            return
        message = sanitize_message(text)
        now = time.time()
        if not message or now - self._chat_last_at.get(pid, 0) < 0.35:
            return
        self._chat_last_at[pid] = now
        self.chat_messages.append({"id": self._next_chat_id, "name": self.players[pid].name, "text": message})
        self._next_chat_id += 1
        self.chat_messages = self.chat_messages[-20:]

    def _check_timeouts(self):
        now = time.time()
        stale = [pid for pid, t in self.net.last_seen.items()
                 if now - t > CLIENT_TIMEOUT]
        for pid in stale:
            player = self.players.get(pid)
            if player:
                cancel_ability(player, self)
            self.net.remove_client(pid)
            if pid in self.players:
                del self.players[pid]

    def _update_beacon(self):
        self.beacon.set_extra(
            map=self.map.name,
            players=len(self.players),
            mode=self.mode.name,
        )

    def _make_buff_spots(self):
        width, height = self.screen.get_size()
        spots = []
        for x in range(80, width - 79, 80):
            for y in range(80, height - 79, 80):
                space = pygame.Rect(x - PLAYER_SIZE // 2, y - PLAYER_SIZE // 2, PLAYER_SIZE, PLAYER_SIZE)
                if not any(space.colliderect(wall) for wall in self.walls):
                    spots.append((x, y))
        return spots

    def _tick_buffs(self, dt):
        self.buff_spawn_timer -= dt
        if self.buff_spawn_timer <= 0:
            self.buff_spawn_timer = 10.0
            if len(self.buffs) < 2:
                spots = [spot for spot in self._buff_spots
                         if all(math.hypot(spot[0] - buff["x"], spot[1] - buff["y"]) > 80 for buff in self.buffs)]
                if spots:
                    x, y = random.choice(spots)
                    self.buffs.append({"id": self._next_buff_id, "kind": random.choice(("health", "ammo", "speed")),
                                       "x": x, "y": y, "life": 18.0})
                    self._next_buff_id += 1

        remaining = []
        for buff in self.buffs:
            buff["life"] -= dt
            if buff["life"] <= 0:
                continue
            collected = False
            for player in self.players.values():
                if not player.alive or math.hypot(player.x - buff["x"], player.y - buff["y"]) > PLAYER_SIZE // 2 + 14:
                    continue
                kind = buff["kind"]
                if kind == "health" and player.hp < player.max_hp:
                    player.hp = min(player.max_hp, player.hp + 35)
                elif kind == "ammo" and player.ammo < WEAPONS.get(player.weapon_id, WEAPONS["glock"]).max_ammo:
                    player.ammo = WEAPONS.get(player.weapon_id, WEAPONS["glock"]).max_ammo
                    player.reloading = False
                    player.reload_timer = 0.0
                elif kind == "speed":
                    player.speed_boost_timer = 5.0
                else:
                    continue
                collected = True
                self.vfx.append({"type": "burst", "x": buff["x"], "y": buff["y"],
                                 "color": {"health": (92, 232, 144), "ammo": (255, 210, 95), "speed": (95, 203, 255)}[kind],
                                 "life": 0.35, "max_life": 0.35, "radius": 30})
                break
            if not collected:
                remaining.append(buff)
        self.buffs = remaining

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

        # Reload or out of ammo
        if p.reloading:
            return
        if weapon.max_ammo > 0 and p.ammo <= 0:
            p.reloading = True
            p.reload_timer = weapon.reload_time
            return

        # Ability modifiers
        actual_angle = angle
        pierce_walls = False
        extra_damage = 1.0
        cooldown_mult = 1.0
        pierce_players = False

        if p.ult_active:
            if p.ability_id == "directors_cut":
                data = p.ult_data
                if data.get("shots", 0) >= data.get("max_shots", 5):
                    return
                data["shots"] = data.get("shots", 0) + 1
                # Bullets will be marked with bounce after creation
            elif p.ability_id == "open_bar":
                # No gun modifiers during boat ram
                pass
            elif p.ability_id == "truth_nuke":
                # No gun modifiers during bomb aim/flight
                pass

        if weapon.pellets == 1:
            b = Bullet(self.next_bid, 0, 0, actual_angle, pid, weapon)
            b.damage *= extra_damage
            b.pierce_walls = pierce_walls
            b.pierce_players = pierce_players
            # Spectre: bouncing popcorn bullets
            if p.ult_active and p.ability_id == "directors_cut":
                b.max_bounces = 12
                b.trail = True
                b.life = 3.0
                # Spray-and-pray: random initial scatter + slower speed
                speed = math.hypot(b.vx, b.vy)
                angle = math.atan2(b.vy, b.vx) + math.radians(random.uniform(-20, 20))
                speed *= 0.75
                b.vx = math.cos(angle) * speed
                b.vy = math.sin(angle) * speed
            self.next_bid += 1
            bx = p.x + math.cos(actual_angle) * 22
            by = p.y + math.sin(actual_angle) * 22
            b.x = bx
            b.y = by
            self.bullets.append(b)
        else:
            base = math.degrees(actual_angle)
            half_spread = weapon.spread * (weapon.pellets - 1) / 2
            for i in range(weapon.pellets):
                off = math.radians(base - half_spread + i * weapon.spread)
                b = Bullet(self.next_bid, 0, 0, off, pid, weapon)
                b.damage *= extra_damage
                b.pierce_walls = pierce_walls
                b.pierce_players = pierce_players
                if p.ult_active and p.ability_id == "directors_cut":
                    b.max_bounces = 12
                    b.trail = True
                    b.life = 3.0
                    speed = math.hypot(b.vx, b.vy)
                    angle = math.atan2(b.vy, b.vx) + math.radians(random.uniform(-20, 20))
                    speed *= 0.75
                    b.vx = math.cos(angle) * speed
                    b.vy = math.sin(angle) * speed
                self.next_bid += 1
                bx = p.x + math.cos(off) * 22
                by = p.y + math.sin(off) * 22
                b.x = bx
                b.y = by
                self.bullets.append(b)

        p.cooldown = weapon.cooldown * cooldown_mult
        from core.sounds import play_gunshot
        play_gunshot()
        if weapon.max_ammo > 0:
            p.ammo -= 1
        # Muzzle flash VFX
        muzzle_x = p.x + math.cos(p.angle) * 28
        muzzle_y = p.y + math.sin(p.angle) * 28
        self.vfx.append({
            "type": "muzzle_flash",
            "x": muzzle_x, "y": muzzle_y,
            "angle": p.angle,
            "life": 0.05, "max_life": 0.05,
        })

    def update(self, dt: float):
        # One authority advances movement, abilities, damage, buffs, and respawns
        # for both local host input and each remote player's latest input.
        self._check_timeouts()

        if self.paused or not self.mode.running:
            return

        # The host can enter the arena immediately, but the competitive clock
        # only starts while at least one opponent is connected.
        if len(self.players) >= 2:
            winner = self.mode.update(dt, self)
            if winner:
                self.paused = True
                self.game_over_data = winner
                return

        # Gather local input
        keys = pygame.key.get_pressed()
        mx, my = pygame.mouse.get_pos()
        self.local_input = {
            "k": "" if self.chat.active else keys_to_str(keys),
            "m": [mx, my],
            "f": False if self.chat.active else pygame.mouse.get_pressed()[0],
            "u": False if self.chat.active else keys[pygame.K_e],
            "r": False if self.chat.active else keys[pygame.K_r],
            "sp": False if self.chat.active else keys[pygame.K_SPACE],
        }

        # Update players
        for pid, p in self.players.items():
            if not p.alive:
                cancel_ability(p, self)
                p.respawn_timer -= dt
                if p.respawn_timer <= 0 and self.mode.on_death(p, self):
                    p.alive = True
                    p.hp = p.max_hp
                    p.charge = 100.0 if os.environ.get("BYTEFALL_TEST") else 0.0
                    p.ult_active = False
                    p.ult_timer = 0.0
                    p.ult_data = {}
                    p.inverted = False
                    p.invert_timer = 0.0
                    p.aim_inverted = False
                    p.marked = False
                    p.mark_timer = 0.0
                    p.spawn_timer = 1.5
                    p.ammo = WEAPONS.get(p.weapon_id, WEAPONS["glock"]).max_ammo
                    p.reloading = False
                    p.reload_timer = 0.0
                    p.dash_cooldown = 0.0
                    p.speed_boost_timer = 0.0
                    p.kb_x = 0.0
                    p.kb_y = 0.0
                    p.last_killer_pid = -1
                    p.x, p.y = self.map.spawns[pid % len(self.map.spawns)]
                continue

            # Passive charge (instant in test mode)
            if os.environ.get("BYTEFALL_TEST"):
                p.charge = 100.0
            else:
                p.charge = min(100.0, p.charge + CHARGE_PASSIVE * dt)

            # Spawn protection decay
            if p.spawn_timer > 0:
                p.spawn_timer -= dt
                if p.spawn_timer < 0:
                    p.spawn_timer = 0.0
            if p.speed_boost_timer > 0:
                p.speed_boost_timer = max(0.0, p.speed_boost_timer - dt)

            inp = self.local_input if pid == 0 else self.net.inputs.get(pid, {})

            # Ability activation
            ability_pressed = bool(inp.get("u"))
            if ability_pressed and not p.ability_held and p.charge >= 100.0 and not p.ult_active:
                ability = ABILITIES.get(p.ability_id)
                if ability:
                    ability.on_activate(p, self)
            p.ability_held = ability_pressed

            # Ability tick
            if p.ult_active:
                ability = ABILITIES.get(p.ability_id)
                if ability and ability.on_tick:
                    ability.on_tick(p, self, dt)

            # Decay debuffs
            if p.invert_timer > 0:
                p.invert_timer -= dt
                if p.invert_timer <= 0:
                    p.inverted = False
                    p.aim_inverted = False
            if p.mark_timer > 0:
                p.mark_timer -= dt
                if p.mark_timer <= 0:
                    p.marked = False

            # Reload timer
            if p.reloading:
                p.reload_timer -= dt
                if p.reload_timer <= 0:
                    p.reloading = False
                    p.reload_timer = 0.0
                    weapon = WEAPONS.get(p.weapon_id, WEAPONS["glock"])
                    p.ammo = weapon.max_ammo

            # Manual reload
            if inp.get("r") and not p.reloading:
                weapon = WEAPONS.get(p.weapon_id, WEAPONS["glock"])
                if weapon.max_ammo > 0 and p.ammo < weapon.max_ammo:
                    p.reloading = True
                    p.reload_timer = weapon.reload_time

            # Movement
            k = inp.get("k", "")
            m = inp.get("m", [p.x, p.y])

            vx, vy = 0, 0
            is_moving = False
            # Handle inverted controls (Vector hack)
            if p.inverted:
                if "w" in k: vy += 1
                if "s" in k: vy -= 1
                if "a" in k: vx += 1
                if "d" in k: vx -= 1
            else:
                if "w" in k: vy -= 1
                if "s" in k: vy += 1
                if "a" in k: vx -= 1
                if "d" in k: vx += 1

            if vx and vy:
                f = 0.70710678
                vx *= f
                vy *= f

            # Dash activation
            dash_pressed = bool(inp.get("sp"))
            if dash_pressed and not p.dash_held and p.dash_cooldown <= 0 and (vx != 0 or vy != 0):
                p.dash_cooldown = 0.3
            p.dash_held = dash_pressed

            # Ability + dash movement modifiers
            speed_mult = 1.3 if p.speed_boost_timer > 0 else 1.0
            block_move = False
            is_dashing = p.dash_cooldown > 0.15
            if is_dashing:
                speed_mult = max(speed_mult, 2.5)
            if p.ult_active:
                if p.ability_id == "truth_nuke" and p.ult_data.get("phase") == "aim":
                    block_move = True
                elif p.ability_id == "open_bar" and p.ult_data.get("phase") == "boating":
                    speed_mult = max(speed_mult, 1.8)
                elif p.ability_id == "chi_blast" and p.ult_data.get("phase") == "windup":
                    block_move = True
                elif p.ability_id == "directors_cut":
                    speed_mult = max(speed_mult, 1.67)

            if not block_move:
                p.x += (vx * PLAYER_SPEED * speed_mult + p.kb_x) * dt
                p.y += (vy * PLAYER_SPEED * speed_mult + p.kb_y) * dt
                if vx != 0 or vy != 0:
                    is_moving = True

            # Dash trail particles
            if is_dashing and (vx != 0 or vy != 0):
                for _ in range(2):
                    self.particles.append({
                        "x": p.x + random.uniform(-8, 8),
                        "y": p.y + random.uniform(-8, 8),
                        "vx": random.uniform(-40, 40),
                        "vy": random.uniform(-40, 40),
                        "life": random.uniform(0.1, 0.25),
                        "max_life": 0.25,
                        "color": (200, 220, 255),
                        "size": random.randint(2, 4),
                    })

            p.kb_x *= max(0, 1 - 12 * dt)
            p.kb_y *= max(0, 1 - 12 * dt)
            p.x, p.y = resolve_walls(p.x, p.y, PLAYER_SIZE, self.walls)
            # Vector's hack flips mouse aim by 180 degrees.
            if p.aim_inverted:
                p.angle = math.atan2(p.y - m[1], p.x - m[0])
            else:
                p.angle = math.atan2(m[1] - p.y, m[0] - p.x)

            # Shooting
            can_fire = p.cooldown <= 0 and not p.reloading and not is_dashing
            if p.ult_active and p.ability_id == "open_bar" and p.ult_data.get("phase") == "boating":
                can_fire = False
            if p.ult_active and p.ability_id == "chi_blast" and p.ult_data.get("phase") == "windup":
                can_fire = False

            # Footsteps (local player only)
            if pid == 0 and is_moving and p.spawn_timer <= 0:
                self._footstep_timer -= dt
                if self._footstep_timer <= 0:
                    self._footstep_timer = self._footstep_interval
                    from core.sounds import play_footstep
                    play_footstep()

            if can_fire:
                p.cooldown -= dt
                if inp.get("f") and p.cooldown <= 0:
                    self._fire_weapon(pid, p.angle)
            else:
                p.cooldown -= dt
            p.dash_cooldown = max(0.0, p.dash_cooldown - dt)

        self._tick_buffs(dt)

        # Update hack packets (Vector)
        new_packets = []
        for hp in self.hack_packets:
            hp.update(dt)
            if hp.life <= 0:
                continue
            hit = False
            hr = pygame.Rect(hp.x - hp.radius, hp.y - hp.radius, hp.radius * 2, hp.radius * 2)
            for pid, p in self.players.items():
                if p.pid == hp.owner or not p.alive:
                    continue
                if p.rect().colliderect(hr):
                    p.inverted = True
                    p.invert_timer = 2.0
                    p.marked = True
                    p.mark_timer = 2.0
                    self.hits.append({"v": p.pid, "d": 0, "x": p.x, "y": p.y, "type": "hack"})
                    hit = True
                    break
            if not hit:
                new_packets.append(hp)
        self.hack_packets = new_packets

        # Update bullets
        new_bullets = []
        for b in self.bullets:
            b.update(dt)
            if b.life <= 0:
                continue

            br = pygame.Rect(b.x - 3, b.y - 3, 6, 6)

            # Handle bouncing bullets (Spectre's Phase Barrage popcorn)
            bounced = False
            if getattr(b, "max_bounces", 0) > 0 and getattr(b, "bounces", 0) < b.max_bounces:
                for w in self.walls:
                    if br.colliderect(w):
                        overlap_left = br.right - w.left
                        overlap_right = w.right - br.left
                        overlap_top = br.bottom - w.top
                        overlap_bottom = w.bottom - br.top
                        overlap_x = min(overlap_left, overlap_right)
                        overlap_y = min(overlap_top, overlap_bottom)

                        # Chaotic popcorn bounce: random scatter instead of perfect reflection
                        speed = math.hypot(b.vx, b.vy)
                        if overlap_x <= overlap_y:
                            base_angle = math.atan2(b.vy, -b.vx)
                            if br.centerx < w.centerx:
                                b.x -= overlap_left
                            else:
                                b.x += overlap_right
                        else:
                            base_angle = math.atan2(-b.vy, b.vx)
                            if br.centery < w.centery:
                                b.y -= overlap_top
                            else:
                                b.y += overlap_bottom

                        scatter = math.radians(random.uniform(-50, 50))
                        new_angle = base_angle + scatter
                        b.vx = math.cos(new_angle) * speed
                        b.vy = math.sin(new_angle) * speed

                        b.bounces += 1
                        bounced = True
                        break

            if not bounced:
                wall_hit = any(br.colliderect(w) for w in self.walls)
                if wall_hit and not getattr(b, "pierce_walls", False):
                    continue

            hit_players = []
            for pid, p in self.players.items():
                if p.pid == b.owner or not p.alive:
                    continue
                if p.spawn_timer > 0:
                    continue
                if p.rect().collidepoint(b.x, b.y):
                    hit_players.append(p)

            if not hit_players:
                new_bullets.append(b)
                continue

            for p in hit_players:
                # Knockback
                speed = math.hypot(b.vx, b.vy)
                if speed > 0:
                    p.kb_x = (b.vx / speed) * KNOCKBACK_FORCE
                    p.kb_y = (b.vy / speed) * KNOCKBACK_FORCE

                # Damage calculation
                damage = b.damage

                p.hp -= damage
                self.hits.append({"v": p.pid, "d": int(damage), "x": b.x, "y": b.y})

                # Charge for damage dealt
                dealer = self.players.get(b.owner)
                if dealer:
                    dealer.charge = min(100.0, dealer.charge + damage * CHARGE_DAMAGE)

                # Spectre mark
                if dealer and dealer.ult_active and dealer.ability_id == "directors_cut":
                    p.marked = True
                    p.mark_timer = 3.0

                if p.hp <= 0:
                    p.alive = False
                    p.last_killer_pid = b.owner
                    killer = self.players.get(b.owner)
                    self.mode.on_kill(killer, p, self)
                    if self.mode.on_death(p, self):
                        p.respawn_timer = RESPAWN_TIME
                    else:
                        p.respawn_timer = 999999
                    # Kill charge bonus
                    if killer:
                        killer.charge = min(100.0, killer.charge + CHARGE_KILL_BONUS)

            if not getattr(b, "pierce_players", False):
                continue
            new_bullets.append(b)
        self.bullets = new_bullets

        # Update beams (visual decay)
        for beam in self.beams:
            beam["life"] -= dt
        self.beams = [b for b in self.beams if b["life"] > 0]

        # Update reels (Cipher)
        cleanup_reels(self)

    def _get_map_state(self):
        return {
            "id": self.map_id,
            "name": self.map.name,
            "walls": self.map.walls,
        }

    def _build_state(self):
        # Clients render this result; they do not decide hits or scores.
        state = build_state(self.players, self.bullets, self._get_map_state())
        state["mode"] = self.mode.name
        state["timer"] = self.mode.timer
        state["hits"] = self.hits
        state["beams"] = self.beams
        state["reels"] = [r if isinstance(r, dict) else r.to_dict() for r in self.reels]
        # Cap visual arrays to keep compressed UDP snapshots small.
        MAX_VFX = 12
        MAX_PARTICLES = 15
        MAX_DECALS = 8
        MAX_BEAMS = 8
        MAX_HACKS = 8
        MAX_BULLETS = 20
        MAX_HITS = 10
        state["b"] = state["b"][-MAX_BULLETS:]
        state["hits"] = self.hits[-MAX_HITS:]
        state["hack_packets"] = [hp.to_dict() for hp in self.hack_packets[-MAX_HACKS:]]
        state["vfx"] = [dict(v) for v in self.vfx[-MAX_VFX:]]
        state["bombs"] = self.bombs[-4:]
        state["buffs"] = [dict(buff) for buff in self.buffs]
        state["particles"] = self.particles[-MAX_PARTICLES:]
        state["shake"] = self.shake
        state["ground_decals"] = self.ground_decals[-MAX_DECALS:]
        state["screen_effect"] = self.screen_effect
        state["ability_popup"] = self.ability_popup
        state["chat"] = self.chat_messages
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
        self.hack_packets = []
        self.beams = []
        self.reels = []
        self.vfx = []
        self.bombs = []
        self.buffs = []
        self.buff_spawn_timer = 6.0
        self.particles = []
        self.ground_decals = []
        self.shake = None
        self.screen_effect = None
        self.ability_popup = None
        self.hits = []
        for pid, p in self.players.items():
            p.alive = True
            p.hp = p.max_hp
            p.score = 0
            p.kills = 0
            p.deaths = 0
            p.cooldown = 0.0
            p.kb_x = 0.0
            p.kb_y = 0.0
            p.charge = 100.0 if os.environ.get("BYTEFALL_TEST") else 0.0
            p.ult_active = False
            p.ult_timer = 0.0
            p.ult_data = {}
            p.inverted = False
            p.invert_timer = 0.0
            p.aim_inverted = False
            p.marked = False
            p.mark_timer = 0.0
            p.ammo = WEAPONS.get(p.weapon_id, WEAPONS["glock"]).max_ammo
            p.reloading = False
            p.reload_timer = 0.0
            p.dash_cooldown = 0.0
            p.speed_boost_timer = 0.0
            p.dash_held = False
            p.ability_held = False
            p.spawn_timer = 0.0
            p.last_killer_pid = -1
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
        draw_arena(self.screen, state, local_pid=0, show_scores=True,
                   damage_numbers=self.damage_numbers, flash_intensity=self.flash_intensity)

        tip_font = pygame.font.Font(None, 26)
        ip = get_ip()
        tip = tip_font.render(
            f"HOSTING on {ip}:{PORT}  |  tell friends this IP",
            True, (255, 255, 255)
        )
        self.screen.blit(tip, (12, self.screen.get_height() - 28))

        if len(self.players) < 2 and not self.game_over_data and not self.paused:
            waiting_font = pygame.font.Font(None, 30)
            waiting = waiting_font.render("WAITING FOR PLAYERS  |  Share the host IP below", True, (205, 240, 255))
            panel = waiting.get_rect(center=(self.screen.get_width() // 2, 98)).inflate(28, 14)
            pygame.draw.rect(self.screen, (12, 20, 32), panel, border_radius=10)
            pygame.draw.rect(self.screen, (60, 170, 220), panel, 2, border_radius=10)
            self.screen.blit(waiting, waiting.get_rect(center=panel.center))

        if self.game_over_data:
            mx, my = pygame.mouse.get_pos()
            from render import draw_win_screen
            draw_win_screen(self.screen, self.game_over_data, self.game_over_buttons, (mx, my))
        elif self.paused:
            mx, my = pygame.mouse.get_pos()
            draw_pause_menu(self.screen, self.pause_buttons, (mx, my))
        self.chat.draw(self.screen, self.chat_messages)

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
                    self._add_chat(0, submitted)
                if consumed:
                    continue
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.paused = not self.paused
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.paused:
                    self._handle_pause_click()

            self.handle_packets()
            self.update(dt)

            # Update local visuals
            for dn in self.damage_numbers:
                dn["y"] -= 45 * dt
                dn["life"] -= dt
            self.damage_numbers = [dn for dn in self.damage_numbers if dn["life"] > 0]
            if self.flash_intensity > 0:
                self.flash_intensity = max(0, self.flash_intensity - 4 * dt)

            # Update VFX
            for v in self.vfx:
                v["life"] -= dt
            self.vfx = [v for v in self.vfx if v["life"] > 0]
            if self.ability_popup:
                self.ability_popup["life"] -= dt
                if self.ability_popup["life"] <= 0:
                    self.ability_popup = None

            # Update particles
            for p in self.particles:
                p["life"] -= dt
            self.particles = [p for p in self.particles if p["life"] > 0]

            # Update ground decals
            for d in self.ground_decals:
                d["life"] -= dt
            self.ground_decals = [d for d in self.ground_decals if d["life"] > 0]

            # Update shake
            if self.shake:
                self.shake["life"] -= dt
                if self.shake["life"] <= 0:
                    self.shake = None

            self.draw()

            self._broadcast_accum += dt
            if self._broadcast_accum >= self._broadcast_interval:
                self._broadcast_accum -= self._broadcast_interval
                # Send the current authoritative match state about 30 times/s.
                # Process hits for local visuals before clearing
                for hit in self.hits:
                    self.damage_numbers.append({
                        "text": f"-{hit['d']}",
                        "x": hit["x"],
                        "y": hit["y"],
                        "life": 0.5,
                        "max_life": 0.5,
                    })
                    if hit["v"] == 0:
                        self.flash_intensity = 1.0
                self.net.broadcast(self._build_state())
                self.hits = []

            self.beacon.tick()
            self._update_beacon()
            pygame.display.flip()
        self.beacon.close()
        return self.next_scene
