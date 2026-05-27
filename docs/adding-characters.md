# Adding a New Character

This guide explains how to add a new playable character to LAN Arena. Each character uses a transparent PNG of their face as their in-game sprite.

## Quick Steps

1. **Get a head PNG** — transparent background, face visible.
2. **Drop it in `assets/heads/`** — name it lowercase, e.g. `liam.png`.
3. **Register it in `core/characters.py`** — one line.
4. **Rebuild the `.exe`** — run `build.bat`.

That's it. No code changes anywhere else.

---

## Step 1: Get the Image

Requirements:
- **PNG format**
- **Transparent background** (no black/white box around the head)
- **Face is recognizable** — the game crops it to a circle, so make sure the face fills most of the frame
- **Reasonable resolution** — anything from 300x300 to 1000x1000 works; the game auto-scales to 512px max

Tips for a good cutout:
- Use remove.bg, Photoshop, or any background remover
- The more the face fills the image, the bigger it'll appear in-game
- Avoid images with huge empty space above/below the head — it'll shrink the face when cropped

---

## Step 2: Drop the File

Copy the PNG into:

```
assets/heads/
```

Name it lowercase with no spaces, e.g.:
- `liam.png` ✅
- `Liam Head.png` ❌ (spaces and caps will break things)

---

## Step 3: Register in `core/characters.py`

Open `core/characters.py` and add one line to the `CHARACTERS` dict.

Example — adding "Liam":

```python
CHARACTERS: Dict[str, Character] = {
    "sonny":  Character("sonny",  "Sonny",  (0, 255, 255),   "heads/sonny.png",  "SN"),
    "bailey": Character("bailey", "Bailey", (255, 0, 128),   "heads/bailey.png", "BL"),
    "jacob":  Character("jacob",  "Jacob",  (50, 255, 50),   "heads/jacob.png",  "JC"),
    "isaak":  Character("isaak",  "Isaak",  (255, 200, 0),   "heads/isaak.png",  "IS"),
    "taj":    Character("taj",    "Taj",    (255, 80, 80),    "heads/taj.png",    "TJ"),
    "finn":   Character("finn",   "Finn",   (180, 100, 255), "heads/finn.png",   "FN"),
    "liam":   Character("liam",   "Liam",   (255, 120, 0),   "heads/liam.png",   "LM"),  # <-- NEW
}
```

The `Character` constructor takes:
| Arg | Meaning | Example |
|-----|---------|---------|
| `id` | Internal key (lowercase, no spaces) | `"liam"` |
| `name` | Display name in menus | `"Liam"` |
| `color` | Player color (R, G, B) — used for health bars and fallback circle | `(255, 120, 0)` |
| `sprite_file` | Path relative to `assets/` | `"heads/liam.png"` |
| `initials` | 2-letter fallback if image is missing | `"LM"` |

**Pick a unique color** so players can tell each other apart at a glance.

---

## Step 4: Rebuild

### Option A: One-click (Windows)

Double-click `build.bat` in the project folder. The new `.exe` appears in `dist/LANArena.exe`.

### Option B: Command line

```bash
.venv\Scripts\pyinstaller --onefile --windowed main.py --name LANArena --add-data "assets;assets"
```

The `assets;assets` part tells PyInstaller to bundle everything in the `assets/` folder (including your new head) into the `.exe`.

---

## Troubleshooting

### Character shows a colored circle with initials instead of the face

The image file wasn't found. Check:
- File is actually in `assets/heads/liam.png`
- `sprite_file` in `core/characters.py` matches exactly: `"heads/liam.png"`
- You rebuilt the `.exe` after adding the file

### Face is too small in-game

The original image had too much empty space around the head. The game auto-crops to content, but if the head is tiny in the original, it'll stay tiny.

Fix: Re-cut the image so the face fills more of the frame, then replace the PNG and rebuild.

### .exe didn't include the new image

You probably forgot `--add-data "assets;assets"` in the build command, or the `.exe` was running when you tried to rebuild (Windows locks the file). Close the game and rebuild.

---

## Example: Full Add from Scratch

Let's say your mate Liam sends you `liam_head.png`.

```bash
# 1. Copy to assets
 copy "C:\Users\You\Downloads\liam_head.png" assets\heads\liam.png

# 2. Edit core/characters.py (add the liam line)

# 3. Build
 .venv\Scripts\pyinstaller --onefile --windowed main.py --name LANArena --add-data "assets;assets"

# 4. Done — dist/LANArena.exe has Liam in the character select
```

That's the entire process. The architecture handles the rest automatically.
