# Character Special Abilities

Each of the six LAN Arena characters has a unique ultimate ability that charges during the match and can be unleashed with a single key press. This doc covers the charge system, every ability in detail, and rough implementation notes.

---

## Ability System Overview

### Charge Mechanics

Abilities charge in two ways simultaneously:

| Source | Charge Gained |
|--------|---------------|
| **Passive** | ~8% per second just for being alive |
| **Dealing damage** | +15% of damage dealt as charge |
| **Kill** | +35% bonus on top of damage charge |

- **Max charge:** 100
- **Full charge time (passive only):** ~12.5 seconds
- **Full charge time (aggressive play):** ~5–7 seconds depending on accuracy

### Activation

- **Key:** `E` (or `Shift` if `E` conflicts)
- **UI indicator:** A thin ring around the player’s health bar fills clockwise with their character color. At 100% it pulses rapidly.
- **Queueing:** If you press `E` before 100%, nothing happens. No accidental waste.

### Balance Rule

Every ability is designed to be **fight-winning, not game-winning**. They should feel powerful and personal, but a player with good fundamentals can still outplay an ult.

---

## The Roster

### Sonny — "Lag Spike"

> Sonny built this game. He knows exactly where the server tick rate hurts most.

**Effect:** Slows every *other* player’s movement and fire rate by 50% for 3.5 seconds. Global — no aiming required.

- Enemies see a brief glitch/VHS-style chromatic aberration overlay during the effect.
- Sonny himself is unaffected.
- Great for escaping a 1v2, securing a kill on a fleeing player, or resetting a bad engagement.

**Type:** Global debuff  
**Counterplay:** Hold position and pre-aim corners — you can still shoot accurately while slowed.

---

### Bailey — "Mosh Pit"

> Bailey brings chaotic energy to every room. When she goes off, everyone gets thrown around.

**Effect:** After a 0.4s wind-up, Bailey releases a radial shockwave (radius ~300px). All enemies caught in it take 40 damage and are knocked back hard. If they hit a wall during the knockback, they take an extra 15 damage.

- Wind-up is visible: Bailey pulses white and a faint circle expands outward before the blast.
- Knockback ignores spawn protection.
- Great for breaking up grouped enemies or finishing low-HP players hiding behind cover.

**Type:** AOE burst + displacement  
**Counterplay:** Keep distance. The radius is large but the wind-up gives you time to back off.

---

### Jacob — "Ghost Mode"

> Jacob can disappear into a crowd. You never see him coming.

**Effect:** Jacob becomes invisible and gains +25% movement speed for 2.5 seconds. His first shot fired during or within 1 second after invisibility deals 3x damage (75 with the Glock = instant kill on anyone under 75 HP).

- Invisibility is *not* perfect: every 0.6s a faint distorted ripple appears at his location. Attentive players can track him.
- Shooting early breaks invisibility immediately but keeps the damage bonus.
- Great for flanking, assassinating a low-HP target, or escaping across open ground.

**Type:** Self-buff stealth + assassination  
**Counterplay:** Watch for ripples. Pre-fire common angles. Stick with a buddy.

---

### Isaak — "Rage Quit"

> Isaak doesn’t get mad. He gets even. Loudly.

**Effect:** Isaak explodes in a 360° fireball (radius ~250px) dealing 65 damage and applying extreme knockback to all enemies. Isaak himself does *not* take damage, but he is locked in place for 0.8s during the explosion animation.

- The explosion penetrates walls visually (screen shake + flash) but only damages enemies in line-of-sight.
- Knockback is roughly 2x stronger than normal bullet knockback.
- Great for punishing rushers, contesting a crowded point, or yeeting someone off their position.

**Type:** AOE nuke + displacement  
**Counterplay:** Stay spread out. If you hear the low-pitched charge sound, back up immediately.

---

### Taj — "Doomscroll"

> Taj sends reels. A lot of reels. Now the reels send *you*.

**Effect:** Taj enters an aiming state (time slows to 50% for everyone except Taj for 1.5 seconds). He draws a straight line across the map by moving his mouse. Upon confirmation (click), a massive vertical Instagram Reel "post" scrolls across the map along that line over 2 seconds. **Instant kill** on contact.

