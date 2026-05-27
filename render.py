"""Renderer: state dict goes in, pixels come out.

Completely decoupled from game logic. Adding new visual features only
requires touching this file.
"""
import pygame
import math
import os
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


def _load_glock():
    global _glock_orig
    if _glock_orig is None:
        path = asset_path("glock.png")
        if os.path.exists(path):
            _glock_orig = pygame.image.load(path).convert_alpha()
        else:
            _glock_orig = None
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


def _get_head(char_id: str, size: int = 32):
    """Load and cache a character head image, or return None for fallback."""
    key = (char_id, size)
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
        _head_cache[key] = None
        return None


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
    screen.fill(BG)
    for x in range(0, SCREEN_W, 40):
        pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, SCREEN_H))
    for y in range(0, SCREEN_H, 40):
        pygame.draw.line(screen, GRID_COLOR, (0, y), (SCREEN_W, y))
    for r in wall_rects:
        pygame.draw.rect(screen, WALL_COLOR, pygame.Rect(*r))


def draw_players(screen, players_state: dict):
    _, _, small_font = _fonts()
    for pid_str, p in players_state.items():
        if not p.get("al", True):
            continue
        x, y, angle = p["x"], p["y"], p["a"]
        color = tuple(p["c"])
        char_id = p.get("ch", "mate1")
        r = PLAYER_SIZE // 2

        # Try to draw head sprite first
        head = _get_head(char_id, PLAYER_SIZE)
        if head:
            head_rect = head.get_rect(center=(x, y))
            screen.blit(head, head_rect)
        else:
            # Fallback: colored circle with initials
            pygame.draw.ellipse(screen, color, (x - r, y - r, PLAYER_SIZE, PLAYER_SIZE))
            char = get_character(char_id)
            ini = small_font.render(char.initials, True, (255, 255, 255))
            screen.blit(ini, (x - ini.get_width() // 2, y - ini.get_height() // 2))

        # Draw Glock sprite orbiting the player at arm's length
        angle_deg = -math.degrees(angle)
        gun = _get_rotated_glock(angle_deg)
        if gun:
            orbit_r = PLAYER_SIZE // 2 + 8
            gun_x = x + math.cos(angle) * orbit_r
            gun_y = y + math.sin(angle) * orbit_r
            gun_rect = gun.get_rect(center=(gun_x, gun_y))
            screen.blit(gun, gun_rect)
        else:
            ex = x + math.cos(angle) * 22
            ey = y + math.sin(angle) * 22
            pygame.draw.line(screen, (255, 255, 255), (x, y), (ex, ey), 3)

        # Health bar
        hp = p.get("hp", 100)
        hp_ratio = max(0, hp) / 100
        pygame.draw.rect(screen, (200, 0, 0), (x - r, y - r - 10, PLAYER_SIZE, 5))
        pygame.draw.rect(screen, (0, 220, 0), (x - r, y - r - 10, int(PLAYER_SIZE * hp_ratio), 5))

        # Label
        label = small_font.render(f"P{pid_str}", True, (255, 255, 255))
        screen.blit(label, (x - label.get_width() // 2, y - r - 28))


def draw_bullets(screen, bullets_state: list):
    for b in bullets_state:
        bx, by = b["x"], b["y"]
        radius = b.get("r", 4)
        color = tuple(b.get("c", (255, 255, 50)))
        pygame.draw.circle(screen, color, (int(bx), int(by)), radius)


def draw_hud(screen, local_pid=None, map_name="", timer=None, mode_name=""):
    _, _, small_font = _fonts()
    hint = small_font.render("WASD move | Mouse aim | Click shoot | ESC menu", True, (160, 160, 160))
    screen.blit(hint, (12, 12))
    if local_pid is not None:
        col = PLAYER_COLORS[local_pid % len(PLAYER_COLORS)]
        you = small_font.render(f"You: P{local_pid}", True, col)
        screen.blit(you, (12, 38))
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
        screen.blit(mn, (SCREEN_W - mn.get_width() - 12, 720 - 28))


def draw_scoreboard(screen, players_state: dict, y_start: int = 42):
    _, _, small_font = _fonts()
    items = []
    for pid_str, p in players_state.items():
        name = f"P{pid_str}"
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


def draw_arena(screen, state: dict, local_pid=None, show_scores=True):
    wall_rects = state.get("map", {}).get("walls", []) if state else []
    draw_bg(screen, wall_rects)

    if not state:
        large, _, _ = _fonts()
        t = large.render("Waiting for server...", True, (255, 255, 255))
        screen.blit(t, (SCREEN_W // 2 - t.get_width() // 2, SCREEN_H // 2))
        return

    draw_players(screen, state.get("p", {}))
    draw_bullets(screen, state.get("b", []))
    map_name = state.get("map", {}).get("name", "")
    timer = state.get("timer")
    mode_name = state.get("mode", "")
    draw_hud(screen, local_pid, map_name, timer=timer, mode_name=mode_name)
    if show_scores:
        draw_scoreboard(screen, state.get("p", {}))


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
    name = pdata.get("name", f"P{pdata.get('pid', '?')}")
    # Use character registry name
    char = get_character(char_id)
    name = char.name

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
