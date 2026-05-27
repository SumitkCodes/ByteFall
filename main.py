import pygame
import sys
from core.display import init
from scenes.menu import MenuScene


def main():
    pygame.init()
    pygame.key.set_repeat(400, 50)
    try:
        pygame.mixer.init()
    except Exception as e:
        print(f"[AUDIO] Mixer init failed: {e}")
    init()
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()

    scene = MenuScene(screen, clock)
    while scene is not None:
        scene = scene.run()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
