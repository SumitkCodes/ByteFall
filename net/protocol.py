import json


def encode(msg: dict) -> bytes:
    """Serialize a dict to compact JSON bytes."""
    return json.dumps(msg, separators=(",", ":")).encode()


def decode(data: bytes) -> dict:
    """Deserialize JSON bytes to dict."""
    return json.loads(data.decode())


def build_state(players: dict, bullets: list, map_data=None) -> dict:
    """Build the authoritative state snapshot sent every frame."""
    state = {
        "t": "state",
        "v": 1,
        "p": {str(pid): p.to_dict() for pid, p in players.items()},
        "b": [b.to_dict() for b in bullets],
    }
    if map_data:
        state["map"] = {
            "id": map_data.get("id", ""),
            "name": map_data.get("name", ""),
            "walls": map_data.get("walls", []),
        }
    return state
