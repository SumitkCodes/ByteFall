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
| **Local Multiplayer Test** | ✅ Done | `test_local.py` launches two offset windows for same-machine testing. |
| **Dedicated Server** | 🔲 Backlog | Headless host mode for always-on servers. |

## Phase 3: Combat Feel

These make shooting and getting shot feel satisfying and fair.

| Feature | Status | Notes |
|---------|--------|-------|
| **Spawn Protection** | 🔲 Planned | 2 seconds of invincibility on respawn. Character flashes white. Can't take damage or be knocked back. |
| **Hit Feedback** | 🔲 Planned | Three parts: <br>• **Victim:** brief red screen flash <br>• **Victim:** knockback push from bullet direction <br>• **Everyone:** floating `−25` damage number above hit player, floats up and fades over 0.5s |
| **Reload** | 🔲 Planned | Glock magazine (17 rounds). Reload key (`R`) or auto-reload when empty. 1.2s lockout with reload bar under player. Can't shoot while reloading. |
| **Dash** | 🔲 Planned | Press `Space` for a quick burst of speed in the current movement direction. 0.3s cooldown. Brief trail effect. Can't shoot during dash. |

## Phase 4: UI / UX Polish

Consistent visual language across all screens. Makes the game feel like a real product, not a prototype.

| Feature | Status | Notes |
|---------|--------|-------|
| **Main Menu Redesign** | ✅ Done | Floating character heads, cyan glow title, side-by-side HOST/JOIN buttons, LAN browser, drifting grid background. |
| **Character Select Redesign** | ✅ Done | Dark theme, centered card layout, colored borders per character, pulsing glow on selected, dynamic resizing. |
| **Map Select Redesign** | ✅ Done | Dark theme, mini map previews with spawn dots, hover glow, centered dynamic layout. |
| **Lobby Redesign** | ✅ Done | Dark theme, player cards with ready-state glow, "START GAME" / "READY" toggle, centered dynamic layout. |
| **Death Screen** | 🔲 Planned | When you die, brief overlay shows your killer's face and the weapon (Glock). Fade out during respawn countdown. |

## Phase 5: Juice & Polish

Visual and audio feedback that makes the game feel tight. (Not in current roadmap — add after Phase 4.)

| Feature | Status | Notes |
|---------|--------|-------|
| Muzzle flash | 🔲 Backlog | Bright flash at barrel on fire. |
| Gunshot sound | 🔲 Backlog | Placeholder WAV via Pygame mixer. |
| Shell casings | 🔲 Backlog | Tiny brass rectangles eject and fade. |
| Bullet tracers | 🔲 Backlog | Short line from barrel instead of dots. |
| Self-highlight ring | 🔲 Backlog | Subtle glow under your own character. |

## Phase 6: Content

New stuff to play with. (Not in current roadmap.)

| Feature | Status | Notes |
|---------|--------|-------|
| New weapons | 🔲 Backlog | SMG, Shotgun, Sniper — registry is ready. |
| Weapon pickups | 🔲 Backlog | Walk over colored squares on map to swap guns. |
| Health pickups | 🔲 Backlog | Green crosses at fixed map locations. |
| More maps | 🔲 Backlog | Add entry to `core/maps.py`. |
| Custom rules | 🔲 Backlog | Headshots only, low gravity, infinite ammo modes. |

---

## Legend

| Icon | Meaning |
|------|---------|
| 🔲 Planned | Next to build. |
| 🔄 In Progress / Partial | Partially done or actively being worked on. |
| ✅ Done | Shipped. |
| 🔲 Backlog | Good idea, not scheduled yet. |
