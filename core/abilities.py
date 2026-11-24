"""Character abilities - cinematic powers with big visuals."""

import math
import random
from dataclasses import dataclass
from typing import Dict, Callable
from config import PLAYER_SIZE, SCREEN_W, SCREEN_H, RESPAWN_TIME


@dataclass
class Ability:
    name: str
    on_activate: Callable = None
    on_tick: Callable = None
    on_end: Callable = None


# ---------------------------------------------------------------------------
# Vector - Packet Scramble (auto-target hacking)
# ---------------------------------------------------------------------------

def _vector_activate(p, arena):
    # Find nearest enemy
    nearest = None
    nearest_dist = 99999
    for target in arena.players.values():
        if target.pid == p.pid or not target.alive:
            continue
        dist = math.hypot(target.x - p.x, target.y - p.y)
        if dist < nearest_dist:
            nearest_dist = dist
            nearest = target

    if nearest and nearest_dist < 600:
        nearest.inverted = True
        nearest.aim_inverted = True
        nearest.invert_timer = 4.0
        # Cinematic: circuit line + glitch particles
        arena.vfx.append({
            "type": "circuit",
            "x1": p.x, "y1": p.y,
            "x2": nearest.x, "y2": nearest.y,
            "life": 0.6, "max_life": 0.6,
            "color": (0, 255, 100),
        })
        # Glitch burst on victim
        arena.vfx.append({
            "type": "glitch_burst",
            "x": nearest.x, "y": nearest.y,
            "life": 2.5, "max_life": 2.5,
            "color": (0, 255, 100),
        })
        for _ in range(12):
            arena.particles.append({
                "x": nearest.x, "y": nearest.y,
                "vx": random.uniform(-80, 80),
                "vy": random.uniform(-80, 80),
                "life": random.uniform(0.3, 0.8),
                "max_life": 0.8,
                "color": (0, 255, 100),
                "size": random.randint(2, 4),
            })
    else:
        # No target - just a burst, charge refunded partially
        p.charge = 50.0
        arena.vfx.append({
            "type": "burst",
            "x": p.x, "y": p.y,
            "color": (0, 255, 100),
            "life": 0.4, "max_life": 0.4,
            "radius": 40,
        })
        return

    p.charge = 0.0
    p.ult_active = False
    arena.ability_popup = {"name": "Vector - Packet Scramble", "life": 1.5, "color": (0, 255, 100)}


# ---------------------------------------------------------------------------
# Spectre - Phase Barrage (slow-mo + B&W + light trails)
# ---------------------------------------------------------------------------

def _spectre_activate(p, arena):
    p.ult_active = True
    p.ult_timer = 30.0
    p.ult_data = {"shots": 0, "max_shots": 15, "phase": "active"}
    arena.screen_effect = {"type": "desaturate", "owner": p.pid, "life": 30.0}
    arena.ability_popup = {"name": "Spectre - Phase Barrage", "life": 1.5, "color": (255, 140, 0)}


def _spectre_tick(p, arena, dt):
    if p.ult_data.get("phase") == "active":
        p.ult_timer -= dt
        shots = p.ult_data.get("shots", 0)
        max_shots = p.ult_data.get("max_shots", 10)
        if shots >= max_shots or p.ult_timer <= 0:
            _spectre_end(p, arena)


def _spectre_end(p, arena):
    p.ult_active = False
    p.charge = 0.0
    p.ult_data = {}
    arena.screen_effect = None
    # Shutter flash
    arena.vfx.append({
        "type": "flash",
        "color": (255, 255, 255),
        "life": 0.15, "max_life": 0.15,
        "intensity": 0.8,
    })


# ---------------------------------------------------------------------------
# Warden - Overdrive (inflatable boat ram)
# ---------------------------------------------------------------------------

