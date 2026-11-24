# BYTEFALL

BYTEFALL is a native Pygame top-down arena game and computer-network project for **1–4 players on the same Wi-Fi network**. One player's computer is the authoritative host. The host enters the arena immediately; up to three other players can discover and join the running match. Clients send only their controls and chat messages, while the host simulates the match and broadcasts authoritative snapshots.

This is a desktop game, not a website. It opens in its own Pygame window and can be packaged as `BYTEFALL.app` on macOS or `BYTEFALL.exe` on Windows.

## Run from source

Install Python 3.11 or newer on every computer:

```bash
python -m venv .venv
# Windows
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py

# macOS/Linux
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

The supplied **Metallic Drones** theme is bundled locally and loops during play. No internet connection is needed after installation.

## Play over Wi-Fi

1. Connect up to four computers to the same trusted Wi-Fi or private hotspot.
2. Start BYTEFALL on every computer.
3. One player enters a name, selects **HOST GAME**, chooses an operator and map, and enters the arena immediately.
4. The other players select **JOIN GAME**, then choose the detected BYTEFALL session. Manual host IPv4 entry is available if broadcast discovery is filtered.
5. Every client selects an operator and joins the running arena. No lobby restart is required.

| Control | Action |
|---|---|
| WASD | Move |
| Mouse | Aim |
| Left click | Fire |
| E | Operator ability |
| R | Reload |
| Space | Dash |
| Esc | Pause |
| F11 | Fullscreen |
| T or Enter | Open chat; Enter sends; Esc cancels |

## Networking emphasis

- **UDP 5554:** host discovery beacon broadcast once per second.
- **UDP 5555:** join, ready, input and authoritative state messages.
- **Host authority:** clients never submit health, score, collision results or winners.
- **Authoritative chat:** the host validates sender endpoints, rate-limits text and repeats ordered history in snapshots.
- **Sequence numbers:** snapshots carry increasing sequence IDs.
- **Timeouts:** inactive clients are removed after 10 seconds; clients detect a silent host.
- **No cloud:** traffic stays on the local network and does not require router port forwarding.

See [the network architecture](docs/NETWORK_ARCHITECTURE.md) and [LAN rehearsal](docs/LAN_TESTING.md).

## Windows executable

On Windows, install PyInstaller and run `build.bat`:

```bat
.venv\Scripts\pip install -r requirements.txt pyinstaller
build.bat
```

The result is `dist\BYTEFALL.exe`. Allow it through Windows Firewall on **Private networks**. If discovery is blocked, join using the host's Wi-Fi IPv4 address.

## macOS application

Install PyInstaller in the virtual environment, then run:

```bash
.venv/bin/pip install pyinstaller
./build_mac.sh
```

The result is `dist/BYTEFALL.app`. On the first launch, macOS may ask whether BYTEFALL can accept incoming network connections; allow this while connected to the private Wi-Fi used for the match.

## Verification

The regression suite covers the complete host click path, every operator ability, four-player admission, chat, packet ordering, sender validation, match reset and a real UDP loopback exchange:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m unittest -v tests.test_bytefall_project
```

## Project structure

```text
core/       authoritative entities, physics, operators and music
net/        UDP protocol, host/client transport and LAN discovery
scenes/     menu, operator selection, lobby and game loops
assets/     locally bundled music and sound assets
render.py   game rendering from authoritative snapshots
```
