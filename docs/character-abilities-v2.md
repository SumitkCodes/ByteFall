# Character Special Abilities v2

*Actually based on the real people this time.*

Every ability charges to 100 via passive time (~8%/sec) + dealing damage (+15% of damage dealt) + kills (+35% bonus). Press `E` to activate when full.

---

## Sonny — "Reverse Shell"

> You built the game. You know where the inputs are routed.

**Type:** Skill-shot disruption

Sonny fires a fast-moving green "packet" projectile (thin, 900 px/s, 400px range). On hit:

- Victim's **WASD is inverted** for **2 seconds** (W=down, A=right, S=up, D=left)
- Their screen gets a brief **green terminal glitch overlay**
- Sonny can see their exact position **through walls** during the hack

**Counterplay:** The packet is thin and has limited range — sidestep it. The hack doesn't stop you from shooting; muscle memory just betrays you for 2s.

**Why this fits:** You're the tech/cybersec guy. Hacking someone's controls is funny, personal, and doesn't instakill them — it just makes them look stupid for 2 seconds while you line up a normal shot.

---

## Jacob — "Director's Cut"

> Jacob lives in Source Filmmaker and action movies. Time is a tool he controls.

**Type:** Self-buff / limited offensive window

For **2.5 seconds**, time slows to **60% for everyone except Jacob**. During this:

- Jacob moves and shoots at **normal speed**
- His bullets become bright **orange tracer rounds** that **pierce through one wall**
- He can only fire **4 shots** during the duration (ammo counter appears)
- Anyone he hits is **marked with a spotlight** for 3s (visible through walls to all players)

**Counterplay:** Jacob still has to aim. The slow-mo gives you more time to dodge. Hide behind double-thick walls or pre-fire his angles. The 4-shot limit means he can't spam.

**Why this fits:** SFM = frame-by-frame control. Movies = slow-mo action sequences. The wall-piercing tracers are "cinematic bullets that ignore physics." The spotlight is the director highlighting his target.

---

## Finn — "Open Bar"

> Finn works at a yacht club and enjoys a drink. Liquid courage has side effects.

**Type:** High-risk berserker buff

Finn chugs a drink and enters **liquid courage mode** for **3 seconds**:

- **+40% fire rate**
- **Takes 40% less damage**
- Bullets gain **+20° random spread** (drunken aim)
- Finn leaves a faint **spilled-drink trail** behind him (slippery visual)

After the 3s: **1-second hangover**. Finn can't shoot or move faster than 50% speed.

**Counterplay:** Bait out the ability, then run. Don't trade into him during the 3s — kite and let the hangover punish him. The spread means he's dangerous up close but whiffs at range.

**Why this fits:** Yacht club + drinking = "Open Bar." The hangover is the comedown. The spill trail is just funny.

---

## Isaak — "Chi Blast"

> Isaak meditates. Then he destroys you. The eBay packages were just training weights.

**Type:** Charged line nuke

