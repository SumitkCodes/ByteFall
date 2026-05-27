# LAN Arena Roadmap

This is the planned path from prototype to polished game. Items are ordered by dependency and impact — fundamentals first, wild features later.

## Phase 1: Game Loop

These make it feel like a real match instead of an endless sandbox.

| Feature | Status | Notes |
|---------|--------|-------|
| **Win Timer** | 🔲 Planned | Configurable match length (default 3:00). Visible countdown on HUD. Timer hits zero → match ends. |
| **Configurable Game Settings** | 🔲 Planned | Host sets timer, score limit, friendly fire toggle, max players before starting the match. |
| **Win Screen** | 🔲 Planned | Freeze gameplay. Show podium: 1st / 2nd / 3rd with character faces, final K/D, score. Buttons: *Play Again* / *Return to Menu*. |
| **Death Screen** | 🔲 Planned | When you die, brief overlay shows your killer's face and the weapon (Glock). Fade out during respawn countdown. |

## Phase 2: Combat Feel

These make shooting and getting shot feel satisfying and fair.

| Feature | Status | Notes |
|---------|--------|-------|
| **Spawn Protection** | 🔲 Planned | 2 seconds of invincibility on respawn. Character flashes white. Can't take damage or be knocked back. |
| **Hit Feedback** | 🔲 Planned | Three parts: <br>• **Victim:** brief red screen flash <br>• **Victim:** knockback push from bullet direction <br>• **Everyone:** floating `−25` damage number above hit player, floats up and fades over 0.5s |
| **Reload** | 🔲 Planned | Glock magazine (17 rounds). Reload key (`R`) or auto-reload when empty. 1.2s lockout with reload bar under player. Can't shoot while reloading. |
| **Dash** | 🔲 Planned | Press `Space` for a quick burst of speed in the current movement direction. 0.3s cooldown. Brief trail effect. Can't shoot during dash. |

## Phase 3: Juice & Polish

Visual and audio feedback that makes the game feel tight. (Not in current roadmap — add after Phase 2.)

| Feature | Status | Notes |
|---------|--------|-------|
| Muzzle flash | 🔲 Backlog | Bright flash at barrel on fire. |
| Gunshot sound | 🔲 Backlog | Placeholder WAV via Pygame mixer. |
| Shell casings | 🔲 Backlog | Tiny brass rectangles eject and fade. |
| Bullet tracers | 🔲 Backlog | Short line from barrel instead of dots. |
| Self-highlight ring | 🔲 Backlog | Subtle glow under your own character. |

## Phase 4: Content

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
| 🔄 In Progress | Currently being worked on. |
| ✅ Done | Shipped. |
| 🔲 Backlog | Good idea, not scheduled yet. |
