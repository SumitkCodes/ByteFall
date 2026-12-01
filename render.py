"""Renderer: state dict goes in, pixels come out.

Completely decoupled from game logic. Adding new visual features only
requires touching this file.
"""
import pygame
import math
import os
import random
from config import SCREEN_W, SCREEN_H, PLAYER_SIZE, PLAYER_COLORS, BG, WALL_COLOR, GRID_COLOR
from core.assets import asset_path
from core.characters import get_character

_font_large = None
_font_medium = None
_font_small = None

# Cached sprite surfaces
_glock_orig = None
_glock_cache = {}
_head_cache = {}  # (char_id, size) -> surface
_ult_head_cache = {}  # (char_id, size) -> surface for ult sprites
_popcorn_orig = None
_popcorn_cache = {}  # size -> surface
_boat_orig = None
_boat_cache = {}  # angle_deg -> surface
_truth_nuke_img = None
_arena_bg_cache = {}


def _load_glock():
    global _glock_orig
    if _glock_orig is None:
        gun = pygame.Surface((44, 25), pygame.SRCALPHA)
        pygame.draw.rect(gun, (5, 9, 16), (2, 5, 40, 12), border_radius=3)
        pygame.draw.rect(gun, (89, 107, 123), (4, 6, 33, 8), border_radius=2)
        pygame.draw.line(gun, (185, 212, 226), (7, 8), (34, 8), 2)
        pygame.draw.rect(gun, (21, 30, 39), (32, 8, 10, 5))
        pygame.draw.polygon(gun, (27, 37, 48), [(13, 14), (22, 14), (19, 24), (11, 24)])
        pygame.draw.line(gun, (107, 129, 143), (13, 17), (19, 17), 2)
        _glock_orig = gun
    return _glock_orig


def _get_rotated_glock(angle_degrees: float):
    orig = _load_glock()
    if orig is None:
        return None
    key = round(angle_degrees)
    if key in _glock_cache:
        return _glock_cache[key]
    rotated = pygame.transform.rotate(orig, angle_degrees)
    _glock_cache[key] = rotated
    return rotated


def _operator_sprite(char_id: str, size: int, skin: int = 0):
    """Draw a readable top-down operator badge at game and menu sizes."""
    char = get_character(char_id)
    skin = max(0, min(2, int(skin)))
    shell = ((31, 43, 60), (76, 89, 108), (190, 205, 217))[skin]
    accent = char.color
    sprite = pygame.Surface((size, size), pygame.SRCALPHA)
    scale = size / 64
    def point(x, y):
        return (round(x * scale), round(y * scale))
    def radius(value):
        return max(1, round(value * scale))
    pygame.draw.circle(sprite, (6, 11, 21), point(32, 32), radius(31))
    pygame.draw.circle(sprite, accent, point(32, 32), radius(30), radius(3))
    pygame.draw.circle(sprite, shell, point(32, 32), radius(25))
    pygame.draw.circle(sprite, (14, 22, 34), point(32, 32), radius(21), radius(2))
    # Two shoulder panels and a glass visor make the facing direction clear.
    pygame.draw.polygon(sprite, accent, [point(8, 32), point(16, 21), point(23, 25), point(20, 43)])
    pygame.draw.polygon(sprite, accent, [point(56, 32), point(48, 21), point(41, 25), point(44, 43)])
    visor = pygame.Rect(*point(21, 16), radius(22), radius(15))
    pygame.draw.rect(sprite, (8, 20, 31), visor, border_radius=radius(5))
    pygame.draw.rect(sprite, (205, 243, 255), visor.inflate(-radius(5), -radius(5)), border_radius=radius(3))
    pygame.draw.line(sprite, accent, point(24, 44), point(40, 44), radius(3))
    marks = {"vector": "V", "nova": "N", "spectre": "S", "sentinel": "T", "cipher": "C", "warden": "W"}
    font = pygame.font.Font(None, max(12, round(size * 0.32)))
    mark = font.render(marks.get(char_id, "B"), True, (240, 248, 255))
    sprite.blit(mark, mark.get_rect(center=point(32, 39)))
    return sprite


