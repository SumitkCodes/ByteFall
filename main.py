import pygame
import sys
from scenes.menu import MenuScene


def main():
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    pygame.display.set_caption("LAN Arena")
    clock = pygame.time.Clock()

    scene = MenuScene(screen, clock)
    while scene is not None:
        scene = scene.run()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
