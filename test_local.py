r"""Launch two game instances on the same machine for quick multiplayer testing.

Usage:
    .venv\Scripts\python test_local.py

This spawns a HOST window and a CLIENT window offset so they don't overlap.
Use your mouse to click between windows — whichever is focused receives input.
"""
import subprocess
import sys
import os


def main():
    python = sys.executable
    base_env = os.environ.copy()

    # SDL respects this env var for window position (x,y)
    env_host = base_env.copy()
    env_host["SDL_VIDEO_WINDOW_POS"] = "100,50"
    env_host["LANARENA_TEST"] = "1"

    env_client = base_env.copy()
    env_client["SDL_VIDEO_WINDOW_POS"] = "100,550"
    env_client["LANARENA_TEST"] = "1"

    print("=" * 50)
    print("LAN Arena — Local Multiplayer Test")
    print("=" * 50)
    print("Launching HOST instance  (top-left window)...")
    host_proc = subprocess.Popen([python, "main.py"], env=env_host)

    print("Launching CLIENT instance (bottom-left window)...")
    client_proc = subprocess.Popen([python, "main.py"], env=env_client)

    print("\nBoth instances are running.")
    print(
        "1. HOST window:  click HOST GAME → pick character → pick map\n"
        "2. CLIENT window: click JOIN GAME → SCAN LAN → click your server\n"
        "   (Or type 127.0.0.1 if SCAN LAN doesn't show it.)\n"
    )
    print("Tip: Click a window to give it focus — keyboard/mouse only control the focused window.")
    print("Press Ctrl+C here to kill both instances.\n")

    try:
        host_proc.wait()
        client_proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down...")
        host_proc.terminate()
        client_proc.terminate()
        try:
            host_proc.wait(timeout=3)
            client_proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            host_proc.kill()
            client_proc.kill()


if __name__ == "__main__":
    main()