def _get_head(char_id: str, size: int = 32, skin: int = 0):
    """Load and cache a character head image, or return None for fallback."""
    key = (char_id, size, skin)
    if key in _head_cache:
        return _head_cache[key]

    char = get_character(char_id)
    path = asset_path(char.sprite_file)
    if os.path.exists(path):
        img = pygame.image.load(path).convert_alpha()
        # Crop to square from center
        w, h = img.get_size()
        sq = min(w, h)
        cx, cy = w // 2, h // 2
        crop = img.subsurface((cx - sq // 2, cy - sq // 2, sq, sq)).copy()
        scaled = pygame.transform.scale(crop, (size, size))
        # Make circular mask
        circle_surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.ellipse(circle_surf, (255, 255, 255), (0, 0, size, size))
        scaled.blit(circle_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _head_cache[key] = scaled
        return scaled
    else:
        _head_cache[key] = _operator_sprite(char_id, size, skin)
        return _head_cache[key]


def _get_ult_head(char_id: str, size: int = 32, skin: int = 0):
    """Load ult sprite (e.g. Sentinel meditation photo). Falls back to normal head."""
    key = (char_id + "_ult", size, skin)
    if key in _ult_head_cache:
        return _ult_head_cache[key]

    # Try ult-specific file first
    ult_path = asset_path(f"heads/{char_id}_ult.png")
    if os.path.exists(ult_path):
        img = pygame.image.load(ult_path).convert_alpha()
        w, h = img.get_size()
        sq = min(w, h)
        cx, cy = w // 2, h // 2
        crop = img.subsurface((cx - sq // 2, cy - sq // 2, sq, sq)).copy()
        scaled = pygame.transform.scale(crop, (size, size))
        circle_surf = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.ellipse(circle_surf, (255, 255, 255), (0, 0, size, size))
        scaled.blit(circle_surf, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        _ult_head_cache[key] = scaled
        return scaled
    else:
        # Fallback to normal head
        _ult_head_cache[key] = _get_head(char_id, size, skin)
        return _ult_head_cache[key]


def _load_boat():
    global _boat_orig
    if _boat_orig is None:
        path = asset_path("boat.png")
        if os.path.exists(path):
            _boat_orig = pygame.image.load(path).convert_alpha()
        else:
            _boat_orig = None
    return _boat_orig


def _get_rotated_boat(angle_degrees: float, target_width: int):
    orig = _load_boat()
    if orig is None:
        return None
    key = (round(angle_degrees), target_width)
    if key in _boat_cache:
        return _boat_cache[key]
    # Scale to target width while keeping aspect ratio
    ratio = target_width / orig.get_width()
    target_h = int(orig.get_height() * ratio)
    scaled = pygame.transform.scale(orig, (target_width, target_h))
    rotated = pygame.transform.rotate(scaled, angle_degrees)
    _boat_cache[key] = rotated
    return rotated


def _load_truth_nuke_img():
    global _truth_nuke_img
    if _truth_nuke_img is None:
        path = asset_path("truth_nuke.png")
        if os.path.exists(path):
            _truth_nuke_img = pygame.image.load(path).convert_alpha()
        else:
            _truth_nuke_img = None
    return _truth_nuke_img


def _load_popcorn(size: int = 24):
    global _popcorn_orig
    if _popcorn_orig is None:
        path = asset_path("popcorn.png")
        if os.path.exists(path):
            _popcorn_orig = pygame.image.load(path).convert_alpha()
        else:
            _popcorn_orig = None
    if _popcorn_orig is None:
        return None
    key = size
    if key in _popcorn_cache:
        return _popcorn_cache[key]
    scaled = pygame.transform.scale(_popcorn_orig, (size, size))
    _popcorn_cache[key] = scaled
    return scaled


def _fonts():
    global _font_large, _font_medium, _font_small
    if _font_large is None:
        _font_large = pygame.font.Font(None, 44)
        _font_medium = pygame.font.Font(None, 32)
        _font_small = pygame.font.Font(None, 26)
    return _font_large, _font_medium, _font_small


def walls_from_rects(wall_rects: list) -> list:
    return [pygame.Rect(*r) for r in wall_rects]


def draw_bg(screen, wall_rects: list):
    key = tuple(tuple(r) for r in wall_rects)
    background = _arena_bg_cache.get(key)
    if background is None:
        background = pygame.Surface((SCREEN_W, SCREEN_H))
        background.fill((17, 23, 34))
        for y in range(0, SCREEN_H, 40):
            for x in range(0, SCREEN_W, 40):
                tile = pygame.Rect(x + 1, y + 1, 38, 38)
                tint = 27 + ((x // 40 * 7 + y // 40 * 11) % 4)
                pygame.draw.rect(background, (tint - 6, tint - 3, tint + 5), tile)
                if (x // 40 + y // 40 * 3) % 7 == 0:
                    pygame.draw.line(background, (43, 54, 68), (x + 7, y + 31), (x + 16, y + 31), 2)
        for raw in wall_rects:
            wall = pygame.Rect(*raw)
            pygame.draw.rect(background, (5, 9, 17), wall.move(5, 6))
            pygame.draw.rect(background, (55, 68, 82), wall)
            inner = wall.inflate(-8, -8)
            if inner.width > 4 and inner.height > 4:
                pygame.draw.rect(background, (43, 55, 69), inner)
                pygame.draw.line(background, (94, 109, 121), inner.topleft, (inner.right, inner.top), 2)
                for px in range(inner.left + 12, inner.right - 6, 40):
                    for py in range(inner.top + 12, inner.bottom - 6, 40):
                        pygame.draw.circle(background, (110, 126, 137), (px, py), 2)
            pygame.draw.line(background, (109, 126, 141), wall.topleft, (wall.right, wall.top), 3)
            pygame.draw.line(background, (18, 26, 38), (wall.left, wall.bottom - 2), (wall.right, wall.bottom - 2), 3)
        _arena_bg_cache.clear()
        _arena_bg_cache[key] = background
    screen.blit(background, (0, 0))


def draw_ground_decals(screen, decals: list):
    for d in decals:
        life_ratio = max(0, d["life"] / d["max_life"]) if d.get("max_life") else 0
        alpha = int(90 * life_ratio)
        color = d.get("color", (100, 100, 100))
        r = d.get("radius", 20)
        x, y = d["x"], d["y"]
        surf = pygame.Surface((int(r * 2), int(r * 2)), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (*color[:3], alpha), (0, 0, int(r * 2), int(r * 2)))
        screen.blit(surf, (x - r, y - r))


def draw_buffs(screen, buffs: list):
    colors = {"health": (92, 232, 144), "ammo": (255, 210, 95), "speed": (95, 203, 255)}
    labels = {"health": "HP", "ammo": "AMMO", "speed": "FAST"}
    font = pygame.font.Font(None, 17)
    for buff in buffs:
        kind = buff.get("kind")
        if kind not in colors:
            continue
        x, y = int(buff["x"]), int(buff["y"])
        color = colors[kind]
        pygame.draw.circle(screen, (7, 14, 24), (x, y), 24)
        pygame.draw.circle(screen, color, (x, y), 21, 3)
        pygame.draw.circle(screen, (25, 39, 53), (x, y), 17)
        label = font.render(labels[kind], True, color)
        screen.blit(label, label.get_rect(center=(x, y)))


def draw_particles(screen, particles: list):
    for p in particles:
        life_ratio = max(0, p["life"] / p["max_life"]) if p.get("max_life") else 0
        alpha = int(255 * life_ratio)
        color = p.get("color", (255, 255, 255))
        size = p.get("size", 3)
        x, y = p["x"], p["y"]
        surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (*color[:3], alpha), (size, size), size)
        screen.blit(surf, (x - size, y - size))


def _predict_trajectory(px: float, py: float, angle: float, wall_rects: list, max_bounces: int = 12):
    """Simulate bullet path with chaotic bounces for Spectre's aim guide."""
    speed = 540  # matches 75% of 720
    # Apply same initial scatter as host
    angle = angle + math.radians(random.uniform(-20, 20))
    vx = math.cos(angle) * speed
    vy = math.sin(angle) * speed
    cx = px + math.cos(angle) * 22
    cy = py + math.sin(angle) * 22

    segments = []
    bounces = 0
    step = 5.0
    max_dist = 2000
    dist = 0
    prev_x, prev_y = cx, cy

    walls = [pygame.Rect(*r) for r in wall_rects]

    while dist < max_dist and bounces <= max_bounces:
        cx += (vx / speed) * step
        cy += (vy / speed) * step
        dist += step

        br = pygame.Rect(cx - 3, cy - 3, 6, 6)
        hit = None
        for w in walls:
            if br.colliderect(w):
                hit = w
                break

        if hit and bounces < max_bounces:
            ol = br.right - hit.left
            or_ = hit.right - br.left
            ot = br.bottom - hit.top
            ob = hit.bottom - br.top
            ox = min(ol, or_)
            oy = min(ot, ob)

            # Chaotic popcorn bounce
            if ox <= oy:
                base_angle = math.atan2(vy, -vx)
                if br.centerx < hit.centerx:
                    cx -= ol
                else:
                    cx += or_
            else:
                base_angle = math.atan2(-vy, vx)
                if br.centery < hit.centery:
                    cy -= ot
                else:
                    cy += ob

            scatter = math.radians(random.uniform(-50, 50))
            new_angle = base_angle + scatter
            vx = math.cos(new_angle) * speed
            vy = math.sin(new_angle) * speed

            segments.append((prev_x, prev_y, cx, cy))
            prev_x, prev_y = cx, cy
            bounces += 1
        elif hit:
            segments.append((prev_x, prev_y, cx, cy))
            break

    if not segments or math.hypot(cx - prev_x, cy - prev_y) > 5:
        segments.append((prev_x, prev_y, cx, cy))

    return segments


def _draw_trajectory(screen, px: float, py: float, angle: float, wall_rects: list):
    # Spray-and-pray: draw multiple chaotic possible paths
    surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    for _ in range(5):
        segments = _predict_trajectory(px, py, angle, wall_rects)
        for i, (x1, y1, x2, y2) in enumerate(segments):
            alpha = int(100 - i * 12)
            pygame.draw.line(surf, (255, 215, 0, max(10, alpha)), (x1, y1), (x2, y2), 1)
            if i < len(segments) - 1:
                pygame.draw.circle(surf, (255, 255, 255, max(15, alpha + 30)), (int(x2), int(y2)), 3)
    screen.blit(surf, (0, 0))


def draw_bombs(screen, bombs: list):
    for b in bombs:
        x, y = b["x"], b["y"]
        arc_y = b.get("arc_y", 0)
        draw_y = y - arc_y
        # Bomb body
        pygame.draw.circle(screen, (60, 60, 60), (int(x), int(draw_y)), 8)
        pygame.draw.circle(screen, (255, 100, 30), (int(x), int(draw_y)), 6)
        # Fuse spark
        pygame.draw.circle(screen, (255, 200, 50), (int(x + 5), int(draw_y - 5)), 3)
        # Shadow on ground
        shadow_alpha = int(100 * (1 - arc_y / 100)) if arc_y > 0 else 100
        surf = pygame.Surface((20, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, (0, 0, 0, shadow_alpha), (0, 0, 20, 10))
        screen.blit(surf, (x - 10, y - 5))


def draw_players(screen, players_state: dict, local_pid=None):
    _, _, small_font = _fonts()
    for pid_str, p in players_state.items():
        if not p.get("al", True):
            continue
        x, y, angle = p["x"], p["y"], p["a"]
        color = tuple(p["c"])
        char_id = p.get("ch", "mate1")
        r = PLAYER_SIZE // 2

        # Levitation bob for Sentinel windup
        bob_y = 0
        if p.get("ua", False) and p.get("ab") == "chi_blast" and p.get("ud", {}).get("phase") == "windup":
            bob_y = math.sin(p.get("ud", {}).get("bob", 0)) * 6

        draw_y = y + bob_y

        is_ult = p.get("us", False)
        is_boating = p.get("ua", False) and p.get("ab") == "open_bar" and p.get("ud", {}).get("phase") == "boating"

        # Draw boat sprite (behind head)
        if is_boating:
            boat_w = int(PLAYER_SIZE * 2.8)
            boat = _get_rotated_boat(-math.degrees(angle), boat_w)
            if boat:
                # Offset Warden slightly toward the back so he looks like he's riding it
                offset_dist = PLAYER_SIZE * 0.15
                bx = x - math.cos(angle) * offset_dist
                by = draw_y - math.sin(angle) * offset_dist
                boat_rect = boat.get_rect(center=(bx, by))
                screen.blit(boat, boat_rect)
            else:
                # Fallback: drawn dinghy
                bw = PLAYER_SIZE * 2.2
                bh = PLAYER_SIZE * 1.6
                dx = int(x - bw // 2)
                dy_ = int(draw_y - bh // 2)
                pygame.draw.ellipse(screen, (0, 160, 220), (dx, dy_, int(bw), int(bh)))
                pygame.draw.ellipse(screen, (0, 120, 180), (dx, dy_, int(bw), int(bh)), 3)

        # Base head sprite drawn under the HUD.
        if not is_ult:
            head = _get_head(char_id, PLAYER_SIZE, p.get("sk", 0))
            if head:
                head_rect = head.get_rect(center=(x, draw_y))
                # Glitch effect for hacked players
                if p.get("inv", False):
                    r_surf = head.copy()
                    r_surf.fill((255, 0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    b_surf = head.copy()
                    b_surf.fill((0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
                    screen.blit(r_surf, head_rect.move(-3, 0))
                    screen.blit(b_surf, head_rect.move(3, 0))
                    screen.blit(head, head_rect)
                else:
                    screen.blit(head, head_rect)
            elif not is_boating:
                pygame.draw.ellipse(screen, color, (x - r, draw_y - r, PLAYER_SIZE, PLAYER_SIZE))
                char = get_character(char_id)
                ini = small_font.render(char.initials, True, (255, 255, 255))
                screen.blit(ini, (x - ini.get_width() // 2, draw_y - ini.get_height() // 2))

        # Charge ring (drawn BEFORE glock so glock appears on top)
        charge = p.get("chrg", 0)
        if charge > 0:
            ring_r = r + 6
            rect = pygame.Rect(x - ring_r, draw_y - ring_r, ring_r * 2, ring_r * 2)
            start_angle = -math.pi / 2
            end_angle = start_angle + (charge / 100.0) * math.pi * 2
            col = tuple(color) if charge < 100 else (255, 215, 0)
            pygame.draw.arc(screen, col, rect, start_angle, end_angle, 3)
            if charge >= 100:
                glow = pygame.Surface((ring_r * 2 + 8, ring_r * 2 + 8), pygame.SRCALPHA)
                pygame.draw.ellipse(glow, (*col[:3], 30), (0, 0, ring_r * 2 + 8, ring_r * 2 + 8), 2)
                screen.blit(glow, (x - ring_r - 4, draw_y - ring_r - 4))

        # Draw Glock sprite orbiting the player at arm's length
        angle_deg = -math.degrees(angle)
        gun = _get_rotated_glock(angle_deg)
        if gun:
            orbit_r = PLAYER_SIZE // 2 + 8
            gun_x = x + math.cos(angle) * orbit_r
            gun_y = draw_y + math.sin(angle) * orbit_r
            gun_rect = gun.get_rect(center=(gun_x, gun_y))
            screen.blit(gun, gun_rect)
        else:
            ex = x + math.cos(angle) * 22
            ey = draw_y + math.sin(angle) * 22
            pygame.draw.line(screen, (255, 255, 255), (x, draw_y), (ex, ey), 3)

        # Self-highlight ring
        if pid_str == str(local_pid):
            glow_r = r + 8
            pulse = 0.7 + 0.3 * abs(math.sin(pygame.time.get_ticks() / 300))
            alpha = int(40 * pulse)
            surf = pygame.Surface((glow_r * 2 + 4, glow_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (*color[:3], alpha), (0, 0, glow_r * 2 + 4, glow_r * 2 + 4), 3)
            screen.blit(surf, (x - glow_r - 2, draw_y - glow_r - 2))

        # Spawn protection shimmer
        spawn_t = p.get("sp", 0)
        if spawn_t > 0:
            pulse = abs(math.sin(pygame.time.get_ticks() / 150))
            alpha = int(80 + pulse * 80)
            prot_surf = pygame.Surface((PLAYER_SIZE + 16, PLAYER_SIZE + 16), pygame.SRCALPHA)
            pygame.draw.ellipse(prot_surf, (100, 200, 255, alpha),
                                (0, 0, PLAYER_SIZE + 16, PLAYER_SIZE + 16), 3)
            screen.blit(prot_surf, (x - r - 8, draw_y - r - 8))

        # Marked spotlight (Spectre)
        if p.get("mk", False):
            spot_r = r + 10
            pygame.draw.ellipse(screen, (255, 215, 0), (x - spot_r, draw_y - spot_r, spot_r * 2, spot_r * 2), 2)

        # Inverted indicator (Vector hack)
        if p.get("inv", False):
            inv_txt = small_font.render("HACKED", True, (0, 255, 100))
            screen.blit(inv_txt, (x - inv_txt.get_width() // 2, draw_y - r - 42))

        # Health bar
        hp = p.get("hp", 100)
        hp_ratio = max(0, hp) / 100
        pygame.draw.rect(screen, (200, 0, 0), (x - r, draw_y - r - 10, PLAYER_SIZE, 5))
        pygame.draw.rect(screen, (0, 220, 0), (x - r, draw_y - r - 10, int(PLAYER_SIZE * hp_ratio), 5))

        # Reload bar
        if p.get("rl", False):
            draw_reload_bar(screen, x, draw_y, p.get("rprog", 0.0), width=PLAYER_SIZE)

        # Label (username)
        uname = p.get("n", f"P{pid_str}")
        label = small_font.render(uname, True, (255, 255, 255))
        screen.blit(label, (x - label.get_width() // 2, draw_y - r - 28))

        # Sentinel ability sprite drawn above the player.
        if is_ult:
            ult_head = _get_ult_head(char_id, 96, p.get("sk", 0))
            if ult_head:
                ult_rect = ult_head.get_rect(center=(x, draw_y))
                screen.blit(ult_head, ult_rect)
            else:
                # Fallback: big gold circle
                pygame.draw.ellipse(screen, (255, 215, 0), (x - 48, draw_y - 48, 96, 96), 4)


def draw_bullets(screen, bullets_state: list):
    for b in bullets_state:
        bx, by = b["x"], b["y"]
        radius = b.get("r", 4)
        color = tuple(b.get("c", (255, 255, 50)))

        # Popcorn kernel visual for Spectre's bouncing bullets
        if b.get("max_bounces", 0) > 0:
            size = max(radius * 3, 16)
            popcorn = _load_popcorn(size)
            if popcorn:
                angle = math.degrees(math.atan2(b.get("vy", 0), b.get("vx", 0)))
                rotated = pygame.transform.rotate(popcorn, -angle)
                rect = rotated.get_rect(center=(int(bx), int(by)))
                screen.blit(rotated, rect)
            else:
                pygame.draw.circle(screen, color, (int(bx), int(by)), radius)
        else:
            pygame.draw.circle(screen, tuple(max(0, c // 3) for c in color), (int(bx), int(by)), radius + 3)
            pygame.draw.circle(screen, color, (int(bx), int(by)), radius + 1)
            pygame.draw.circle(screen, (245, 250, 255), (int(bx), int(by)), max(2, radius - 1))

        # Bullet tracer (short line behind bullet)
        speed = math.hypot(b.get("vx", 0), b.get("vy", 0))
        if speed > 0:
            trail_len = min(radius * 4, 18)
            tx = bx - (b.get("vx", 0) / speed) * trail_len
            ty = by - (b.get("vy", 0) / speed) * trail_len
            pygame.draw.line(screen, color, (bx, by), (tx, ty), max(1, radius - 1))

        # Light trail for Spectre's Phase Barrage
        if b.get("trail", False):
            for i in range(1, 4):
                alpha = int(100 / i)
                t_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(t_surf, (*color[:3], alpha), (radius, radius), radius)
                screen.blit(t_surf, (int(bx - radius - b.get("vx", 0) * i * 0.01),
                                      int(by - radius - b.get("vy", 0) * i * 0.01)))


def draw_hack_packets(screen, packets: list):
    for hp in packets:
        x, y = hp["x"], hp["y"]
        color = tuple(hp.get("c", (0, 255, 100)))
        r = hp.get("r", 3)
        pygame.draw.circle(screen, color, (int(x), int(y)), r)
        # Trail
        pygame.draw.circle(screen, (*color[:3], 100), (int(x - 4), int(y)), r - 1)


def draw_beams(screen, beams: list):
    for beam in beams:
        x1, y1 = beam["x1"], beam["y1"]
        x2, y2 = beam["x2"], beam["y2"]
        life = beam.get("life", 0.25)
        alpha = int(255 * (life / 0.25))
        color = (255, 215, 0)
        # Core
        pygame.draw.line(screen, color, (x1, y1), (x2, y2), 4)
        # Glow
        glow_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        pygame.draw.line(glow_surf, (*color[:3], alpha // 3), (x1, y1), (x2, y2), 12)
        screen.blit(glow_surf, (0, 0))


# Cached reel covers (5 reels that cycle)
_REEL_COUNT = 5
_reel_covers = [None] * _REEL_COUNT

def _load_reel_cover(idx: int = 0):
    if idx < 0 or idx >= _REEL_COUNT:
        idx = 0
    if _reel_covers[idx] is None:
        path = asset_path(f"reels/doomscroll_{idx}.png")
        if os.path.exists(path):
            img = pygame.image.load(path).convert_alpha()
            # Scale to reel strip width
            target_w = 120
            ratio = target_w / img.get_width()
            target_h = int(img.get_height() * ratio)
            _reel_covers[idx] = pygame.transform.scale(img, (target_w, target_h))
        else:
            _reel_covers[idx] = False
    return _reel_covers[idx]


def draw_reels(screen, reels: list):
    for reel in reels:
        angle = reel["angle"]
        cx = reel.get("cx", SCREEN_W / 2)
        cy = reel.get("cy", SCREEN_H / 2)
        idx = reel.get("reel_idx", 0)
        cover = _load_reel_cover(idx)

        if cover and cover is not False:
            rot_angle = -math.degrees(angle) - 90
            rotated = pygame.transform.rotate(cover, rot_angle)
            r_rect = rotated.get_rect(center=(cx, cy))
            screen.blit(rotated, r_rect)
        else:
            body = pygame.Surface((120, 34), pygame.SRCALPHA)
            pygame.draw.rect(body, (255, 70, 90, 210), (0, 0, 120, 34), border_radius=8)
            pygame.draw.rect(body, (255, 220, 225, 240), (5, 5, 110, 24), 2, border_radius=6)
            for x in range(16, 108, 22):
                pygame.draw.line(body, (255, 180, 195, 220), (x, 9), (x + 10, 25), 2)
            rotated = pygame.transform.rotate(body, -math.degrees(angle))
            screen.blit(rotated, rotated.get_rect(center=(cx, cy)))


def draw_vfx(screen, vfx_list: list, local_pid=None):
    for v in vfx_list:
        vtype = v.get("type")
        life_ratio = max(0, v["life"] / v["max_life"]) if v.get("max_life") else 0

        if vtype == "burst":
            x, y = v["x"], v["y"]
            color = v.get("color", (255, 255, 255))
            max_r = v.get("radius", 60)
            r = max_r * (1 - life_ratio)
            alpha = int(200 * life_ratio)
            surf = pygame.Surface((max_r * 4, max_r * 4), pygame.SRCALPHA)
            for i in range(3, 0, -1):
                a = int(alpha * (i / 3))
                pygame.draw.ellipse(surf, (*color[:3], a),
                                    (max_r * 2 - r * i, max_r * 2 - r * i, r * 2 * i, r * 2 * i), 3)
            screen.blit(surf, (x - max_r * 2, y - max_r * 2))

        elif vtype == "aura":
            x, y = v["x"], v["y"]
            color = v.get("color", (255, 215, 0))
            max_r = v.get("radius", 80)
            r = max_r * (0.5 + 0.5 * life_ratio)
            alpha = int(100 * life_ratio)
            surf = pygame.Surface((max_r * 4, max_r * 4), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (*color[:3], alpha),
                                (max_r * 2 - r, max_r * 2 - r, r * 2, r * 2), 4)
            inner_r = r * 0.5
            pygame.draw.ellipse(surf, (*color[:3], alpha // 2),
                                (max_r * 2 - inner_r, max_r * 2 - inner_r, inner_r * 2, inner_r * 2))
            screen.blit(surf, (x - max_r * 2, y - max_r * 2))

        elif vtype == "flash":
            color = v.get("color", (255, 255, 255))
            intensity = v.get("intensity", 0.5) * life_ratio
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            alpha = int(180 * intensity)
            overlay.fill((*color[:3], alpha))
            screen.blit(overlay, (0, 0))

        elif vtype == "circuit":
            x1, y1 = v["x1"], v["y1"]
            x2, y2 = v["x2"], v["y2"]
            color = v.get("color", (0, 255, 100))
            alpha = int(255 * life_ratio)
            # Zigzag line
            segments = 8
            points = [(x1, y1)]
            for i in range(1, segments):
                t = i / segments
                px = x1 + (x2 - x1) * t + random.uniform(-15, 15) * (1 - abs(t - 0.5) * 2)
                py = y1 + (y2 - y1) * t + random.uniform(-15, 15) * (1 - abs(t - 0.5) * 2)
                points.append((px, py))
            points.append((x2, y2))
            # Draw glow
            glow_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            for i in range(len(points) - 1):
                pygame.draw.line(glow_surf, (*color[:3], alpha // 2), points[i], points[i + 1], 6)
                pygame.draw.line(glow_surf, (*color[:3], alpha), points[i], points[i + 1], 2)
            screen.blit(glow_surf, (0, 0))
            # Nodes at bends
            for px, py in points[1:-1]:
                pygame.draw.circle(screen, color, (int(px), int(py)), 3)

        elif vtype == "glitch_burst":
            x, y = v["x"], v["y"]
            color = v.get("color", (0, 255, 100))
            alpha = int(80 * life_ratio)
            size = 50
            surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            # Digital noise squares
            for _ in range(8):
                sx = random.randint(0, size * 2 - 10)
                sy = random.randint(0, size * 2 - 10)
                pygame.draw.rect(surf, (*color[:3], alpha), (sx, sy, random.randint(4, 12), random.randint(2, 6)))
            screen.blit(surf, (x - size, y - size))
            # HACKED text
            if life_ratio > 0.5:
                font = pygame.font.Font(None, 22)
                txt = font.render("0xHACKED", True, color)
                txt.set_alpha(int(255 * life_ratio))
                screen.blit(txt, (x - txt.get_width() // 2, y - 50))

        elif vtype == "thick_beam":
            x1, y1 = v["x1"], v["y1"]
            x2, y2 = v["x2"], v["y2"]
            color = v.get("color", (255, 215, 0))
            width = v.get("width", 24)
            life = v.get("life", 0.35)
            max_life = v.get("max_life", 0.35)
            alpha = int(255 * (life / max_life))
            # Glow
            glow = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            pygame.draw.line(glow, (*color[:3], alpha // 2), (x1, y1), (x2, y2), width + 12)
            pygame.draw.line(glow, (*color[:3], alpha), (x1, y1), (x2, y2), width)
            screen.blit(glow, (0, 0))

        elif vtype == "chi_ring":
            x, y = v["x"], v["y"]
            color = v.get("color", (255, 215, 0))
            max_r = v.get("max_radius", 90)
            start_r = v.get("radius", 30)
            r = start_r + (max_r - start_r) * (1 - life_ratio)
            alpha = int(200 * life_ratio)
            surf = pygame.Surface((max_r * 4, max_r * 4), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (*color[:3], alpha), (max_r * 2 - r, max_r * 2 - r, r * 2, r * 2), 4)
            screen.blit(surf, (x - max_r * 2, y - max_r * 2))

        elif vtype == "explosion":
            x, y = v["x"], v["y"]
            color = v.get("color", (255, 80, 30))
            max_r = v.get("radius", 150)
            r = max_r * (1 - life_ratio)
            alpha = int(200 * life_ratio)
            # Outer fireball
            surf = pygame.Surface((max_r * 4, max_r * 4), pygame.SRCALPHA)
            pygame.draw.ellipse(surf, (*color[:3], alpha), (max_r * 2 - r, max_r * 2 - r, r * 2, r * 2))
            # Inner bright core
            core_r = r * 0.5
            pygame.draw.ellipse(surf, (255, 255, 200, alpha), (max_r * 2 - core_r, max_r * 2 - core_r, core_r * 2, core_r * 2))
            screen.blit(surf, (x - max_r * 2, y - max_r * 2))

        elif vtype == "target_reticle":
            x, y = v["x"], v["y"]
            color = v.get("color", (255, 0, 60))
            pulse = abs(math.sin(pygame.time.get_ticks() / 120))
            r = int(18 + pulse * 12)
            alpha = int(140 + pulse * 80)
            size = r + 20
            surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            cx, cy = size, size
            pygame.draw.circle(surf, (*color[:3], alpha), (cx, cy), r, 3)
            pygame.draw.circle(surf, (*color[:3], alpha), (cx, cy), 5)
            pygame.draw.line(surf, (*color[:3], alpha), (cx - r - 8, cy), (cx + r + 8, cy), 2)
            pygame.draw.line(surf, (*color[:3], alpha), (cx, cy - r - 8), (cx, cy + r + 8), 2)
            screen.blit(surf, (x - size, y - size))

        elif vtype == "aim_line":
            x, y = v["x"], v["y"]
            angle = v["angle"]
            color = v.get("color", (255, 80, 80))
            alpha = int(100 * life_ratio)
            end_x = x + math.cos(angle) * 400
            end_y = y + math.sin(angle) * 400
            surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            pygame.draw.line(surf, (*color[:3], alpha), (x, y), (end_x, end_y), 2)
            # Dashed effect
            for i in range(0, 400, 20):
                sx = x + math.cos(angle) * i
                sy = y + math.sin(angle) * i
                pygame.draw.circle(surf, (*color[:3], alpha + 50), (int(sx), int(sy)), 2)
            screen.blit(surf, (0, 0))

        elif vtype == "muzzle_flash":
            x, y = v["x"], v["y"]
            angle = v.get("angle", 0)
            alpha = int(255 * life_ratio)
            # Bright cone
            surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            length = 28
            w = 12
            tip_x = x + math.cos(angle) * length
            tip_y = y + math.sin(angle) * length
            perp = angle + math.pi / 2
            p1 = (x + math.cos(perp) * w * 0.5, y + math.sin(perp) * w * 0.5)
            p2 = (x - math.cos(perp) * w * 0.5, y - math.sin(perp) * w * 0.5)
            pygame.draw.polygon(surf, (255, 255, 200, alpha), [(tip_x, tip_y), p1, p2])
            # Core bright spot
            pygame.draw.circle(surf, (255, 255, 255, alpha), (int(x), int(y)), 5)
            screen.blit(surf, (0, 0))

        elif vtype == "join_popup":
            name = v.get("name", "Player")
            color = v.get("color", (255, 255, 255))
            alpha = int(255 * life_ratio)
            large, _, _ = _fonts()
            txt = large.render(f"{name} joined!", True, color)
            txt.set_alpha(alpha)
            y = 80 + int((1 - life_ratio) * 30)
            screen.blit(txt, (SCREEN_W // 2 - txt.get_width() // 2, y))


def draw_reload_bar(screen, x: float, y: float, progress: float, width: int = 40):
    """Draw a small reload progress bar under the player."""
    h = 4
    bw = width
    bh = h
    bx = int(x - bw // 2)
    by = int(y + PLAYER_SIZE // 2 + 4)
    pygame.draw.rect(screen, (60, 60, 60), (bx, by, bw, bh), border_radius=2)
    if progress > 0:
        pygame.draw.rect(screen, (255, 200, 50), (bx, by, int(bw * progress), bh), border_radius=2)


def draw_truth_nuke_flash(screen, vfx_list: list, local_pid=None):
    """Draw full-screen truth nuke image + fade on top of everything."""
    for v in vfx_list:
        if v.get("type") != "truth_nuke_flash":
            continue
        owner = v.get("owner")
        life = v.get("life", 0)
        max_life = v.get("max_life", 1.2)
        if life <= 0:
            continue
        elapsed = max_life - life

        # Everyone gets a brief bright white impact flash
        if elapsed < 0.15:
            flash_alpha = int(255 * (1 - elapsed / 0.15))
            flash = pygame.Surface((SCREEN_W, SCREEN_H))
            flash.set_alpha(flash_alpha)
            flash.fill((255, 255, 255))
            screen.blit(flash, (0, 0))

        # Only non-owner players get the image + fade
        if local_pid is not None and owner == local_pid:
            continue

        # Draw the image with a smooth alpha fade
        img = _load_truth_nuke_img()
        if img:
            iw, ih = img.get_size()
            scale = max(SCREEN_W / iw, SCREEN_H / ih)
            scaled = pygame.transform.scale(img, (int(iw * scale), int(ih * scale)))
            rect = scaled.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2))

            # Image fades from full opacity down to 0 over 0.15s -> 1.0s
            img_fade_start = 0.15
            img_fade_end = 1.0
            if elapsed < img_fade_start:
                img_alpha = 255
            elif elapsed < img_fade_end:
                t = (elapsed - img_fade_start) / (img_fade_end - img_fade_start)
                img_alpha = int(255 * (1 - t))
            else:
                img_alpha = 0

            if img_alpha > 0:
                scaled.set_alpha(img_alpha)
                screen.blit(scaled, rect)
        else:
            # Fallback: giant red text so something is always visible
            large = _fonts()[0]
            txt = large.render("TRUTH NUKE", True, (255, 0, 0))
            screen.blit(txt, (SCREEN_W // 2 - txt.get_width() // 2, SCREEN_H // 2 - txt.get_height() // 2))

        # Smooth fade to black starts at 0.2s and finishes by 1.0s.
        black_start = 0.2
        black_end = 1.0
        if elapsed > black_start:
            t = min(1.0, (elapsed - black_start) / (black_end - black_start))
            # Smoothstep ease-in for cleaner feel
            fade = t * t * (3 - 2 * t)
            overlay = pygame.Surface((SCREEN_W, SCREEN_H))
            overlay.set_alpha(int(255 * fade))
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))


def draw_death_screen(screen, players_state: dict, local_pid, respawn_timer: float):
    """Show killer info and fade to black as respawn approaches."""
    me = players_state.get(str(local_pid))
    if not me or me.get("al", True):
        return
    rt = respawn_timer
    if rt <= 0 or rt > 10:
        return

    max_rt = 2.5  # RESPAWN_TIME
    fade = min(1.0, rt / max_rt)
    alpha = int(200 * fade)

    # Dark overlay
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((10, 10, 15, alpha))
    screen.blit(overlay, (0, 0))

    large, medium, small = _fonts()

    # Killer info
    killer_pid = me.get("lk", -1)
    killer = players_state.get(str(killer_pid))
    if killer:
        char_id = killer.get("ch", "mate1")
        name = killer.get("n", "Unknown")
        head = _get_head(char_id, 96)
        if head:
            hr = head.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 40))
            screen.blit(head, hr)
        else:
            pygame.draw.ellipse(screen, tuple(killer.get("c", (255, 255, 255))), (SCREEN_W // 2 - 48, SCREEN_H // 2 - 88, 96, 96))

        # Name
        name_txt = large.render(name, True, (255, 80, 80))
        name_txt.set_alpha(int(255 * fade))
        screen.blit(name_txt, (SCREEN_W // 2 - name_txt.get_width() // 2, SCREEN_H // 2 + 30))

    # Weapon
    weapon_name = "Glock"
    if killer:
        weapon_name = killer.get("w", "glock").upper()
    wep_txt = medium.render(f"Killed by {weapon_name}", True, (200, 200, 200))
    wep_txt.set_alpha(int(255 * fade))
    screen.blit(wep_txt, (SCREEN_W // 2 - wep_txt.get_width() // 2, SCREEN_H // 2 + 80))

    # Respawn countdown
    if rt > 0 and rt < 10:
        cd_txt = small.render(f"Respawning in {rt:.1f}s...", True, (160, 160, 160))
        cd_txt.set_alpha(int(255 * fade))
        screen.blit(cd_txt, (SCREEN_W // 2 - cd_txt.get_width() // 2, SCREEN_H // 2 + 120))


def draw_ability_popup(screen, popup: dict):
    large, _, _ = _fonts()
    name = popup.get("name", "")
    color = popup.get("color", (255, 255, 255))
    life = popup.get("life", 0)
    alpha = min(255, int(255 * min(1.0, life / 0.3)))
    for offset in range(4, 0, -1):
        shadow = large.render(name, True, (0, 0, 0))
        shadow.set_alpha(80)
        screen.blit(shadow, (SCREEN_W // 2 - shadow.get_width() // 2 + offset,
                             SCREEN_H - 100 + offset))
    txt = large.render(name, True, color)
    txt.set_alpha(alpha)
    screen.blit(txt, (SCREEN_W // 2 - txt.get_width() // 2, SCREEN_H - 100))
    line_w = txt.get_width()
    line_y = SCREEN_H - 95 + txt.get_height()
    pygame.draw.line(screen, color,
                     (SCREEN_W // 2 - line_w // 2, line_y),
                     (SCREEN_W // 2 + line_w // 2, line_y), 3)


def draw_hud(screen, local_pid=None, map_name="", timer=None, mode_name="", players_state=None):
    _, medium, small_font = _fonts()
    hint = small_font.render("WASD MOVE  |  MOUSE AIM/FIRE  |  E ABILITY", True, (205, 215, 225))
    screen.blit(hint, (12, 12))
    if local_pid is not None:
        col = PLAYER_COLORS[local_pid % len(PLAYER_COLORS)]
        me_name = f"P{local_pid}"
        if players_state:
            me = players_state.get(str(local_pid))
            if me:
                me_name = me.get("n", me_name)
        you = small_font.render(f"You: {me_name}", True, col)
        screen.blit(you, (12, 38))
        # Ammo counter
        me = players_state.get(str(local_pid))
        if me:
            ammo = me.get("ammo", 0)
            reloading = me.get("rl", False)
            if reloading:
                ammo_txt = small_font.render("RELOADING...", True, (255, 200, 50))
            else:
                ammo_txt = small_font.render(f"Ammo: {ammo}", True, (200, 200, 200))
            screen.blit(ammo_txt, (12, 62))
            controls = small_font.render("R RELOAD  |  SPACE DASH", True, (164, 186, 205))
            screen.blit(controls, (12, 86))
            ability = get_character(me.get("ch", "vector")).ability_name
            charge = max(0, min(100, float(me.get("chrg", 0))))
            ready = charge >= 100 or me.get("ua", False)
            box = pygame.Rect(SCREEN_W // 2 - 155, SCREEN_H - 51, 310, 42)
            pygame.draw.rect(screen, (9, 17, 28), box, border_radius=7)
            pygame.draw.rect(screen, (65, 160, 185) if ready else (60, 79, 99), box, 2, border_radius=7)
            fill = pygame.Rect(box.x + 5, box.bottom - 9, round((box.w - 10) * charge / 100), 4)
            pygame.draw.rect(screen, (75, 215, 235) if ready else (77, 126, 150), fill, border_radius=2)
            label = f"E  {ability.upper()}  {'READY' if ready else f'{int(charge)}%'}"
            ability_txt = small_font.render(label, True, (223, 247, 255) if ready else (188, 207, 219))
            screen.blit(ability_txt, ability_txt.get_rect(center=(box.centerx, box.centery - 4)))
            boost = me.get("boost", 0)
            if boost > 0:
                boost_txt = small_font.render(f"SPEED BOOST  {boost:.0f}s", True, (125, 220, 255))
                screen.blit(boost_txt, boost_txt.get_rect(midbottom=(SCREEN_W // 2, box.top - 8)))
    if mode_name:
        mn = small_font.render(f"{mode_name}", True, (200, 200, 255))
        screen.blit(mn, (SCREEN_W - mn.get_width() - 12, 12))
    if timer is not None:
        m = int(timer // 60)
        s = int(timer % 60)
        col = (255, 80, 80) if timer <= 10 else (255, 255, 255)
        time_txt = small_font.render(f"{m}:{s:02d}", True, col)
        screen.blit(time_txt, (SCREEN_W // 2 - time_txt.get_width() // 2, 12))
    if map_name:
        mn = small_font.render(f"Map: {map_name}", True, (140, 140, 160))
        screen.blit(mn, (SCREEN_W - mn.get_width() - 12, SCREEN_H - 28))

    # Spectre shot counter
    if local_pid is not None and players_state:
        me = players_state.get(str(local_pid))
        if me and me.get("ab") == "directors_cut" and me.get("ua"):
            shots = me.get("ud", {}).get("shots", 0)
            max_shots = me.get("ud", {}).get("max_shots", 10)
            remaining = max(0, max_shots - shots)
            txt = medium.render(f"POPCORN: {remaining}", True, (255, 215, 0))
            screen.blit(txt, (SCREEN_W // 2 - txt.get_width() // 2, SCREEN_H - 140))


def draw_damage_numbers(screen, numbers: list):
    _, _, small_font = _fonts()
    for dn in numbers:
        life_ratio = max(0, dn["life"] / dn["max_life"])
        alpha = int(255 * life_ratio)
        col = (255, 80, 80)
        txt = small_font.render(dn["text"], True, col)
        surf = pygame.Surface(txt.get_size(), pygame.SRCALPHA)
        surf.blit(txt, (0, 0))
        surf.set_alpha(alpha)
        screen.blit(surf, (dn["x"] - txt.get_width() // 2, dn["y"]))


def draw_hit_flash(screen, intensity: float):
    if intensity <= 0:
        return
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    alpha = int(100 * min(1.0, intensity))
    overlay.fill((255, 0, 0, alpha))
    screen.blit(overlay, (0, 0))


def draw_scoreboard(screen, players_state: dict, y_start: int = 42):
    _, _, small_font = _fonts()
    items = []
    for pid_str, p in players_state.items():
        name = p.get("n", f"P{pid_str}")
        score = p.get("sc", 0)
        k = p.get("k", 0)
        d = p.get("d", 0)
        items.append((name, score, k, d, tuple(p["c"])))
    items.sort(key=lambda x: x[1], reverse=True)

    x_base = SCREEN_W - 140
    title = small_font.render("SCORES", True, (255, 255, 255))
    screen.blit(title, (x_base, y_start))
    for i, (name, score, k, d, color) in enumerate(items):
        txt = small_font.render(f"{name}: {score}  ({k}/{d})", True, color)
        screen.blit(txt, (x_base, y_start + 22 + i * 20))


def draw_arena(screen, state: dict, local_pid=None, show_scores=True,
               damage_numbers=None, flash_intensity=0.0):
    wall_rects = state.get("map", {}).get("walls", []) if state else []
    # Fallback: load walls from map registry if host stopped sending them
    if not wall_rects and state:
        map_id = state.get("map", {}).get("id", "")
        if map_id:
            from core.maps import get_map
            try:
                m = get_map(map_id)
                if m:
                    wall_rects = m.walls
            except Exception:
                pass

    # Compute screen shake
    shake_x, shake_y = 0, 0
    shake = state.get("shake") if state else None
    if shake and shake.get("life", 0) > 0:
        intensity = shake.get("intensity", 0)
        shake_x = random.randint(-int(intensity), int(intensity))
        shake_y = random.randint(-int(intensity), int(intensity))

    # Draw world onto temp surface
    world = pygame.Surface((SCREEN_W, SCREEN_H))
    draw_bg(world, wall_rects)

    if not state:
        large, _, _ = _fonts()
        t = large.render("Waiting for server...", True, (255, 255, 255))
        world.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2))
        screen.blit(world, (shake_x, shake_y))
        return

    me = state.get("p", {}).get(str(local_pid)) if local_pid is not None else None

    # Ground layer (decals)
    if state.get("ground_decals"):
        draw_ground_decals(world, state["ground_decals"])
    draw_buffs(world, state.get("buffs", []))

    # Trajectory guide for Spectre's bouncing bullets (currently hidden).
    # me = state.get("p", {}).get(str(local_pid)) if state else None
    # if me and me.get("ab") == "directors_cut" and me.get("ua"):
    #     _draw_trajectory(world, me["x"], me["y"], me["a"], wall_rects)

    # Players
    draw_players(world, state.get("p", {}), local_pid)

    # Projectiles
    draw_bullets(world, state.get("b", []))
    draw_hack_packets(world, state.get("hack_packets", []))
    draw_bombs(world, state.get("bombs", []))
    draw_beams(world, state.get("beams", []))
    draw_reels(world, state.get("reels", []))

    # VFX layer
    if state.get("vfx"):
        draw_vfx(world, state["vfx"], local_pid)

    # Particles
    if state.get("particles"):
        draw_particles(world, state["particles"])

    # Damage numbers
    if damage_numbers:
        draw_damage_numbers(world, damage_numbers)

    # Blit world with shake
    screen.blit(world, (shake_x, shake_y))

    # Screen effects (desaturation for Spectre)
    screen_effect = state.get("screen_effect") if state else None
    if screen_effect and screen_effect.get("life", 0) > 0:
        effect_type = screen_effect.get("type")
        if effect_type == "desaturate":
            # Gray overlay
            life_ratio = max(0, screen_effect["life"] / 30.0)
            alpha = min(255, int(100 * life_ratio))
            overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            overlay.fill((80, 80, 80, alpha))
            screen.blit(overlay, (0, 0))
            # Redraw owner player in full color
            owner = screen_effect.get("owner")
            players = state.get("p", {})
            if owner is not None and str(owner) in players:
                p = players[str(owner)]
                if p.get("al", True):
                    x, y = p["x"], p["y"]
                    char_id = p.get("ch", "mate1")
                    head = _get_head(char_id, PLAYER_SIZE)
                    if head:
                        screen.blit(head, head.get_rect(center=(x, y)))
            # Film border
            border_h = 30
            pygame.draw.rect(screen, (10, 10, 10), (0, 0, SCREEN_W, border_h))
            pygame.draw.rect(screen, (10, 10, 10), (0, SCREEN_H - border_h, SCREEN_W, border_h))
            # Sprocket holes
            for x in range(0, SCREEN_W, 40):
                pygame.draw.rect(screen, (40, 40, 40), (x + 10, 5, 8, 8))
                pygame.draw.rect(screen, (40, 40, 40), (x + 10, SCREEN_H - 20, 8, 8))

    # Death screen overlay (no shake)
    if me and not me.get("al", True):
        draw_death_screen(screen, state.get("p", {}), local_pid, me.get("rt", 0.0))

    # HUD layer (no shake)
    map_name = state.get("map", {}).get("name", "")
    timer = state.get("timer")
    mode_name = state.get("mode", "")
    draw_hud(screen, local_pid, map_name, timer=timer, mode_name=mode_name, players_state=state.get("p"))
    if show_scores:
        draw_scoreboard(screen, state.get("p", {}))
    if flash_intensity > 0:
        draw_hit_flash(screen, flash_intensity)
    if state.get("ability_popup"):
        draw_ability_popup(screen, state["ability_popup"])

    # Truth nuke full-screen flash (drawn on top of everything)
    if state.get("vfx"):
        draw_truth_nuke_flash(screen, state["vfx"], local_pid)


# ---------------------------------------------------------------------------
# Map preview (for map select screen)
# ---------------------------------------------------------------------------
def draw_map_preview(screen, rect: pygame.Rect, wall_rects: list, spawns: list, selected: bool = False):
    bg = (30, 30, 42)
    border = (120, 120, 200) if selected else (60, 60, 80)
    pygame.draw.rect(screen, bg, rect, border_radius=8)
    pygame.draw.rect(screen, border, rect, 3, border_radius=8)

    pad = 12
    inner = pygame.Rect(rect.x + pad, rect.y + pad, rect.w - pad * 2, rect.h - pad * 2)
    scale_x = inner.w / 1280
    scale_y = inner.h / 720

    for w in wall_rects:
        wx = int(inner.x + w[0] * scale_x)
        wy = int(inner.y + w[1] * scale_y)
        ww = max(2, int(w[2] * scale_x))
        wh = max(2, int(w[3] * scale_y))
        pygame.draw.rect(screen, WALL_COLOR, (wx, wy, ww, wh))

    for sx, sy in spawns:
        px = int(inner.x + sx * scale_x)
        py = int(inner.y + sy * scale_y)
        pygame.draw.circle(screen, (0, 255, 100), (px, py), 3)


# ---------------------------------------------------------------------------
# Character portrait (for character select screen)
# ---------------------------------------------------------------------------
def draw_char_card(screen, rect: pygame.Rect, char, selected: bool = False, hover: bool = False):
    """Draw a character selection card."""
    bg = (35, 35, 50)
    border = (120, 120, 220) if selected else ((80, 80, 120) if hover else (55, 55, 75))
    pygame.draw.rect(screen, bg, rect, border_radius=10)
    pygame.draw.rect(screen, border, rect, 3, border_radius=10)

    # Head or fallback circle
    head_size = 64
    head = _get_head(char.id, head_size)
    head_rect = pygame.Rect(0, 0, head_size, head_size)
    head_rect.center = (rect.centerx, rect.y + 55)

    if head:
        screen.blit(head, head_rect)
    else:
        pygame.draw.ellipse(screen, char.color, head_rect)
        _, medium, _ = _fonts()
        ini = medium.render(char.initials, True, (255, 255, 255))
        screen.blit(ini, (head_rect.centerx - ini.get_width() // 2, head_rect.centery - ini.get_height() // 2))

    # Name
    _, medium, small = _fonts()
    name = medium.render(char.name, True, (255, 255, 255))
    screen.blit(name, (rect.centerx - name.get_width() // 2, rect.y + 100))

    if selected:
        ready = small.render("SELECTED", True, (100, 255, 100))
        screen.blit(ready, (rect.centerx - ready.get_width() // 2, rect.bottom - 28))


def draw_pause_menu(screen, buttons: dict, mouse_pos: tuple):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H))
    overlay.set_alpha(180)
    overlay.fill((10, 10, 20))
    screen.blit(overlay, (0, 0))

    large, medium, _ = _fonts()
    title = large.render("PAUSED", True, (255, 255, 255))
    screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 180))

    for label, data in buttons.items():
        rect = data["rect"]
        hover = rect.collidepoint(mouse_pos)
        bg = (80, 100, 200) if hover else (60, 60, 100)
        pygame.draw.rect(screen, bg, rect, border_radius=6)
        if hover:
            pygame.draw.rect(screen, (180, 180, 255), rect, 2, border_radius=6)
        txt = medium.render(label, True, (255, 255, 255))
        screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


def draw_win_screen(screen, game_over: dict, buttons: dict, mouse_pos: tuple):
    """Draw match end podium screen."""
    # Dark overlay
    overlay = pygame.Surface((SCREEN_W, SCREEN_H))
    overlay.set_alpha(200)
    overlay.fill((10, 10, 20))
    screen.blit(overlay, (0, 0))

    large, medium, small = _fonts()

    # Title
    title = large.render("MATCH OVER", True, (255, 215, 0))
    screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 80))

    mode = game_over.get("mode", "")
    mode_txt = medium.render(mode, True, (180, 180, 200))
    screen.blit(mode_txt, (SCREEN_W // 2 - mode_txt.get_width() // 2, 130))

    # Podium
    podium = game_over.get("podium", [])
    if len(podium) >= 1:
        _draw_podium_slot(screen, 1, podium[0], 640, 220, (255, 215, 0), large, medium, small)
    if len(podium) >= 2:
        _draw_podium_slot(screen, 2, podium[1], 400, 280, (192, 192, 192), large, medium, small)
    if len(podium) >= 3:
        _draw_podium_slot(screen, 3, podium[2], 880, 300, (205, 127, 50), large, medium, small)

    # Buttons
    for label, data in buttons.items():
        rect = data["rect"]
        hover = rect.collidepoint(mouse_pos)
        if label == "REMATCH":
            bg = (80, 180, 80) if hover else (60, 120, 60)
            border = (150, 255, 150) if hover else None
        else:
            bg = (80, 100, 200) if hover else (60, 60, 100)
            border = (180, 180, 255) if hover else None
        pygame.draw.rect(screen, bg, rect, border_radius=6)
        if border:
            pygame.draw.rect(screen, border, rect, 2, border_radius=6)
        txt = medium.render(label, True, (255, 255, 255))
        screen.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))


def _draw_podium_slot(screen, rank: int, pdata: dict, cx: int, y: int, color, large, medium, small):
    """Draw one podium position."""
    char_id = pdata.get("ch", "mate1")
    char = get_character(char_id)
    name = pdata.get("n", char.name)

    head = _get_head(char_id, 48)
    if head:
        hr = head.get_rect(center=(cx, y + 30))
        screen.blit(head, hr)
    else:
        pygame.draw.ellipse(screen, char.color, (cx - 24, y + 6, 48, 48))
        ini = small.render(char.initials, True, (255, 255, 255))
        screen.blit(ini, (cx - ini.get_width() // 2, y + 24))

    # Rank
    rank_txt = large.render(f"#{rank}", True, color)
    screen.blit(rank_txt, (cx - rank_txt.get_width() // 2, y - 45))

    # Name
    name_txt = medium.render(name, True, (255, 255, 255))
    screen.blit(name_txt, (cx - name_txt.get_width() // 2, y + 58))

    # Score / K-D
    score = pdata.get("sc", 0)
    kills = pdata.get("k", 0)
    deaths = pdata.get("d", 0)
    stats = small.render(f"{score} pts  ({kills}/{deaths})", True, (180, 180, 180))
    screen.blit(stats, (cx - stats.get_width() // 2, y + 88))
