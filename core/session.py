MIN_PLAYERS = 1
MAX_PLAYERS = 4


def can_join(player_count: int) -> bool:
    return player_count < MAX_PLAYERS


def can_start(ready_by_player: dict) -> bool:
    return MIN_PLAYERS <= len(ready_by_player) <= MAX_PLAYERS and all(ready_by_player.values())