def _warden_activate(p, arena):
    p.ult_active = True
    p.ult_timer = 4.0
    p.ult_data = {"phase": "boating", "hit_ids": []}
    arena.ability_popup = {"name": "Warden - Overdrive", "life": 1.5, "color": (0, 180, 255)}
    # Splash burst on summon
    arena.vfx.append({
        "type": "burst",
        "x": p.x, "y": p.y,
        "color": (0, 180, 255),
        "life": 0.4, "max_life": 0.4,
        "radius": 55,
    })
    for _ in range(15):
        arena.particles.append({
            "x": p.x, "y": p.y,
            "vx": random.uniform(-120, 120),
            "vy": random.uniform(-120, 120),
            "life": random.uniform(0.2, 0.5),
            "max_life": 0.5,
            "color": (200, 240, 255),
            "size": random.randint(3, 6),
        })


def _warden_tick(p, arena, dt):
    if p.ult_data.get("phase") == "boating":
        # Wake foam particles behind the boat
        wake_x = p.x - math.cos(p.angle) * 22 + random.uniform(-12, 12)
        wake_y = p.y - math.sin(p.angle) * 22 + random.uniform(-12, 12)
        arena.particles.append({
            "x": wake_x, "y": wake_y,
            "vx": random.uniform(-15, 15),
            "vy": random.uniform(-15, 15),
            "life": random.uniform(0.3, 0.7),
            "max_life": 0.7,
            "color": random.choice([(220, 240, 255), (180, 220, 245), (200, 230, 250)]),
            "size": random.randint(3, 7),
        })

        # Boat ram collision
        boat_r = PLAYER_SIZE * 1.25
        hit_ids = p.ult_data.setdefault("hit_ids", [])
        for target in arena.players.values():
            if target.pid == p.pid or not target.alive:
                continue
            if target.pid in hit_ids:
                continue
            dist = math.hypot(target.x - p.x, target.y - p.y)
            if dist < boat_r + PLAYER_SIZE // 2:
                # Ram damage + heavy knockback
                target.hp -= 35
                if dist > 0:
                    target.kb_x = ((target.x - p.x) / dist) * 380
                    target.kb_y = ((target.y - p.y) / dist) * 380
                arena.hits.append({"v": target.pid, "d": 35, "x": target.x, "y": target.y})
                hit_ids.append(target.pid)

                # Big splash VFX
                arena.vfx.append({
                    "type": "burst",
                    "x": target.x, "y": target.y,
                    "color": (200, 230, 255),
                    "life": 0.35, "max_life": 0.35,
                    "radius": 45,
                })
                for _ in range(10):
                    arena.particles.append({
                        "x": target.x, "y": target.y,
                        "vx": random.uniform(-150, 150),
                        "vy": random.uniform(-150, 150),
                        "life": random.uniform(0.2, 0.5),
                        "max_life": 0.5,
                        "color": (220, 240, 255),
                        "size": random.randint(3, 6),
                    })

                if target.hp <= 0:
                    target.alive = False
                    killer = arena.players.get(p.pid)
                    arena.mode.on_kill(killer, target, arena)
                    if arena.mode.on_death(target, arena):
                        target.respawn_timer = RESPAWN_TIME
                    else:
                        target.respawn_timer = 999999

        p.ult_timer -= dt
        if p.ult_timer <= 0:
            p.ult_active = False
            p.charge = 0.0
            p.ult_data = {}
            # Deflate pop
            arena.vfx.append({
                "type": "burst",
                "x": p.x, "y": p.y,
                "color": (0, 140, 200),
                "life": 0.25, "max_life": 0.25,
                "radius": 35,
            })


# ---------------------------------------------------------------------------
# Sentinel - Rail Pulse (meditation + thick beam + shake)
# ---------------------------------------------------------------------------

def _sentinel_activate(p, arena):
    p.ult_active = True
    p.ult_timer = 1.5
    p.ult_data = {"phase": "windup"}
    p.ult_sprite = True  # swap to meditation photo
    arena.ability_popup = {"name": "Sentinel - Rail Pulse", "life": 1.5, "color": (255, 215, 0)}


