"""Generate BYTEFALL's window icon and Windows executable icon."""

import os
import struct
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame


def generate(destination=Path("assets")):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    pygame.init()
    size = 512
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.rect(surface, (10, 18, 33), (0, 0, size, size), border_radius=112)
    pygame.draw.rect(surface, (65, 185, 230), (15, 15, size - 30, size - 30), 12, border_radius=102)

    # The B is a continuous circuit path; the falling squares carry the game name.
    stroke = (225, 245, 255)
    glyph = pygame.Surface((size, size), pygame.SRCALPHA)
    for center, outer, inner in (((266, 172), 88, 48), ((266, 322), 88, 48)):
        pygame.draw.circle(glyph, stroke, center, outer)
        pygame.draw.circle(glyph, (0, 0, 0, 0), center, inner)
    pygame.draw.rect(glyph, (0, 0, 0, 0), (0, 72, 266, 344))
    pygame.draw.line(glyph, stroke, (154, 105), (154, 400), 42)
    pygame.draw.line(glyph, stroke, (154, 106), (266, 106), 42)
    pygame.draw.line(glyph, stroke, (154, 245), (266, 245), 42)
    pygame.draw.line(glyph, stroke, (154, 398), (266, 398), 42)
    surface.blit(glyph, (0, 0))
    pygame.draw.rect(surface, (70, 220, 240), (315, 326, 36, 36), border_radius=5)
    pygame.draw.rect(surface, (255, 88, 150), (350, 386, 28, 28), border_radius=4)
    pygame.draw.rect(surface, (70, 220, 240), (304, 430, 18, 18), border_radius=3)

    png = destination / "bytefall_icon.png"
    pygame.image.save(surface, str(png))
    small = pygame.transform.smoothscale(surface, (256, 256))
    small_png = destination / "bytefall_icon_256.png"
    pygame.image.save(small, str(small_png))
    payload = small_png.read_bytes()
    ico = destination / "bytefall.ico"
    ico.write_bytes(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", 0, 0, 0, 0, 1, 32, len(payload), 22) + payload)
    small_png.unlink()
    pygame.quit()
    return png, ico


if __name__ == "__main__":
    for path in generate():
        print(path)
