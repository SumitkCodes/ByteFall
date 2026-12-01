import json
import zlib


COMPRESS_THRESHOLD = 512


def encode(msg: dict) -> bytes:
    """Serialize a dict to compact JSON bytes; compress large payloads with zlib."""
    raw = json.dumps(msg, separators=(",", ":"), default=list).encode()
    # First byte is a format flag: 0 = plain JSON, 1 = zlib-compressed JSON.
    if len(raw) > COMPRESS_THRESHOLD:
        compressed = zlib.compress(raw, level=6)
        if len(compressed) < len(raw):
            return b"\x01" + compressed
    return b"\x00" + raw


def decode(data: bytes) -> dict:
    """Deserialize JSON bytes; decompress if zlib flag is present."""
    if data[:1] == b"\x01":
        raw = zlib.decompress(data[1:])
    else:
        raw = data[1:]
    return json.loads(raw.decode())


def build_state(players: dict, bullets: list, map_data=None) -> dict:
    """Build the host's player, bullet, and map snapshot for clients."""
    # Short keys keep each frequently sent UDP snapshot small.
    state = {
        "t": "state",
        "v": 2,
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