- The reel is roughly 120px wide (taller than a player) and travels edge-to-edge.
- During the aim phase, Taj is vulnerable but can see the exact path previewed as a faint line.
- The scrolling reel blocks bullets passing through it.
- Great for cutting off rotations, lane denial, or deleting a camping player.

**Type:** Line nuke / lane denial  
**Counterplay:** The 1.5s aim phase is telegraphed. Move perpendicular to the line the instant you see Taj glowing. The reel only moves in one direction — you can step behind it once it passes.

**Visual:** A tall vertical strip with Taj’s actual profile picture at the top and generic reel UI chrome. Scrolls downward (or horizontally depending on chosen axis). Plays a faint "swoosh" sound.

---

### Finn — "Do Not Disturb"

> Finn’s zen. Nothing gets through when he’s in the zone.

**Effect:** Finn summons a protective bubble (radius ~140px) around himself for 4 seconds. While inside:

- All incoming bullets are destroyed on contact with the bubble edge.
- Finn regenerates 5 HP per second.
- Finn can shoot outward through the bubble normally.
- Enemies *can* walk into the bubble, but they take 10 damage per second while inside it.

- Bubble fades with a sound cue 1 second before it expires.
- Great for clutch healing, holding a contested area, or surviving an enemy’s push.

**Type:** Defensive zone + self-heal  
**Counterplay:** Don’t waste ammo into the bubble — wait it out or walk inside and trade damage. It lasts 4 seconds; you have the numbers advantage if you commit together.

---

## Implementation Notes

### New Data Structures

```python
# core/entities.py — add to Player
charge: float = 0.0          # 0–100
ult_ready: bool = False
ult_active: bool = False
ult_timer: float = 0.0       # how long the effect has left
ult_data: dict = field(default_factory=dict)  # per-character state
```

```python
# core/abilities.py — ability definitions
@dataclass
class Ability:
    name: str
    charge_required: float = 100.0
    windup: float = 0.0
    duration: float = 0.0
    # hooks called by HostArena
    on_activate: Callable = None   # fire/aim/enter state
    on_tick: Callable = None       # per-frame during duration
    on_end: Callable = None        # cleanup
```

### Activation Flow

1. Player presses `E` → host receives `input` with `"u": true`
2. Host checks `charge >= 100` and `not ult_active`
3. Host calls `ability.on_activate(player, host_arena)`
4. If the ability has a wind-up or aim phase (Taj), the host sets `ult_active = True` and waits for the next input (mouse click) or auto-fires after wind-up
5. Once the effect resolves, `charge` resets to 0 and `ult_active = False`
6. State broadcast includes `charge` per player so the UI ring can render accurately

### Visuals

The renderer only needs three new primitives:
1. **Charge ring** around the player head — drawn in `render.py` as a partial arc using `pygame.draw.arc()`
2. **Ability VFX** — each ability spawns temporary visual entities (shockwave circle, bubble, scrolling reel strip, explosion flash) that live for the duration and are included in the state dict as `"fx": [...]`
3. **Screen effects** — chromatic aberration for Lag Spike, dark vignette for Ghost Mode ripples. These can be rendered client-side from state flags.

### Networking

- Charge is authoritative on the host and broadcast in the player dict
- Ability activation is sent as an input flag `"u": true`, validated server-side (charge check, cooldown check)
- Ability VFX positions/sizes are broadcast so all clients see the same thing

---

## Open Questions

1. **Should abilities charge faster in Deathmatch vs. Last Man Standing?** LMS games are shorter — maybe 12% passive instead of 8%.
2. **Should Taj’s reel scroll horizontally or vertically?** The description says "scrolls down," but in a top-down shooter a vertical scrolling post moving horizontally across the map might read clearer. Decide during implementation.
3. **Do abilities persist after death?** Suggested: charge persists but the active effect cancels on death (no post-mortem revenge kills).
4. **Should we add audio cues?** Absolutely. Every ability needs a distinct charge-up sound and execution sound. Add to Phase 5 (Juice) once the system is wired.

---

*This doc is a living design. Balance numbers will shift once we playtest. The important part is that each ability feels unmistakably like the person it belongs to.*
