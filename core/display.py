"""Display helpers: fullscreen toggle and window resize.

Usage in scenes:
    from core.display import handle_display_event

    for event in pygame.event.get():
        if handle_display_event(event):
            self.screen = pygame.display.get_surface()
"""
import sys
import pygame
from config import SCREEN_W, SCREEN_H, TITLE

_is_fullscreen = False


def _maximize_window():
    """Maximize the pygame window via platform-specific APIs."""
    if sys.platform == "win32":
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
        except Exception:
            pass


def init():
    flags = pygame.RESIZABLE | pygame.SCALED
    # Start maximized if the flag is available (pygame 2.1.3+)
    if hasattr(pygame, "MAXIMIZED"):
        flags |= pygame.MAXIMIZED
    pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)
    pygame.display.set_caption(TITLE)
    if not hasattr(pygame, "MAXIMIZED"):
        _maximize_window()


def _create():
    flags = pygame.RESIZABLE | pygame.SCALED
    if _is_fullscreen:
        flags |= pygame.FULLSCREEN
    pygame.display.set_mode((SCREEN_W, SCREEN_H), flags)


def toggle_fullscreen():
    global _is_fullscreen
    _is_fullscreen = not _is_fullscreen
    _create()


def handle_resize(event):
    # With SCALED the logical resolution stays fixed at SCREEN_W x SCREEN_H;
    # pygame handles the physical window scaling automatically.
    pass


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
    return SCREEN_W, SCREEN_H