def _sentinel_tick(p, arena, dt):
    if p.ult_data["phase"] == "windup":
        # Chi rings pulsing outward
        if random.random() < 0.15:
            arena.vfx.append({
                "type": "chi_ring",
                "x": p.x, "y": p.y,
                "radius": 30,
                "max_radius": 90,
                "life": 0.8, "max_life": 0.8,
                "color": (255, 215, 0),
            })
        # Levitation bob
        p.ult_data["bob"] = p.ult_data.get("bob", 0) + dt * 4
        p.ult_timer -= dt
        if p.ult_timer <= 0:
            _sentinel_fire(p, arena)
            p.ult_data["phase"] = "fired"
            p.ult_timer = 0.4
    elif p.ult_data["phase"] == "fired":
        p.ult_timer -= dt
        if p.ult_timer <= 0:
            p.ult_active = False
            p.charge = 0.0
            p.ult_data = {}
            p.ult_sprite = False


def _sentinel_fire(p, arena):
    from core.sounds import play_ability
    play_ability("chi_blast")
    angle = p.angle
    step = 6
    max_dist = max(SCREEN_W, SCREEN_H) * 2
    dx = math.cos(angle) * step
    dy = math.sin(angle) * step
    cx, cy = p.x, p.y
    end_x, end_y = cx, cy
    hit_ids = set()

    for _ in range(int(max_dist / step)):
        cx += dx
        cy += dy
        end_x, end_y = cx, cy
        if not (0 <= cx <= SCREEN_W and 0 <= cy <= SCREEN_H):
            break
        # Scorch marks along beam path
        if _ % 8 == 0:
            arena.ground_decals.append({
                "x": cx, "y": cy,
                "radius": random.uniform(10, 18),
                "color": (80, 60, 20),
                "life": 2.0, "max_life": 2.0,
            })
        for target in arena.players.values():
            if target.pid == p.pid or not target.alive:
                continue
            if target.pid in hit_ids:
                continue
            if target.rect().collidepoint(cx, cy):
                target.hp -= 75
                hit_ids.add(target.pid)
                arena.hits.append({"v": target.pid, "d": 75, "x": cx, "y": cy})
                if target.hp <= 0:
                    target.alive = False
                    killer = arena.players.get(p.pid)
                    arena.mode.on_kill(killer, target, arena)
                    if arena.mode.on_death(target, arena):
                        target.respawn_timer = RESPAWN_TIME
                    else:
                        target.respawn_timer = 999999
                break

    # Screen shake for everyone
    arena.shake = {"intensity": 12, "decay": 20, "life": 0.4}
    # Thick beam VFX
    arena.vfx.append({
        "type": "thick_beam",
        "x1": p.x, "y1": p.y,
        "x2": end_x, "y2": end_y,
        "life": 0.35, "max_life": 0.35,
        "color": (255, 215, 0),
        "width": 24,
    })
    # Core beam (white-hot center)
    arena.vfx.append({
        "type": "thick_beam",
        "x1": p.x, "y1": p.y,
        "x2": end_x, "y2": end_y,
        "life": 0.25, "max_life": 0.25,
        "color": (255, 255, 200),
        "width": 10,
    })
    # Beam particles
    for _ in range(20):
        t = random.random()
        px = p.x + (end_x - p.x) * t
        py = p.y + (end_y - p.y) * t
        arena.particles.append({
            "x": px, "y": py,
            "vx": random.uniform(-60, 60),
            "vy": random.uniform(-60, 60),
            "life": random.uniform(0.2, 0.5),
            "max_life": 0.5,
            "color": (255, 255, 150),
            "size": random.randint(3, 6),
        })
    # Flash
    arena.vfx.append({
        "type": "flash",
        "color": (255, 215, 0),
        "life": 0.2, "max_life": 0.2,
        "intensity": 0.6,
    })


# ---------------------------------------------------------------------------
# Nova - Core Burst (bomb with arc + explosion)
# ---------------------------------------------------------------------------

def _nova_activate(p, arena):
    p.ult_active = True
    p.ult_timer = 0.5
    p.ult_data = {"phase": "aim"}
    arena.ability_popup = {"name": "Nova - Core Burst", "life": 1.5, "color": (255, 0, 60)}


