import socket
import time
from net.protocol import encode, decode

PORT = 5555
CLIENT_TIMEOUT = 10.0


class ClientNet:
    """Client UDP endpoint: sends controls to the host and receives game state."""

    def __init__(self, host_ip: str):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.host = (socket.gethostbyname(host_ip), PORT)
        self.my_pid = None
        self.last_state_time = None
        self.connected_at = time.time()
        self.last_seq = 0

    def join(self, char_id: str = "vector", name: str = "Player", skin: int = 0):
        # The host replies with an assigned player ID and a start message.
        self.send({"t": "join", "ch": char_id, "n": name, "sk": skin})

    def send(self, msg: dict):
        try:
            self.sock.sendto(encode(msg), self.host)
        except Exception:
            pass

    def pump(self):
        packets = []
        while True:
            try:
                data, addr = self.sock.recvfrom(8192)
                # Ignore datagrams from any machine other than the selected host.
                if addr != self.host:
                    continue
                try:
                    msg = decode(data)
                except Exception:
                    continue
                if msg.get("t") == "state":
                    # Old UDP snapshots must not move the world backward on screen.
                    seq = msg.get("seq", 0)
                    if seq <= self.last_seq:
                        continue
                    self.last_state_time = time.time()
                    self.last_seq = seq
                packets.append(data)
            except BlockingIOError:
                break
        return packets

    def is_timed_out(self):
        # No fresh snapshot for 10 seconds means the host is unreachable.
        reference = self.last_state_time or self.connected_at
        return time.time() - reference > CLIENT_TIMEOUT
