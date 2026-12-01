import pygame
import sys
import traceback
from datetime import datetime
from pathlib import Path
from core.display import init
from core.assets import asset_path
from scenes.menu import MenuScene


def run_game():
    pygame.init()
    pygame.key.set_repeat(400, 50)
    try:
        pygame.mixer.init()
        from core.music import start_theme
        start_theme()
    except Exception as e:
        print(f"[AUDIO] Mixer init failed: {e}")
    init()
    try:
        pygame.display.set_icon(pygame.image.load(asset_path("bytefall_icon.png")))
    except (OSError, pygame.error) as error:
        print(f"[DISPLAY] Icon unavailable: {error}")
    screen = pygame.display.get_surface()
    clock = pygame.time.Clock()

    scene = MenuScene(screen, clock)
    while scene is not None:
        scene = scene.run()


def write_crash_report(error: BaseException, target: Path = None) -> Path:
    """Persist a useful traceback so packaged-app failures are diagnosable."""
    target = Path(target) if target else Path.home() / "BYTEFALL-crash.log"
    report = (
        "BYTEFALL crash report\n"
        f"Time: {datetime.now().astimezone().isoformat()}\n"
        f"Error: {type(error).__name__}: {error}\n\n"
        f"{traceback.format_exc()}"
    )
    target.write_text(report, encoding="utf-8")
    return target


def _show_crash_screen(error: BaseException, report_path: Path):
    """Keep the native window open with recovery information instead of vanishing."""
    try:
        if not pygame.get_init():
            pygame.init()
        if pygame.display.get_surface() is None:
            pygame.display.set_mode((960, 540))
        screen = pygame.display.get_surface()
        title_font = pygame.font.Font(None, 58)
        body_font = pygame.font.Font(None, 28)
        clock = pygame.time.Clock()
        waiting = True
        while waiting:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting = False
                elif event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                    waiting = False
            screen.fill((13, 15, 23))
            title = title_font.render("BYTEFALL encountered an error", True, (255, 90, 105))
            screen.blit(title, title.get_rect(center=(screen.get_width() // 2, 150)))
            lines = [
                f"{type(error).__name__}: {str(error)[:90]}",
                "A crash report was saved here:",
                str(report_path),
                "Press Enter or Escape to close.",
            ]
            for index, line in enumerate(lines):
                color = (150, 220, 255) if index == 2 else (220, 225, 235)
                surface = body_font.render(line, True, color)
                screen.blit(surface, surface.get_rect(center=(screen.get_width() // 2, 230 + index * 48)))
            pygame.display.flip()
            clock.tick(30)
    except Exception:
        pass


def main() -> int:
    try:
        run_game()
        return 0
    except Exception as error:
        try:
            report_path = write_crash_report(error)
        except Exception:
            report_path = Path.home() / "BYTEFALL-crash.log"
        print(f"[FATAL] {error}\nCrash report: {report_path}", file=sys.stderr)
        _show_crash_screen(error, report_path)
        return 1
    finally:
        pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
