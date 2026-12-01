import socket
import time
import uuid
import zlib
from net.protocol import encode, decode
from core.utils import get_ip

BROADCAST_PORT = 5554  # Game discovery only; gameplay uses UDP 5555.
BEACON_INTERVAL = 1.0
HOST_TIMEOUT = 5.0


def _host_id() -> str:
    """Unique ID for this host process across network interfaces."""
    return str(uuid.uuid4())[:8]


class DiscoveryBeacon:
    """Host-side LAN discovery. Call tick() every frame."""

    def __init__(self, port: int = 5555, game_name: str = "BYTEFALL"):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.port = port
        self.game_name = game_name
        self.host_id = _host_id()
        self._extra = {}
        self._last_send = 0.0

    def set_extra(self, **kwargs):
        self._extra = kwargs

    def _broadcast_addrs(self):
        # Try global broadcast and the selected LAN adapter's subnet broadcast.
        addrs = ["255.255.255.255"]
        ip = get_ip()
        if ip and ip != "127.0.0.1":
            parts = ip.split(".")
            if len(parts) == 4:
                addrs.append(f"{parts[0]}.{parts[1]}.{parts[2]}.255")
        return addrs

    def tick(self):
        # One small announcement per second lets Join scan find this host.
        now = time.time()
        if now - self._last_send < BEACON_INTERVAL:
            return
        msg = {
            "t": "host",
            "hid": self.host_id,
            "name": self.game_name,
            "port": self.port,
            **self._extra,
        }
        raw = encode(msg)
        for addr in self._broadcast_addrs():
            try:
                self.sock.sendto(raw, (addr, BROADCAST_PORT))
            except Exception:
                pass
        self._last_send = now

    def close(self):
        self.sock.close()


class DiscoveryListener:
    """Client-side LAN discovery. Call pump() every frame."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except (AttributeError, OSError):
            pass
        self.sock.bind(("0.0.0.0", BROADCAST_PORT))
        self.sock.setblocking(False)
        self.hosts = {}  # hid -> info dict (deduplicated)

    def pump(self):
        now = time.time()
        while True:
            try:
                data, addr = self.sock.recvfrom(1024)
                try:
                    msg = decode(data)
                except (ValueError, zlib.error):
                    continue
                if not isinstance(msg, dict):
                    continue
                if msg.get("t") == "host":
                    # The packet's source IP is the address clients join.
                    hid = msg.get("hid", addr[0])
                    if not isinstance(hid, str):
                        continue
                    self.hosts[hid] = {
                        "ip": addr[0],
                        "name": msg.get("name", "Unknown"),
                        "port": msg.get("port", 5555),
                        "last_seen": now,
                        **{k: v for k, v in msg.items()
                           if k not in ("t", "hid", "name", "port")},
                    }
            except BlockingIOError:
                break
        # Remove hosts that have stopped announcing for five seconds.
        stale = [hid for hid, info in self.hosts.items()
                 if now - info["last_seen"] > HOST_TIMEOUT]
        for hid in stale:
            del self.hosts[hid]

    def close(self):
        self.sock.close()
