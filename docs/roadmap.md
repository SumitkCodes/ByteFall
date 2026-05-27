# LAN Arena Roadmap

This is the planned path from prototype to polished game. Items are ordered by dependency and impact — fundamentals first, wild features later.

## Phase 1: Game Loop

These make it feel like a real match instead of an endless sandbox.

| Feature | Status | Notes |
|---------|--------|-------|
| **Win Timer** | ✅ Done | Deathmatch mode: 3:00 countdown. Timer hits zero → match ends. |
| **Win Screen** | ✅ Done | Freeze gameplay. Show podium: 1st / 2nd / 3rd with character faces, final K/D, score. Buttons: *Play Again* / *Return to Menu*. |
| **Configurable Game Settings** | 🔄 Partial | Host picks map + character. Deathmatch and Last-Man-Standing modes exist. Need in-lobby settings UI. |
| **Death Screen** | 🔲 Planned | When you die, brief overlay shows your killer's face and the weapon (Glock). Fade out during respawn countdown. |

## Phase 2: Networking & Multiplayer

The game only works if people can actually connect and stay connected.

| Feature | Status | Notes |
|---------|--------|-------|
| **LAN Auto-Discovery** | ✅ Done | Host broadcasts beacons on UDP 5554. Clients click **SCAN LAN** to see a list of servers — no IP typing needed. Deduplicates across multiple network interfaces. |
| **Connection Timeouts** | ✅ Done | Host auto-removes clients silent for >10s. Client detects lost connection and returns to menu after 3s. |
| **State Broadcast Rate Limit** | ✅ Done | Host broadcasts at fixed 30 Hz instead of render frame rate. Cuts bandwidth in half. |
| **Fullscreen & Resize** | ✅ Done | F11 toggles fullscreen. Window is resizable in windowed mode. |
| **Local Multiplayer Test** | ✅ Done | `test_local.py` launches two offset windows for same-machine testing. Instant ability charge via `LANARENA_TEST` env var. |
| **Mid-Game Join** | ✅ Done | Late joiners get auto-assigned a PID + "start" message so they transition into the active match. 2s spawn protection + join notification popup for all players. |
| **Username System** | ✅ Done | Players enter a name on the main menu. Persists to `.username` file. Shown in lobby, in-game labels, scoreboard, and win podium. |
| **Dedicated Server** | 🔲 Backlog | Headless host mode for always-on servers. |

## Phase 3: Combat Feel

These make shooting and getting shot feel satisfying and fair.

| Feature | Status | Notes |
|---------|--------|-------|
| **Spawn Protection** | ✅ Done | 2s invincibility on mid-game join, 1.5s on respawn. Pulsing cyan ring. Bullets skip protected players. |
| **Hit Feedback** | ✅ Done | Three parts: **Victim** gets brief red screen flash + knockback push from bullet direction. **Everyone** sees floating `−25` damage number above hit player, floats up and fades over 0.5s. |
| **Gunshot Sound** | ✅ Done | Generated `assets/gunshot.wav` — white noise with rapid decay. Plays on every fire at 35% volume. |
| **Footstep Sound** | ✅ Done | Generated `assets/footstep.wav` — low thud. Plays every 0.32s while local player is moving. |
| **Wall Collision Fix** | ✅ Done | Minimum-penetration-depth resolver prevents teleporting to wall corners when sliding. |
| **Reload** | 🔲 Planned | Glock magazine (17 rounds). Reload key (`R`) or auto-reload when empty. 1.2s lockout with reload bar under player. Can't shoot while reloading. |
| **Dash** | 🔲 Planned | Press `Space` for a quick burst of speed in the current movement direction. 0.3s cooldown. Brief trail effect. Can't shoot during dash. |
| **Muzzle Flash** | 🔲 Backlog | Bright flash at barrel on fire. |
| **Shell Casings** | 🔲 Backlog | Tiny brass rectangles eject and fade. |
| **Bullet Tracers** | 🔲 Backlog | Short line from barrel instead of dots. |

