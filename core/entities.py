import pygame
import math
from config import PLAYER_SIZE, PLAYER_HP


class Player:
    """Scalable player entity. Serializes to/from dict for network sync."""

    __slots__ = (
        "pid", "x", "y", "angle", "hp", "max_hp", "color", "char_id",
        "cooldown", "alive", "respawn_timer", "weapon_id",
        "score", "kills", "deaths",
    )

    def __init__(self, pid: int, x: float, y: float, color: tuple, char_id: str = "mate1"):
        self.pid = pid
        self.x = float(x)
        self.y = float(y)
        self.angle = 0.0
        self.hp = float(PLAYER_HP)
        self.max_hp = float(PLAYER_HP)
        self.color = color
        self.char_id = char_id
        self.cooldown = 0.0
        self.alive = True
        self.respawn_timer = 0.0
        self.weapon_id = "glock"
        self.score = 0
        self.kills = 0
        self.deaths = 0

    def rect(self) -> pygame.Rect:
        r = PLAYER_SIZE // 2
        return pygame.Rect(self.x - r, self.y - r, PLAYER_SIZE, PLAYER_SIZE)

    def to_dict(self) -> dict:
        return {
            "pid": self.pid,
            "x": self.x,
            "y": self.y,
            "a": self.angle,
            "hp": self.hp,
            "c": list(self.color),
            "ch": self.char_id,
            "al": self.alive,
            "rt": self.respawn_timer,
            "w": self.weapon_id,
            "sc": self.score,
            "k": self.kills,
            "d": self.deaths,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Player":
        p = cls(
            pid=data["pid"],
            x=data["x"],
            y=data["y"],
            color=tuple(data["c"]),
            char_id=data.get("ch", "mate1"),
        )
        p.angle = data["a"]
        p.hp = data["hp"]
        p.alive = data["al"]
        p.respawn_timer = data.get("rt", 0.0)
        p.weapon_id = data.get("w", "glock")
        p.score = data.get("sc", 0)
        p.kills = data.get("k", 0)
        p.deaths = data.get("d", 0)
        return p


class Bullet:
    """Projectile entity. Host simulates fully; client renders from dict."""

    __slots__ = (
        "bid", "x", "y", "vx", "vy", "owner",
        "damage", "life", "radius", "color", "pierce",
    )

    def __init__(self, bid: int, x: float, y: float, angle: float, owner: int, weapon):
        self.bid = bid
        self.x = float(x)
        self.y = float(y)
        self.owner = owner
        self.damage = weapon.damage
        self.life = weapon.bullet_life
        self.radius = weapon.bullet_radius
        self.color = weapon.bullet_color
        self.pierce = weapon.pierce
        speed = weapon.bullet_speed
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed

    def update(self, dt: float):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def to_dict(self) -> dict:
        return {
            "bid": self.bid,
            "x": self.x,
            "y": self.y,
            "c": list(self.color),
            "r": self.radius,
        }

    @classmethod
    def from_dict(cls, data: dict):
        b = cls.__new__(cls)
        b.bid = data["bid"]
        b.x = data["x"]
        b.y = data["y"]
        b.color = tuple(data.get("c", (255, 255, 50)))
        b.radius = data.get("r", 4)
        return b
