from dataclasses import dataclass
from typing import Dict


@dataclass
class Weapon:
    name: str
    cooldown: float      # seconds between shots
    damage: float
    bullet_speed: float  # px/sec
    bullet_life: float   # seconds before despawning
    spread: float = 0.0  # degrees of random inaccuracy (0 = perfect)
    pellets: int = 1     # 1 for single projectile, >1 for shotgun style
    pierce: bool = False # if True, bullet passes through players
    # Visual
    bullet_radius: int = 4
    bullet_color: tuple = (255, 255, 50)
    sprite: str = ""     # asset filename, e.g. "glock.png"


# Registry — only the Glock for now
WEAPONS: Dict[str, Weapon] = {
    "glock": Weapon(
        name="Glock",
        cooldown=0.18,
        damage=25,
        bullet_speed=720,
        bullet_life=2.0,
        sprite="glock.png",
    ),
}
