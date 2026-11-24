import pygame

from core.assets import asset_path


def start_theme(volume: float = 0.28) -> bool:
    """Start the bundled BYTEFALL theme. Audio failure never blocks the game."""
    if not pygame.mixer.get_init():
        return False
    try:
        pygame.mixer.music.load(asset_path("metallic_drones.ogg"))
        pygame.mixer.music.set_volume(volume)
        pygame.mixer.music.play(-1)
        return True
    except (pygame.error, OSError) as error:
        print(f"[AUDIO] Theme unavailable: {error}")
        return False
