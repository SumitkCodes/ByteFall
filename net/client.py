import socket
from net.protocol import encode

PORT = 5555


class ClientNet:
    """Client-side UDP socket. Sends inputs to host, receives state snapshots."""

    def __init__(self, host_ip: str):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.host = (host_ip, PORT)
        self.my_pid = None

    def join(self, char_id: str = "sonny"):
        self.send({"t": "join", "ch": char_id})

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
        return packets
