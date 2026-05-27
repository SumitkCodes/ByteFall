# LAN Arena

A LAN-only multiplayer arena shooter. No internet, no servers, no accounts — just you, your mates, and the same WiFi router. Pick your character (your actual face), grab a Glock, and shoot your friends.

![players](https://img.shields.io/badge/players-2--6-blue)
![platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![network](https://img.shields.io/badge/network-LAN%20only-green)

## What Is This?

LAN Arena is a top-down shooter that runs entirely over your local network. One person hosts, everyone else joins by typing the host's local IP. No port forwarding, no matchmaking, no cloud — just UDP packets flying across your WiFi.

**Current features:**
- 6 playable characters with real face sprites
- 3 maps (Warehouse, Crossroads, The Arena)
- Glock pistol with orbiting sprite
- Scoreboard (kills/deaths)
- Host-authoritative networking (no cheating)
- In-game pause menu (ESC)
- Single `.exe` file — no install needed

## Quick Start

### Host

1. Run `dist/LANArena.exe` (or `python main.py`)
2. Click **HOST GAME**
3. Pick your character
4. Pick a map
5. Your friends will see your game automatically when they **SCAN LAN**

### Join

1. Run the same `.exe`
2. Click **JOIN GAME**
3. Click **SCAN LAN** — your friend's game should appear
4. Click the server to join (or type the IP manually if scanning fails)
5. Pick your character
6. Click **CONFIRM**

### Controls

| Key | Action |
|-----|--------|
| `WASD` | Move |
| `Mouse` | Aim |
| `Left Click` | Shoot |
| `ESC` | Pause menu |

## Building from Source

### Requirements

- Python 3.11+
- Windows (for the `.exe` build)

### Setup

```bash
# Using uv (recommended)
uv venv
uv pip install -r requirements.txt

# Or using pip
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

### Run

```bash
.venv\Scripts\python main.py
```

### Build standalone `.exe`

```bash
# One-click
build.bat

# Or manually
.venv\Scripts\pyinstaller --onefile --windowed main.py --name LANArena --add-data "assets;assets"
```

The `.exe` appears in `dist/LANArena.exe`.

## Adding Characters

See [`docs/adding-characters.md`](docs/adding-characters.md) for the full guide. It's one PNG + one line of code.

**Quick version:**
1. Drop a transparent head PNG into `assets/heads/`
2. Add one line to `core/characters.py`
3. Rebuild with `build.bat`

## Project Structure

```
local-game/
├── main.py              # Entry point, scene manager
├── config.py            # Constants
├── requirements.txt
├── build.bat            # One-click compile
├── assets/
│   ├── glock.png        # Weapon sprite
│   └── heads/           # Character face sprites
│       ├── sonny.png
│       ├── bailey.png
│       ├── jacob.png
│       ├── isaak.png
│       ├── taj.png
│       └── finn.png
├── core/
│   ├── characters.py    # Character registry
│   ├── entities.py      # Player, Bullet
│   ├── maps.py          # Map data
│   ├── physics.py       # Collision
│   ├── utils.py         # Helpers
│   ├── weapon.py        # Weapon definitions
│   └── assets.py        # Asset path resolver
├── net/
│   ├── protocol.py      # Message serialization
│   ├── host.py          # Host networking
│   └── client.py        # Client networking
├── render.py            # All drawing
├── scenes/
│   ├── menu.py          # Main menu
│   ├── char_select.py   # Character picker
│   ├── map_select.py    # Map picker (host only)
│   ├── host_arena.py    # Host game loop
│   └── client_arena.py  # Client game loop
└── docs/
    └── adding-characters.md
```

## Architecture

**Host-authoritative.** The host runs the full simulation (movement, shooting, collision, scoring). Clients send only their inputs (WASD + mouse) and render the world state the host broadcasts. This means:

- No client-side cheating
- Simple to reason about
- Works great on LAN where latency is <5ms

**Scalable design.** Each system is isolated:
- `core/` — game logic (entities, physics, weapons, maps)
- `net/` — networking (protocol, host, client)
- `render.py` — all drawing (state dict in, pixels out)
- `scenes/` — UI flows (menu, character select, gameplay)

Adding a new feature usually means touching only one file.

## Troubleshooting

### Can't connect

- Make sure everyone is on the **same WiFi network**
- Windows may block the first run — click **Allow** when the firewall prompt appears
- If no prompt, manually allow `LANArena.exe` (or Python) through Windows Defender Firewall for **private networks**
- Discovery uses UDP port **5554** and gameplay uses **5555** — both must be allowed
- School/work WiFi may block UDP traffic between devices

### Game lags

This shouldn't happen on LAN. If it does:
- Check if someone is downloading/streaming on the same WiFi
- Try a different map (smaller = less data)

### Character shows initials instead of face

The PNG wasn't bundled into the `.exe`. Make sure you rebuilt with `--add-data "assets;assets"`.

## License

Do whatever you want. This is a vibes project for shooting your mates.
