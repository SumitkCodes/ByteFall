import pygame
from config import SCREEN_W, SCREEN_H


def resolve_walls(x: float, y: float, size: int, walls: list) -> tuple[float, float]:
    """Push a square out of any overlapping walls (axis-aligned), then clamp to screen."""
    r = size // 2
    rect = pygame.Rect(x - r, y - r, size, size)
    for w in walls:
        if rect.colliderect(w):
            dx = rect.centerx - w.centerx
            dy = rect.centery - w.centery
            if abs(dx) > abs(dy):
                x = (w.right + r) if dx > 0 else (w.left - r)
            else:
                y = (w.bottom + r) if dy > 0 else (w.top - r)
            rect = pygame.Rect(x - r, y - r, size, size)
    # Hard clamp so players never walk off screen
    x = max(r, min(SCREEN_W - r, x))
    y = max(r, min(SCREEN_H - r, y))
    return x, y
