r"""Launch three game instances on the same machine for quick multiplayer testing.

Usage:
    .venv\Scripts\python test_local.py

This spawns one host and two clients so the minimum-size match can start.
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
    env_host["BYTEFALL_TEST"] = "1"

    env_client_a = base_env.copy()
    env_client_a["SDL_VIDEO_WINDOW_POS"] = "700,50"
    env_client_a["BYTEFALL_TEST"] = "1"
    env_client_b = base_env.copy()
    env_client_b["SDL_VIDEO_WINDOW_POS"] = "700,550"
    env_client_b["BYTEFALL_TEST"] = "1"

    print("=" * 50)
    print("BYTEFALL — Local Multiplayer Test")
    print("=" * 50)
    print("Launching HOST instance  (top-left window)...")
    host_proc = subprocess.Popen([python, "main.py"], env=env_host)

    print("Launching two CLIENT instances...")
    client_a = subprocess.Popen([python, "main.py"], env=env_client_a)
    client_b = subprocess.Popen([python, "main.py"], env=env_client_b)
    processes = [host_proc, client_a, client_b]

    print("\nThree instances are running.")
    print(
        "1. HOST window:  click HOST GAME → pick character → pick map\n"
        "2. BOTH CLIENT windows: click JOIN GAME → SCAN LAN → click your server\n"
        "   (Or type 127.0.0.1 if SCAN LAN doesn't show it.)\n"
    )
    print("Tip: Click a window to give it focus — keyboard/mouse only control the focused window.")
    print("Press Ctrl+C here to stop all instances.\n")

    try:
        for process in processes:
            process.wait()
    except KeyboardInterrupt:
        print("\nShutting down...")
        for process in processes:
            process.terminate()
        try:
            for process in processes:
                process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            for process in processes:
                process.kill()


if __name__ == "__main__":
    main()