Isaak **sits down in meditation pose** (immobile, can't shoot) and channels for **1.5 seconds**. A golden aura expands around him during wind-up.

After channel: he fires a **massive golden energy beam** in the direction he's facing:

- **~60px wide**, travels **edge-to-edge** across the map
- **Pierces through walls**
- Deals **75 damage** to the **first enemy hit**
- If it kills, it **continues through** them (pierce chain)

**Counterplay:** The 1.5s wind-up is **loud and telegraphed** — you see the glow and hear the hum. Isaak is **completely stationary** during channel. Sidestep perpendicular to the beam. It's a thin line, not a cone.

**Why this fits:** That meditation photo is literally a Dragon Ball charge pose. The beam is Kamehameha energy. The eBay joke is that his packages made him strong enough to unlock this power.

**Visual:** Isaak's actual face sprite flashes golden during channel. The beam is a bright yellow-white line with particle trail. His sprite could briefly swap to the meditation photo during wind-up.

---

## Bailey — "Red Pill Rage"

> Bailey goes to the gym and reads things online that make him angry. The overlap is dangerous.

**Type:** All-stats-up berserker (with a cost)

Bailey's screen gets a **red vignette**. For **3 seconds**:

- **+25% movement speed**
- **+20% damage per bullet**
- Bullets **pierce through one enemy** (hit two people in a line)
- Aim has a slight **wobble** (conspiracy paranoia shaking his hands)

After the 3s: **0.8s "realization" pause** — Bailey stops moving entirely as the truth sinks in.

**Counterplay:** Don't line up with teammates (pierce). Kite during the 3s — he's fast but his aim wobbles. Punish the 0.8s freeze at the end.

**Why this fits:** Gym bro = physical power. Conspiracy theorist = red pill / "connecting dots" = piercing shots that hit multiple targets. The freeze at the end is "he just realized something and had to sit with it." The wobble is "he's shaking with anger from what he just read."

---

## Taj — "Doomscroll"

> Taj sends reels. A lot of reels. Now the reels send *you*.

**Type:** Lane denial / line nuke

Taj enters **aim mode** for **1.5 seconds** (time slows to 50% for everyone *except* Taj). He draws a straight line across the map by moving his mouse.

On click (or auto-fire after 1.5s), a **giant vertical Instagram Reel** "post" scrolls across the map along that line over **2 seconds**:

- The reel is **~100px wide** (taller than a player)
- **Instant kill** on contact
- Blocks **all bullets** passing through it
- Travels edge-to-edge

**Counterplay:** The 1.5s aim phase is telegraphed — you see Taj glowing and a faint preview line. Move **perpendicular** to the line the instant you see it. Once the reel passes, you can walk behind it safely.

**Why this fits:** The reels are literally his personality. The post scrolling across the map is "you've been doomscrolled."

**Visual:** A tall vertical strip with Taj's actual profile picture at the top and generic reel UI chrome. Scrolls across the map. Faint "swoosh" sound.

---

## Balance Summary

| Character | Ability | Damage | Duration | Wind-up | Counterplay |
|-----------|---------|--------|----------|---------|-------------|
| **Sonny** | Reverse Shell | 0 | 2s hack | Instant (projectile) | Dodge the thin packet |
| **Jacob** | Director's Cut | Normal × 4 shots | 2.5s slow-mo | Instant | Hide behind double walls, dodge tracers |
| **Finn** | Open Bar | Normal | 3s buff | Instant | Kite, punish 1s hangover |
| **Isaak** | Chi Blast | 75 (pierce chain) | Instant beam | 1.5s channel | Sidestep — he's immobile |
| **Bailey** | Red Pill Rage | +20% × 3s | 3s buff | Instant | Don't line up, punish 0.8s freeze |
| **Taj** | Doomscroll | Instakill | 2s reel | 1.5s aim | Move perpendicular to preview line |

**Design principles:**
- **No unavoidable damage.** Every ability can be dodged, blocked, or outlasted.
- **Clear audio/visual tells.** Every ability has a distinct wind-up sound and glow.
- **No hard CC that removes control for long.** Sonny's 2s invert is the only CC, and you can still shoot.
- **Abilities complement playstyles, not replace them.** A bad player with an ult still loses to a good player without one.

---

## Open Questions

1. **Should Isaak's meditation photo appear during wind-up?** We could swap his sprite to the cross-legged PNG for the 1.5s channel. Hilarious and terrifying.
2. **Should abilities be disabled during spawn protection?** Yes — prevents spawn ult spam.
3. **Do charge rates differ per mode?** Deathmatch = 8%/s passive. Last Man Standing = 10%/s passive (shorter games).
4. **Should we add ability killfeed icons?** Eventually. For now, normal killfeed + ability name in parentheses.
5. **Taj's reel direction:** Vertical post scrolling **horizontally** across the map reads clearest in top-down. Confirm?

---

*These are meant to make everyone laugh when they see their own ability for the first time — and curse when someone else uses theirs well.*
