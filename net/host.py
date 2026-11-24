import socket
import time
from net.protocol import encode

PORT = 5555
CLIENT_TIMEOUT = 10.0


class HostNet:
    """Host-side UDP socket. Non-blocking reads, broadcast state to all clients."""

    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("0.0.0.0", PORT))
        self.sock.setblocking(False)
        self.clients = {}   # pid -> (ip, port)
        self.inputs = {}    # pid -> latest input dict
        self.last_seen = {} # pid -> timestamp
        self.next_pid = 1
        self.seq = 0

    def pump(self):
        """Drain the socket buffer. Returns list of (data_bytes, addr)."""
        packets = []
        while True:
            try:
                data, addr = self.sock.recvfrom(8192)
                packets.append((data, addr))
            except BlockingIOError:
                break
        # Update last_seen for known clients
        for data, addr in packets:
            for pid, existing in self.clients.items():
                if existing == addr:
                    self.last_seen[pid] = time.time()
                    break
        return packets

    def add_client(self, addr):
        # Deduplicate same IP+port
        for pid, existing in self.clients.items():
            if existing == addr:
                self.last_seen[pid] = time.time()
                return pid
        pid = self.next_pid
        self.next_pid += 1
        self.clients[pid] = addr
        self.inputs[pid] = {"k": "", "m": [0, 0], "f": False}
        self.last_seen[pid] = time.time()
        return pid

    def pid_for_addr(self, addr):
        return next((pid for pid, existing in self.clients.items() if existing == addr), None)

    def remove_client(self, pid):
        if pid in self.clients:
            del self.clients[pid]
        if pid in self.inputs:
            del self.inputs[pid]
        if pid in self.last_seen:
            del self.last_seen[pid]

    def send(self, addr, msg):
        try:
            self.sock.sendto(encode(msg), addr)
        except Exception:
            pass

    def broadcast(self, msg):
        self.seq += 1
        msg["seq"] = self.seq
        raw = encode(msg)
        for addr in self.clients.values():
            try:
                self.sock.sendto(raw, addr)
            except Exception:
                pass
