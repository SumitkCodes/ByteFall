"""One Mac, four real UDP endpoints, and the authoritative arena simulation."""

import os
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from net.client import ClientNet
from net.protocol import decode
from scenes.host_arena import HostArena


class FourPlayerLoopbackTest(unittest.TestCase):
    def test_join_state_movement_chat_capacity_and_leave(self):
        pygame.init()
        self.addCleanup(pygame.quit)
        screen = pygame.display.set_mode((1280, 720))
        arena = HostArena(screen, pygame.time.Clock(), username="MacHost")
        self.addCleanup(arena.net.sock.close)
        self.addCleanup(arena.beacon.close)

        clients = [ClientNet("127.0.0.1") for _ in range(4)]
        for client in clients:
            self.addCleanup(client.sock.close)

        for index, client in enumerate(clients[:3], 1):
            client.join(("nova", "spectre", "sentinel")[index - 1], f"Player{index}", skin=index - 1)
        self._pump(arena)
        self.assertEqual(len(arena.players), 4)
        self.assertEqual([arena.players[pid].skin for pid in (1, 2, 3)], [0, 1, 2])
        assignments = [self._messages(client) for client in clients[:3]]
        self.assertEqual([next(msg["id"] for msg in batch if msg["t"] == "assign") for batch in assignments], [1, 2, 3])
        self.assertTrue(all(any(msg["t"] == "start" for msg in batch) for batch in assignments))

        before = arena.players[1].x
        clients[0].send({"t": "input", "i": 1, "k": "d", "m": [1000, 300], "f": False})
        self._pump(arena)
        arena.update(0.1)
        self.assertGreater(arena.players[1].x, before)

        clients[1].send({"t": "chat", "text": "hello from player 2"})
        self._pump(arena)
        arena.net.broadcast(arena._build_state())
        snapshots = [self._messages(client) for client in clients[:3]]
        self.assertTrue(all(any(msg["t"] == "state" and msg["chat"][-1]["text"] == "hello from player 2" for msg in batch) for batch in snapshots))
        self.assertTrue(all(any(msg["t"] == "state" and msg["p"]["3"]["sk"] == 2 for msg in batch) for batch in snapshots))

        shooter = arena.players[0]
        victim = arena.players[1]
        shooter.x, shooter.y = 400, 360
        victim.x, victim.y = 510, 360
        victim.spawn_timer = 0.0
        arena.net.inputs[1] = {"k": "", "m": [510, 360], "f": False}
        for _ in range(4):
            arena._fire_weapon(0, 0.0)
        arena.update(0.12)
        self.assertFalse(victim.alive)
        arena.net.broadcast(arena._build_state())
        self.assertTrue(any(msg["t"] == "state" and not msg["p"]["1"]["al"] for msg in self._messages(clients[0])))
        for _ in range(60):
            arena.update(0.05)
        self.assertTrue(victim.alive)
        arena.net.broadcast(arena._build_state())
        self.assertTrue(any(msg["t"] == "state" and msg["p"]["1"]["al"] for msg in self._messages(clients[0])))

        clients[3].join("warden", "Extra")
        self._pump(arena)
        self.assertEqual(len(arena.players), 4)
        self.assertTrue(any(msg["t"] == "reject" for msg in self._messages(clients[3])))

        clients[2].send({"t": "leave"})
        self._pump(arena)
        self.assertEqual(len(arena.players), 3)

    @staticmethod
    def _pump(arena):
        for _ in range(50):
            arena.handle_packets()
            time.sleep(0.005)

    @staticmethod
    def _messages(client):
        return [decode(data) for data in client.pump()]


if __name__ == "__main__":
    unittest.main()
