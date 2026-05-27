import pygame
from config import SCREEN_W, SCREEN_H


def resolve_walls(x: float, y: float, size: int, walls: list) -> tuple[float, float]:
    """Push a square out of any overlapping walls (axis-aligned), then clamp to screen.

    Uses minimum penetration depth: resolves along the axis with the smallest overlap,
    which prevents sliding along a wall from teleporting the player to the far edge.
    """
    r = size // 2
    rect = pygame.Rect(x - r, y - r, size, size)
    for w in walls:
        if rect.colliderect(w):
            # Overlap amounts on each axis
            overlap_left = rect.right - w.left
            overlap_right = w.right - rect.left
            overlap_top = rect.bottom - w.top
            overlap_bottom = w.bottom - rect.top

            overlap_x = min(overlap_left, overlap_right)
            overlap_y = min(overlap_top, overlap_bottom)

            if overlap_x <= overlap_y:
                # Resolve horizontally — push out of the side we overlap least
                if rect.centerx < w.centerx:
                    x -= overlap_x
                else:
                    x += overlap_x
            else:
                # Resolve vertically
                if rect.centery < w.centery:
                    y -= overlap_y
                else:
                    y += overlap_y

            rect = pygame.Rect(x - r, y - r, size, size)
    # Hard clamp so players never walk off screen
    x = max(r, min(SCREEN_W - r, x))
    y = max(r, min(SCREEN_H - r, y))
    return x, y
