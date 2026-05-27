import socket
from net.protocol import encode

PORT = 5555


class HostNet:
    """Host-side UDP socket. Non-blocking reads, broadcast state to all clients."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", PORT))
        self.sock.setblocking(False)
        self.clients = {}   # pid -> (ip, port)
        self.inputs = {}    # pid -> latest input dict
        self.next_pid = 1

    def pump(self):
        """Drain the socket buffer. Returns list of (data_bytes, addr)."""
        packets = []
        while True:
            try:
                data, addr = self.sock.recvfrom(2048)
                packets.append((data, addr))
            except BlockingIOError:
                break
        return packets

    def add_client(self, addr):
        # Deduplicate same IP+port
        for pid, existing in self.clients.items():
            if existing == addr:
                return pid
        pid = self.next_pid
        self.next_pid += 1
        self.clients[pid] = addr
        self.inputs[pid] = {"k": "", "m": [0, 0], "f": False}
        return pid

    def send(self, addr, msg):
        try:
            self.sock.sendto(encode(msg), addr)
        except Exception:
            pass

    def broadcast(self, msg):
        raw = encode(msg)
        for addr in self.clients.values():
            try:
                self.sock.sendto(raw, addr)
            except Exception:
                pass
