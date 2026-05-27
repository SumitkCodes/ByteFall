"""Game modes define win conditions, scoring, and respawn rules.

HostArena creates a mode at startup and delegates all match-level decisions to it.
Adding a new mode = subclass GameMode, override the hooks you care about.
"""
from typing import Optional


class GameMode:
    """Base class for all game modes."""

    name: str = "Base Mode"
    time_limit: Optional[float] = None   # seconds, None = no limit
    score_limit: Optional[int] = None    # None = no limit

    def __init__(self):
        self.timer = 0.0
        self.running = True
        self.winner = None   # set to dict when match ends

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------
    def setup(self, host_arena):
        """Called once when the match starts."""
        if self.time_limit:
            self.timer = self.time_limit

    def update(self, dt: float, host_arena) -> Optional[dict]:
        """Called every frame. Return winner dict to end match, or None to keep going."""
        if not self.running:
            return self.winner

        if self.time_limit is not None:
            self.timer -= dt
            if self.timer <= 0:
                self.timer = 0
                return self._resolve_winner(host_arena)

        if self.score_limit is not None:
            for p in host_arena.players.values():
                if p.score >= self.score_limit:
                    return self._resolve_winner(host_arena)

        return None

    def _resolve_winner(self, host_arena) -> dict:
        """Determine winner(s) and end the match. Override per mode."""
        self.running = False
        # Default: highest score wins
        ranked = sorted(host_arena.players.values(), key=lambda p: p.score, reverse=True)
        self.winner = {
            "mode": self.name,
            "podium": [p.to_dict() for p in ranked[:3]],
            "all": [p.to_dict() for p in ranked],
        }
        return self.winner

    # ------------------------------------------------------------------
    # Hooks
    # ------------------------------------------------------------------
    def on_kill(self, killer, victim, host_arena):
        """Called when one player kills another."""
        if killer and victim:
            victim.last_killer_pid = killer.pid

    def on_death(self, player, host_arena) -> bool:
        """Return True if player should respawn, False if not."""
        return True

    def hud_text(self) -> str:
        """Extra HUD line (time, score limit, etc)."""
        if self.time_limit is not None:
            m = int(self.timer // 60)
            s = int(self.timer % 60)
            return f"Time: {m}:{s:02d}"
        return ""


class DeathmatchMode(GameMode):
    """Free-for-all deathmatch. Most kills/score wins."""

    name = "Deathmatch"
    time_limit = 180.0   # 3 minutes
    score_limit = None   # set to e.g. 1000 for score-cap mode

    def on_kill(self, killer, victim, host_arena):
        if killer:
            killer.kills += 1
            killer.score += 100
        victim.deaths += 1

    def on_death(self, player, host_arena) -> bool:
        return True   # always respawn


class LastManStandingMode(GameMode):
    """No respawns. Last player alive wins."""

    name = "Last Man Standing"
    time_limit = None
    score_limit = None

    def on_kill(self, killer, victim, host_arena):
        if killer:
            killer.kills += 1
            killer.score += 1
        victim.deaths += 1

    def on_death(self, player, host_arena) -> bool:
        return False   # no respawn

    def update(self, dt: float, host_arena) -> Optional[dict]:
        if not self.running:
            return self.winner

        alive = [p for p in host_arena.players.values() if p.alive]
        if len(alive) <= 1 and len(host_arena.players) > 1:
            return self._resolve_winner(host_arena)

        return None


# Registry for menus / settings
MODES = {
    "deathmatch": DeathmatchMode,
    "lms": LastManStandingMode,
}


def get_mode(mode_id: str) -> GameMode:
    cls = MODES.get(mode_id, DeathmatchMode)
    return cls()