def _nova_tick(p, arena, dt):
    if p.ult_data["phase"] == "aim":
        # Show target preview while aiming (follows mouse)
        target_x = p.x + math.cos(p.angle) * 350
        target_y = p.y + math.sin(p.angle) * 350
        target_x = max(50, min(SCREEN_W - 50, target_x))
        target_y = max(50, min(SCREEN_H - 50, target_y))
        arena.vfx.append({
            "type": "target_reticle",
            "x": target_x, "y": target_y,
            "life": 0.12, "max_life": 0.12,
            "color": (255, 0, 60),
        })
        p.ult_timer -= dt
        if p.ult_timer <= 0:
            _nova_fire_bomb(p, arena)
            p.ult_data["phase"] = "flying"
    elif p.ult_data["phase"] == "flying":
        bomb = p.ult_data.get("bomb")
        if bomb:
            bomb["life"] -= dt
            # Move bomb
            progress = 1 - (bomb["life"] / bomb["max_life"])
            bomb["x"] = bomb["x1"] + (bomb["x2"] - bomb["x1"]) * progress
            bomb["y"] = bomb["y1"] + (bomb["y2"] - bomb["y1"]) * progress
            # Arc visual offset (parabola)
            bomb["arc_y"] = math.sin(progress * math.pi) * 80
            # Trail particles
            if random.random() < 0.5:
                arena.particles.append({
                    "x": bomb["x"], "y": bomb["y"] - bomb["arc_y"],
                    "vx": random.uniform(-20, 20),
                    "vy": random.uniform(10, 40),
                    "life": random.uniform(0.2, 0.4),
                    "max_life": 0.4,
                    "color": (255, 100, 50),
                    "size": random.randint(2, 4),
                })
            if bomb["life"] <= 0:
                _nova_explode(p, arena, bomb["x"], bomb["y"])
                p.ult_data["phase"] = "done"
                p.ult_timer = 0.1
        else:
            p.ult_data["phase"] = "done"
    elif p.ult_data["phase"] == "done":
        p.ult_timer -= dt
        if p.ult_timer <= 0:
            p.ult_active = False
            p.charge = 0.0
            p.ult_data = {}


def _nova_fire_bomb(p, arena):
    target_x = p.x + math.cos(p.angle) * 350
    target_y = p.y + math.sin(p.angle) * 350
    # Clamp to screen
    target_x = max(50, min(SCREEN_W - 50, target_x))
    target_y = max(50, min(SCREEN_H - 50, target_y))

    bomb = {
        "owner": p.pid,
        "x1": p.x, "y1": p.y,
        "x2": target_x, "y2": target_y,
        "x": p.x, "y": p.y,
        "arc_y": 0,
        "life": 0.6, "max_life": 0.6,
    }
    p.ult_data["bomb"] = bomb
    arena.bombs.append(bomb)


def _nova_explode(p, arena, x, y):
    from core.sounds import play_truth_nuke
    play_truth_nuke()
    arena.bombs = [bomb for bomb in arena.bombs if bomb.get("owner") != p.pid]

    # Full-screen image flash + fade to black for all players except Nova
    arena.vfx.append({
        "type": "truth_nuke_flash",
        "owner": p.pid,
        "life": 1.2, "max_life": 1.2,
    })

    radius = 150
    damage = 60
    # Damage and knockback
    for target in arena.players.values():
        if target.pid == p.pid or not target.alive:
            continue
        dist = math.hypot(target.x - x, target.y - y)
        if dist <= radius:
            target.hp -= damage
            # Heavy knockback
            if dist > 0:
                target.kb_x = ((target.x - x) / dist) * 400
                target.kb_y = ((target.y - y) / dist) * 400
            arena.hits.append({"v": target.pid, "d": damage, "x": target.x, "y": target.y})
            if target.hp <= 0:
                target.alive = False
                killer = arena.players.get(p.pid)
                arena.mode.on_kill(killer, target, arena)
                if arena.mode.on_death(target, arena):
                    target.respawn_timer = RESPAWN_TIME
                else:
                    target.respawn_timer = 999999

    # Screen shake
    arena.shake = {"intensity": 15, "decay": 25, "life": 0.5}
    # Explosion VFX (brief fireball, drawn over players)
    arena.vfx.append({
        "type": "explosion",
        "x": x, "y": y,
        "radius": radius * 0.6,
        "life": 0.25, "max_life": 0.25,
        "color": (255, 80, 30),
    })
    # Built-in flash is now part of truth_nuke_flash drawing
    # Explosion particles
    for _ in range(40):
        angle = random.random() * math.pi * 2
        speed = random.uniform(100, 400)
        arena.particles.append({
            "x": x, "y": y,
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.uniform(0.3, 0.8),
            "max_life": 0.8,
            "color": random.choice([(255, 100, 30), (255, 200, 50), (255, 80, 20)]),
            "size": random.randint(3, 7),
        })
    # Ground scorch (small, dark, under players)
    arena.ground_decals.append({
        "x": x, "y": y,
        "radius": radius * 0.35,
        "color": (30, 15, 6),
        "life": 2.0, "max_life": 2.0,
    })


