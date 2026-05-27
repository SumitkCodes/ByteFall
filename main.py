import pygame
import sys
from core.display import init
from scenes.menu import MenuScene


def main():
    pygame.init()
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