## Phase 4: Character Abilities

Every character has a unique ultimate that charges via passive time + dealing damage + kills. Press `E` at 100%.

| Character | Ability | Status | Notes |
|-----------|---------|--------|-------|
| **Sonny** | Reverse Shell | ✅ Done | Hack nearest enemy's controls (inverted WASD) for **4.0s**. Green circuit-line VFX + glitch burst on victim. |
| **Bailey** | Truth Nuke | ✅ Done | Arcing bomb (350px range, 0.6s flight) with **aiming reticle preview** that explodes for 60 dmg + heavy knockback in 150px radius. **"TRUTH NUKE"** meme text flashes on every screen on impact. Deltarune explosion sound. |
| **Jacob** | Director's Cut | ✅ Done | **B&W film overlay** + **10 bouncing popcorn bullets** (2 wall bounces each). Live **trajectory guide** shows ricochet path. Lasts until all shots fired. Popcorn kernel sprites + crumb trails. |
| **Isaak** | Chi Blast | ✅ Done | 1.5s meditation windup (sprite swaps to huge 96px meditation photo, levitation bob) → fires a piercing 75-dmg beam across the map. Hadouken sound effect. Screen shake. |
| **Taj** | Doomscroll | ✅ Done | 1.5s aim with preview line → fires a giant Instagram reel strip (120px wide) that travels the map. Cycles through 5 real reels. 60 dmg + knockback, hit-once per player. |
| **Finn** | Cheeky Dinghy | ✅ Done | Summon an **inflatable speedboat** for 4s. **1.8× movement speed**, can't shoot. Ram enemies for **35 dmg + heavy knockback**. Wake foam particles trail behind. Boat drawn around player sprite. |

## Phase 5: UI / UX Polish

Consistent visual language across all screens. Makes the game feel like a real product, not a prototype.

| Feature | Status | Notes |
|---------|--------|-------|
| **Main Menu Redesign** | ✅ Done | Floating character heads, cyan glow title, side-by-side HOST/JOIN buttons, LAN browser, drifting grid background, **username input field** with persistence. |
| **Character Select Redesign** | ✅ Done | Dark theme, centered card layout, colored borders per character, pulsing glow on selected, dynamic resizing, ability descriptions. |
| **Map Select Redesign** | ✅ Done | Dark theme, mini map previews with spawn dots, hover glow, centered dynamic layout. |
| **Lobby Redesign** | ✅ Done | Dark theme, player cards with ready-state glow, "START GAME" / "READY" toggle, centered dynamic layout, **usernames shown**. |
| **Glock Above Charge Ring** | ✅ Done | Weapon sprite now renders on top of the ability charging arc so it's fully visible. |
| **Death Screen** | 🔲 Planned | When you die, brief overlay shows your killer's face and the weapon (Glock). Fade out during respawn countdown. |
| **Self-Highlight Ring** | 🔲 Backlog | Subtle glow under your own character so you never lose yourself in a team fight. |

## Phase 6: Content

New stuff to play with.

| Feature | Status | Notes |
|---------|--------|-------|
| **New Weapons** | 🔲 Backlog | SMG, Shotgun, Sniper — registry in `core/weapon.py` is ready for easy addition. |
| **Weapon Pickups** | 🔲 Backlog | Walk over colored squares on map to swap guns. |
| **Health Pickups** | 🔲 Backlog | Green crosses at fixed map locations. |
| **More Maps** | 🔲 Backlog | Add entry to `core/maps.py`. 3 maps currently: Warehouse, Crossroads, The Arena. |
| **Custom Rules** | 🔲 Backlog | Headshots only, low gravity, infinite ammo modes. |

---

## Legend

| Icon | Meaning |
|------|--------|
| 🔲 Planned | Next to build. |
| 🔄 In Progress / Partial | Partially done or actively being worked on. |
| ✅ Done | Shipped. |
| 🔲 Backlog | Good idea, not scheduled yet. |