# ---------------------------------------------------------------------------
# Cipher - Data Lance (giant reel sliding across map)
# ---------------------------------------------------------------------------

_DOOMSCROLL_INDEX = 0


def _next_doomscroll_index():
    global _DOOMSCROLL_INDEX
    idx = _DOOMSCROLL_INDEX
    _DOOMSCROLL_INDEX = (_DOOMSCROLL_INDEX + 1) % 5
    return idx

def _cipher_activate(p, arena):
    p.ult_active = True
    p.ult_timer = 1.5
    p.ult_data = {"phase": "aim", "aim_angle": p.angle}
    arena.ability_popup = {"name": "Cipher - Data Lance", "life": 1.5, "color": (255, 80, 80)}


def _cipher_tick(p, arena, dt):
    if p.ult_data["phase"] == "aim":
        p.ult_data["aim_angle"] = p.angle
        # Preview line
        if random.random() < 0.1:
            arena.vfx.append({
                "type": "aim_line",
                "x": p.x, "y": p.y,
                "angle": p.angle,
                "life": 0.1, "max_life": 0.1,
                "color": (255, 80, 80),
            })
        p.ult_timer -= dt
        if p.ult_timer <= 0:
            _cipher_fire_reel(p, arena)
            p.ult_data["phase"] = "scrolling"
            p.ult_timer = 2.2
    elif p.ult_data["phase"] == "scrolling":
        p.ult_timer -= dt
        reel = None
        for r in arena.reels:
            if r.get("owner") == p.pid and not r.get("finished", False):
                reel = r
                break
        if reel:
            reel["progress"] += reel["speed"] * dt
            _cipher_check_reel(p, arena, reel)
            # Motion blur particles
            if random.random() < 0.4:
                arena.particles.append({
                    "x": reel["cx"] + random.uniform(-40, 40),
                    "y": reel["cy"] + random.uniform(-200, 200),
                    "vx": -math.cos(reel["angle"]) * random.uniform(50, 150),
                    "vy": -math.sin(reel["angle"]) * random.uniform(50, 150),
                    "life": random.uniform(0.1, 0.3),
                    "max_life": 0.3,
                    "color": (255, 120, 120),
                    "size": random.randint(2, 5),
                })
            if reel["progress"] >= 1.2 or p.ult_timer <= 0:
                reel["finished"] = True  # Mark for cleanup
                p.ult_active = False
                p.charge = 0.0
                p.ult_data = {}
        else:
            p.ult_active = False
            p.charge = 0.0
            p.ult_data = {}


def _cipher_fire_reel(p, arena):
    from core.sounds import play_ability
    angle = p.ult_data["aim_angle"]
    reel_idx = _next_doomscroll_index()
    reel = {
        "owner": p.pid,
        "angle": angle,
        "progress": 0.0,
        "speed": 0.5,
        "width": 120,
        "ox": p.x, "oy": p.y,  # Origin (where it was fired from)
        "cx": p.x, "cy": p.y,
        "finished": False,
        "hit_pids": [],
        "reel_idx": reel_idx,
    }
    play_ability("doomscroll", reel_idx)
    arena.reels.append(reel)
    arena.vfx.append({
        "type": "burst",
        "x": p.x, "y": p.y,
        "color": (255, 80, 80),
        "life": 0.4, "max_life": 0.4,
        "radius": 70,
    })


