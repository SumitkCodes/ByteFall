"""Display helpers: fullscreen toggle and window resize.

Usage in scenes:
    from core.display import handle_display_event
    
    for event in pygame.event.get():
        if handle_display_event(event):
            self.screen = pygame.display.get_surface()
"""
import pygame
from config import SCREEN_W, SCREEN_H, TITLE

_is_fullscreen = False
_w = SCREEN_W
_h = SCREEN_H


def init():
    pygame.display.set_mode((_w, _h), pygame.RESIZABLE)
    pygame.display.set_caption(TITLE)


def _create():
    flags = pygame.FULLSCREEN | pygame.SCALED if _is_fullscreen else pygame.RESIZABLE
    pygame.display.set_mode((_w, _h), flags)


def toggle_fullscreen():
    global _is_fullscreen
    _is_fullscreen = not _is_fullscreen
    _create()


def handle_resize(event):
    global _w, _h
    if not _is_fullscreen:
        _w = max(640, event.w)
        _h = max(360, event.h)
        _create()


def handle_display_event(event):
    """Call this in every scene's event loop.
    Returns True if the display surface changed (you should update self.screen).
    """
    if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
        toggle_fullscreen()
        return True
    if event.type == pygame.VIDEORESIZE:
        handle_resize(event)
        return True
    return False


def get_size():
    return _w, _h
