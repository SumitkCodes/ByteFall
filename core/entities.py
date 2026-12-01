import pygame
import math
from config import PLAYER_SIZE, PLAYER_HP
from core.weapon import WEAPONS


class Player:
    """Scalable player entity. Serializes to/from dict for network sync."""

    __slots__ = (
        "pid", "x", "y", "angle", "hp", "max_hp", "color", "char_id", "skin",
        "cooldown", "alive", "respawn_timer", "weapon_id",
        "score", "kills", "deaths",
        "kb_x", "kb_y",
        "charge", "ult_active", "ult_timer", "ult_data",
        "inverted", "invert_timer",
        "aim_inverted",
        "marked", "mark_timer",
        "ability_id",
        "ult_sprite",  # for Sentinel meditation swap
        "spawn_timer",  # spawn protection timer
        "name",
        # Reload
        "ammo", "reloading", "reload_timer",
        # Dash
        "dash_cooldown", "dash_held", "ability_held", "speed_boost_timer",
        # Death screen
        "last_killer_pid",
    )

    def __init__(self, pid: int, x: float, y: float, color: tuple, char_id: str = "mate1", skin: int = 0):
        self.pid = pid
        self.x = float(x)
        self.y = float(y)
        self.angle = 0.0
        self.hp = float(PLAYER_HP)
        self.max_hp = float(PLAYER_HP)
        self.color = color
        self.char_id = char_id
        try:
            self.skin = max(0, min(2, int(skin)))
        except (TypeError, ValueError, OverflowError):
            self.skin = 0
        self.cooldown = 0.0
        self.alive = True
        self.respawn_timer = 0.0
        self.weapon_id = "glock"
        self.score = 0
        self.kills = 0
        self.deaths = 0
        self.kb_x = 0.0
        self.kb_y = 0.0
        self.charge = 0.0
        self.ult_active = False
        self.ult_timer = 0.0
        self.ult_data = {}
        self.inverted = False
        self.invert_timer = 0.0
        self.aim_inverted = False
        self.marked = False
        self.mark_timer = 0.0
        self.ability_id = ""
        self.ult_sprite = False
        self.spawn_timer = 0.0
        self.name = "Player"
        self.ammo = WEAPONS[self.weapon_id].max_ammo
        self.reloading = False
        self.reload_timer = 0.0
        self.dash_cooldown = 0.0
        self.dash_held = False
        self.ability_held = False
        self.speed_boost_timer = 0.0
        self.last_killer_pid = -1

    def rect(self) -> pygame.Rect:
        r = PLAYER_SIZE // 2
        return pygame.Rect(self.x - r, self.y - r, PLAYER_SIZE, PLAYER_SIZE)

    def to_dict(self) -> dict:
        # Public player state serialized into each host snapshot.
        return {
            "pid": self.pid,
            "x": self.x,
            "y": self.y,
            "a": self.angle,
            "hp": self.hp,
            "c": list(self.color),
            "ch": self.char_id,
            "sk": self.skin,
            "al": self.alive,
            "rt": self.respawn_timer,
            "w": self.weapon_id,
            "sc": self.score,
            "k": self.kills,
            "d": self.deaths,
            "kb": [self.kb_x, self.kb_y],
            "chrg": round(self.charge, 1),
            "ua": self.ult_active,
            "ud": self.ult_data,
            "inv": self.inverted,
            "ai": self.aim_inverted,
            "mk": self.marked,
            "ab": self.ability_id,
            "us": self.ult_sprite,
            "sp": round(self.spawn_timer, 2),
            "n": self.name,
            "ammo": self.ammo,
            "rl": self.reloading,
            "rlt": round(self.reload_timer, 2),
            "dc": round(self.dash_cooldown, 2),
            "boost": round(self.speed_boost_timer, 2),
            "lk": self.last_killer_pid,
            "rprog": round(1.0 - self.reload_timer / WEAPONS.get(self.weapon_id, WEAPONS["glock"]).reload_time, 2) if self.reloading else 0.0,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Player":
        p = cls(
            pid=data["pid"],
            x=data["x"],
            y=data["y"],
            color=tuple(data["c"]),
            char_id=data.get("ch", "mate1"),
            skin=data.get("sk", 0),
        )
        p.angle = data["a"]
        p.hp = data["hp"]
        p.alive = data["al"]
        p.respawn_timer = data.get("rt", 0.0)
        p.weapon_id = data.get("w", "glock")
        p.score = data.get("sc", 0)
        p.kills = data.get("k", 0)
        p.deaths = data.get("d", 0)
        kb = data.get("kb", [0.0, 0.0])
        p.kb_x = kb[0]
        p.kb_y = kb[1]
        p.charge = data.get("chrg", 0.0)
        p.ult_active = data.get("ua", False)
        p.ult_data = data.get("ud", {})
        p.inverted = data.get("inv", False)
        p.aim_inverted = data.get("ai", False)
        p.marked = data.get("mk", False)
        p.ability_id = data.get("ab", "")
        p.ult_sprite = data.get("us", False)
        p.spawn_timer = data.get("sp", 0.0)
        p.name = data.get("n", "Player")
        p.ammo = data.get("ammo", 0)
        p.reloading = data.get("rl", False)
        p.reload_timer = data.get("rlt", 0.0)
        p.dash_cooldown = data.get("dc", 0.0)
        p.speed_boost_timer = data.get("boost", 0.0)
        p.last_killer_pid = data.get("lk", -1)
        return p


class Bullet:
    """Projectile entity. Host simulates fully; client renders from dict."""

    __slots__ = (
        "bid", "x", "y", "vx", "vy", "owner",
        "damage", "life", "radius", "color", "pierce",
        "pierce_walls", "pierce_players",
        "max_bounces", "bounces", "trail",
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
        self.pierce_walls = False
        self.pierce_players = False
        self.max_bounces = 0
        self.bounces = 0
        self.trail = False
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
            "vx": self.vx,
            "vy": self.vy,
            "c": list(self.color),
            "r": self.radius,
            "max_bounces": getattr(self, "max_bounces", 0),
            "bounces": getattr(self, "bounces", 0),
        }

    @classmethod
    def from_dict(cls, data: dict):
        b = cls.__new__(cls)
        b.bid = data["bid"]
        b.x = data["x"]
        b.y = data["y"]
        b.vx = data.get("vx", 0)
        b.vy = data.get("vy", 0)
        b.color = tuple(data.get("c", (255, 255, 50)))
        b.radius = data.get("r", 4)
        b.max_bounces = data.get("max_bounces", 0)
        b.bounces = data.get("bounces", 0)
        return b