def _cipher_check_reel(p, arena, reel):
    max_dist = max(SCREEN_W, SCREEN_H) * 1.5
    center_dist = reel["progress"] * max_dist
    previous_dist = reel.get("distance", 0.0)
    # Use ORIGIN position, not player's current position
    reel["cx"] = reel["ox"] + math.cos(reel["angle"]) * center_dist
    reel["cy"] = reel["oy"] + math.sin(reel["angle"]) * center_dist

    perp = reel["angle"] + math.pi / 2
    half_w = reel["width"] / 2
    for target in arena.players.values():
        if target.pid == p.pid or not target.alive:
            continue
        if target.pid in reel.get("hit_pids", []):
            continue
        dx = target.x - reel["cx"]
        dy = target.y - reel["cy"]
        dot = dx * math.cos(perp) + dy * math.sin(perp)
        origin_dx = target.x - reel["ox"]
        origin_dy = target.y - reel["oy"]
        forward = origin_dx * math.cos(reel["angle"]) + origin_dy * math.sin(reel["angle"])
        half_player = PLAYER_SIZE / 2
        crossed_this_tick = previous_dist - half_player <= forward <= center_dist + half_player
        if crossed_this_tick and abs(dot) < half_w + half_player:
            damage = 60
            target.hp -= damage
            reel["hit_pids"].append(target.pid)
            # Knockback away from the reel center line
            kb_dir = 1 if dot >= 0 else -1
            target.kb_x = math.cos(perp) * kb_dir * 280
            target.kb_y = math.sin(perp) * kb_dir * 280
            arena.hits.append({"v": target.pid, "d": damage, "x": target.x, "y": target.y})
            if target.hp <= 0:
                target.alive = False
                killer = arena.players.get(p.pid)
                arena.mode.on_kill(killer, target, arena)
                if arena.mode.on_death(target, arena):
                    target.respawn_timer = RESPAWN_TIME
                else:
                    target.respawn_timer = 999999
            # Hit effect
            for _ in range(10):
                arena.particles.append({
                    "x": target.x, "y": target.y,
                    "vx": random.uniform(-100, 100),
                    "vy": random.uniform(-100, 100),
                    "life": random.uniform(0.3, 0.6),
                    "max_life": 0.6,
                    "color": (255, 80, 80),
                    "size": random.randint(3, 6),
                })
    reel["distance"] = center_dist


def cleanup_reels(arena):
    arena.reels = [r for r in arena.reels if not r.get("finished", False) and r.get("progress", 0) < 1.2]


def cancel_ability(player, arena):
    """Remove global ability effects when an owner dies or disconnects."""
    if player.ability_id == "directors_cut":
        effect = arena.screen_effect
        if effect and effect.get("owner") == player.pid:
            arena.screen_effect = None
    if player.ability_id == "doomscroll":
        arena.reels = [reel for reel in arena.reels if reel.get("owner") != player.pid]
    if player.ability_id == "truth_nuke":
        arena.bombs = [bomb for bomb in arena.bombs if bomb.get("owner") != player.pid]
    player.ult_active = False
    player.ult_timer = 0.0
    player.ult_data = {}
    player.ult_sprite = False


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

ABILITIES: Dict[str, Ability] = {
    "reverse_shell": Ability("Packet Scramble", on_activate=_vector_activate),
    "directors_cut": Ability("Phase Barrage", on_activate=_spectre_activate, on_tick=_spectre_tick, on_end=_spectre_end),
    "open_bar": Ability("Overdrive", on_activate=_warden_activate, on_tick=_warden_tick),
    "chi_blast": Ability("Rail Pulse", on_activate=_sentinel_activate, on_tick=_sentinel_tick),
    "truth_nuke": Ability("Core Burst", on_activate=_nova_activate, on_tick=_nova_tick),
    "doomscroll": Ability("Data Lance", on_activate=_cipher_activate, on_tick=_cipher_tick),
}
