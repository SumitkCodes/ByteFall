import socket
import time
from net.protocol import encode

PORT = 5555
CLIENT_TIMEOUT = 10.0


class ClientNet:
    """Client-side UDP socket. Sends inputs to host, receives state snapshots."""

    def __init__(self, host_ip: str):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.host = (host_ip, PORT)
        self.my_pid = None
        self.last_state_time = None
        self.last_seq = 0

    def join(self, char_id: str = "sonny", name: str = "Player"):
        self.send({"t": "join", "ch": char_id, "n": name})

    def send(self, msg: dict):
        try:
            self.sock.sendto(encode(msg), self.host)
        except Exception:
            pass

    def pump(self):
        packets = []
        while True:
            try:
                data, _ = self.sock.recvfrom(4096)
                packets.append(data)
            except BlockingIOError:
                break
        # Track state timing
        for data in packets:
            try:
                msg = __import__("json").loads(data.decode())
                if msg.get("t") == "state":
                    self.last_state_time = time.time()
                    self.last_seq = msg.get("seq", self.last_seq)
            except Exception:
                pass
        return packets

    def is_timed_out(self):
        if self.last_state_time is None:
            return False
        return time.time() - self.last_state_time > CLIENT_TIMEOUT
