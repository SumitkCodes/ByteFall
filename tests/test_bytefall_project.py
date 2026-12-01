import unittest
import time
import tempfile
from pathlib import Path
from unittest.mock import patch

from core.characters import character_list


ROOT = Path(__file__).resolve().parents[1]


class _FakeSocket:
    def close(self):
        pass


class _FakeHostNet:
    def __init__(self):
        self.sock = _FakeSocket()
        self.inputs = {}
        self.last_seen = {}
        self.clients = {}
        self.sent = []
        self.queued = []
        self.next_pid = 1

    def pump(self):
        packets, self.queued = self.queued, []
        return packets

    def broadcast(self, message):
        self.sent.append(message)

    def send(self, addr, message):
        self.sent.append((addr, message))

    def add_client(self, addr):
        existing = self.pid_for_addr(addr)
        if existing is not None:
            return existing
        pid = self.next_pid
        self.next_pid += 1
        self.clients[pid] = addr
        self.inputs[pid] = {}
        self.last_seen[pid] = time.time()
        return pid

    def remove_client(self, pid):
        self.inputs.pop(pid, None)
        self.last_seen.pop(pid, None)
        self.clients.pop(pid, None)

    def pid_for_addr(self, addr):
        return next((pid for pid, existing in self.clients.items() if existing == addr), None)


class _FakeBeacon:
    def __init__(self, **_kwargs):
        self.extra = {}

    def set_extra(self, **kwargs):
        self.extra = kwargs

    def tick(self):
        pass

    def close(self):
        pass


class _FakeClientNet:
    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)

    def pump(self):
        return []

    def is_timed_out(self):
        return False


class _QueuedSocket:
    def __init__(self, packets):
        self.packets = list(packets)

    def setblocking(self, _value):
        pass

    def sendto(self, _data, _addr):
        pass

    def recvfrom(self, _size):
        if not self.packets:
            raise BlockingIOError
        return self.packets.pop(0)

    def close(self):
        pass


class BytefallProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import pygame

        pygame.init()
        pygame.display.set_mode((1280, 720))

    @classmethod
    def tearDownClass(cls):
        import pygame

        pygame.quit()

    def test_operator_roster_is_bytefall_branded(self):
        operators = character_list()
        self.assertEqual(
            [operator.id for operator in operators],
            ["vector", "nova", "spectre", "sentinel", "cipher", "warden"],
        )
        self.assertEqual(
            [operator.name for operator in operators],
            ["Vector", "Nova", "Spectre", "Sentinel", "Cipher", "Warden"],
        )

    def test_host_can_start_solo_and_caps_at_four_players(self):
        from core.session import can_start, can_join, MIN_PLAYERS, MAX_PLAYERS

        self.assertEqual((MIN_PLAYERS, MAX_PLAYERS), (1, 4))
        self.assertTrue(can_start({0: True}))
        self.assertTrue(can_join(3))
        self.assertFalse(can_join(4))

    def test_every_map_spawn_has_room_for_the_player(self):
        import pygame
        from config import PLAYER_SIZE
        from core.maps import MAPS

        for map_id, game_map in MAPS.items():
            walls = [pygame.Rect(*wall) for wall in game_map.walls]
            for index, (x, y) in enumerate(game_map.spawns):
                with self.subTest(map=map_id, spawn=index):
                    player = pygame.Rect(x - PLAYER_SIZE // 2, y - PLAYER_SIZE // 2, PLAYER_SIZE, PLAYER_SIZE)
                    self.assertFalse(any(player.colliderect(wall) for wall in walls))

    def test_generated_map_spawns_are_clear_and_distinct(self):
        import pygame
        from config import PLAYER_SIZE
        from core.mapgen import GenConfig, MapGenerator

        for spread in ("corners", "spread", "random"):
            for seed in range(5):
                with self.subTest(spread=spread, seed=seed):
                    game_map = MapGenerator(GenConfig(spawn_spread=spread), seed=seed).generate()
                    self.assertGreaterEqual(len(game_map.spawns), 4)
                    self.assertEqual(len(game_map.spawns), len(set(game_map.spawns)))
                    walls = [pygame.Rect(*wall) for wall in game_map.walls]
                    for x, y in game_map.spawns:
                        player = pygame.Rect(x - PLAYER_SIZE // 2, y - PLAYER_SIZE // 2, PLAYER_SIZE, PLAYER_SIZE)
                        self.assertFalse(any(player.colliderect(wall) for wall in walls))

    def test_new_players_spawn_with_a_full_magazine(self):
        from core.characters import get_character
        from core.entities import Player
        from core.weapon import WEAPONS

        operator = get_character("vector")
        player = Player(0, 100, 100, operator.color, operator.id)
        self.assertEqual(player.ammo, WEAPONS[player.weapon_id].max_ammo)

    def test_suit_choice_survives_player_snapshot(self):
        from core.entities import Player

        player = Player(0, 100, 100, (0, 255, 255), "vector", skin=2)
        self.assertEqual(player.to_dict()["sk"], 2)
        self.assertEqual(Player.from_dict(player.to_dict()).skin, 2)
        self.assertEqual(Player(1, 100, 100, (0, 255, 255), "vector", skin="bad").skin, 0)

    def test_chat_messages_are_normalized_and_bounded(self):
        import pygame
        from core.chat import ChatOverlay, sanitize_message

        self.assertEqual(sanitize_message("  hello    team  "), "hello team")
        self.assertEqual(len(sanitize_message("x" * 500)), 120)
        self.assertEqual(sanitize_message("\n\t"), "")
        overlay = ChatOverlay()
        lines = overlay.wrap_text("Player: " + "x" * 120, 412)
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(overlay.font.size(line)[0] <= 412 for line in lines))

    def test_native_theme_is_bundled(self):
        theme = ROOT / "assets" / "metallic_drones.ogg"
        self.assertTrue(theme.is_file())
        self.assertGreater(theme.stat().st_size, 100_000)

    def test_username_preference_uses_a_writable_absolute_path(self):
        from scenes.menu import _USERNAME_FILE

        self.assertTrue(_USERNAME_FILE.is_absolute())
        self.assertNotEqual(_USERNAME_FILE.parent, Path("/"))

    def test_udp_client_reaches_authoritative_host(self):
        from net.client import ClientNet
        from net.host import HostNet
        from net.protocol import decode

        host = HostNet()
        client = ClientNet("127.0.0.1")
        self.addCleanup(host.sock.close)
        self.addCleanup(client.sock.close)
        client.join("vector", "TestPilot")

        packets = []
        for _ in range(50):
            packets = host.pump()
            if packets:
                break
            time.sleep(0.01)
        self.assertEqual(decode(packets[0][0])["t"], "join")

        pid = host.add_client(packets[0][1])
        self.assertEqual(host.pid_for_addr(packets[0][1]), pid)
        host.send(packets[0][1], {"t": "assign", "id": pid})
        replies = []
        for _ in range(50):
            replies = client.pump()
            if replies:
                break
            time.sleep(0.01)
        self.assertEqual(decode(replies[0]), {"t": "assign", "id": pid})

        host.send(packets[0][1], {"t": "state", "seq": 7, "p": {}, "b": []})
        for _ in range(50):
            replies = client.pump()
            if replies:
                break
            time.sleep(0.01)
        self.assertEqual(client.last_seq, 7)
        self.assertIsNotNone(client.last_state_time)
        self.assertFalse(client.is_timed_out())

    def test_client_ignores_packets_from_a_different_udp_endpoint(self):
        from net.client import ClientNet, PORT
        from net.protocol import decode, encode

        forged = encode({"t": "state", "seq": 999, "p": {}, "b": []})
        valid = encode({"t": "state", "seq": 1, "p": {}, "b": []})
        sock = _QueuedSocket([
            (forged, ("10.0.0.99", PORT)),
            (valid, ("10.0.0.2", PORT)),
        ])
        with patch("net.client.socket.socket", return_value=sock):
            client = ClientNet("10.0.0.2")
            packets = client.pump()

        self.assertEqual([decode(packet)["seq"] for packet in packets], [1])
        self.assertEqual(client.last_seq, 1)

    def test_lan_scan_ignores_bad_packets_and_finds_beacon(self):
        import socket
        from net.discovery import DiscoveryBeacon, DiscoveryListener

        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
        probe.close()
        with patch("net.discovery.BROADCAST_PORT", port):
            listener = DiscoveryListener()
            beacon = DiscoveryBeacon(game_name="BYTEFALL")
            sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.addCleanup(listener.close)
            self.addCleanup(beacon.close)
            self.addCleanup(sender.close)
            sender.sendto(b"invalid packet", ("127.0.0.1", port))
            beacon.set_extra(map="Warehouse", players=2)
            with patch.object(beacon, "_broadcast_addrs", return_value=["127.0.0.1"]):
                beacon.tick()
            for _ in range(20):
                listener.pump()
                if listener.hosts:
                    break
                time.sleep(0.01)
            self.assertIn(beacon.host_id, listener.hosts)
            self.assertEqual(listener.hosts[beacon.host_id]["players"], 2)

    def test_clicking_visible_lan_server_starts_join_flow(self):
        import pygame
        from types import SimpleNamespace
        from scenes.menu import MenuScene
        from scenes.char_select import CharSelectScene

        screen = pygame.display.set_mode((1280, 720))
        menu = MenuScene(screen, pygame.time.Clock())
        menu.show_browser = True
        menu.discovery = SimpleNamespace(hosts={"host-1": {"ip": "127.0.0.1", "port": 5555,
                                                            "name": "BYTEFALL", "players": 1, "map": "Warehouse"}},
                                         pump=lambda: None)
        menu.draw()
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1})
        with patch("pygame.mouse.get_pos", return_value=(640, 156)), patch("scenes.menu._save_username"):
            menu.handle_event(click)
        self.assertIsInstance(menu.next_scene, CharSelectScene)
        self.assertEqual(menu.next_scene.host_ip, "127.0.0.1")

    def test_first_authoritative_arena_snapshot_renders(self):
        import pygame
        from render import draw_arena

        screen = pygame.display.set_mode((1280, 720))
        state = {
            "p": {"0": {"pid": 0, "x": 120, "y": 120, "a": 0, "hp": 100,
                         "c": [0, 255, 255], "ch": "vector", "al": True,
                         "n": "Host", "sc": 0, "k": 0, "d": 0}},
            "b": [], "map": {"id": "warehouse", "name": "Warehouse", "walls": []},
        }
        draw_arena(screen, state, local_pid=0)

    def test_every_operator_ability_activates_and_renders(self):
        import pygame
        from core.abilities import ABILITIES
        from core.characters import character_list, get_character
        from core.entities import Player
        from scenes.host_arena import HostArena

        screen = pygame.display.set_mode((1280, 720))
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            for operator in character_list():
                with self.subTest(operator=operator.id):
                    arena = HostArena(screen, pygame.time.Clock(), "warehouse", operator.id, username="Host")
                    target_operator = get_character("nova" if operator.id != "nova" else "vector")
                    target = Player(1, *arena.map.spawns[1], target_operator.color, target_operator.id)
                    target.name = "Target"
                    target.ability_id = target_operator.ability_id
                    arena.players[1] = target
                    arena.net.inputs[1] = {"k": "", "m": [640, 360], "f": False, "u": False, "r": False, "sp": False}
                    player = arena.players[0]
                    player.charge = 100
                    ABILITIES[player.ability_id].on_activate(player, arena)
                    for frame in range(210):
                        arena.update(0.016)
                        if frame % 30 == 0:
                            arena.draw()

    def test_host_menu_operator_map_and_arena_scenes_draw(self):
        import pygame
        from scenes.char_select import CharSelectScene
        from scenes.host_arena import HostArena
        from scenes.map_select import MapSelectScene
        from scenes.menu import MenuScene

        screen = pygame.display.set_mode((1280, 720))
        clock = pygame.time.Clock()
        MenuScene(screen, clock).draw()
        CharSelectScene(screen, clock, is_host=True, username="Host").draw()
        MapSelectScene(screen, clock, char_id="vector", username="Host").draw()
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(screen, clock, "warehouse", "vector", username="Host")
            arena.update(0.016)
            arena.draw()

    def test_host_click_path_reaches_live_arena(self):
        import pygame
        from scenes.char_select import CharSelectScene
        from scenes.host_arena import HostArena
        from scenes.map_select import MapSelectScene
        from scenes.menu import MenuScene

        screen = pygame.display.set_mode((1280, 720))
        clock = pygame.time.Clock()
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1})

        menu = MenuScene(screen, clock)
        menu.draw()
        with patch("pygame.mouse.get_pos", return_value=menu.host_btn.center):
            menu.handle_event(click)
        self.assertIsInstance(menu.next_scene, CharSelectScene)

        operator_select = menu.next_scene
        operator_select.draw()
        with patch("pygame.mouse.get_pos", return_value=operator_select.confirm_btn.center):
            operator_select.handle_event(click)
        self.assertIsInstance(operator_select.next_scene, MapSelectScene)

        map_select = operator_select.next_scene
        map_select.draw()
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon), patch(
            "pygame.mouse.get_pos", return_value=map_select.cards[0]["rect"].center
        ):
            map_select.handle_event(click)
        self.assertIsInstance(map_select.next_scene, HostArena)
        map_select.next_scene.update(0.016)
        map_select.next_scene.draw()

    def test_occupied_host_port_returns_to_map_selection(self):
        import pygame
        from scenes.map_select import MapSelectScene

        scene = MapSelectScene(pygame.display.set_mode((1280, 720)), pygame.time.Clock())
        scene.draw()
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1})
        with patch("pygame.mouse.get_pos", return_value=scene.cards[0]["rect"].center), patch(
            "scenes.host_arena.HostArena", side_effect=OSError("Address already in use")
        ):
            scene.handle_event(click)

        self.assertTrue(scene.running)
        self.assertIsNone(getattr(scene, "next_scene", None))
        self.assertIn("already", scene.error.lower())

    def test_running_host_accepts_three_drop_in_clients_and_relays_chat(self):
        import pygame
        from net.protocol import encode
        from scenes.host_arena import HostArena

        screen = pygame.display.set_mode((1280, 720))
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(screen, pygame.time.Clock(), "warehouse", "vector", username="Host")
            for index, operator in enumerate(("nova", "spectre", "sentinel"), start=1):
                addr = (f"10.0.0.{index + 1}", 5000 + index)
                arena.net.queued.append((encode({"t": "join", "ch": operator, "n": f"Player{index}"}), addr))
                arena.handle_packets()
            self.assertEqual(len(arena.players), 4)

            sender = arena.net.clients[1]
            arena.net.queued.append((encode({"t": "chat", "text": " ready   team "}), sender))
            arena.handle_packets()
            self.assertEqual(arena.chat_messages[-1]["name"], "Player1")
            self.assertEqual(arena.chat_messages[-1]["text"], "ready team")
            self.assertEqual(arena._build_state()["chat"], arena.chat_messages)

            extra = ("10.0.0.99", 5999)
            arena.net.queued.append((encode({"t": "join", "ch": "warden", "n": "Extra"}), extra))
            arena.handle_packets()
            self.assertEqual(len(arena.players), 4)
            self.assertTrue(any(isinstance(item, tuple) and item[1].get("t") == "reject" for item in arena.net.sent))

    def test_match_clock_waits_for_an_opponent(self):
        import pygame
        from net.protocol import encode
        from scenes.host_arena import HostArena

        screen = pygame.display.set_mode((1280, 720))
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(screen, pygame.time.Clock(), "warehouse", "vector", username="Host")
            full_time = arena.mode.timer
            arena.update(1.0)
            self.assertEqual(arena.mode.timer, full_time)

            addr = ("10.0.0.2", 5001)
            arena.net.queued.append((encode({"t": "join", "ch": "nova", "n": "Player1"}), addr))
            arena.handle_packets()
            arena.update(1.0)
            self.assertEqual(arena.mode.timer, full_time - 1.0)

    def test_unhandled_errors_create_a_readable_crash_report(self):
        from main import write_crash_report

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "BYTEFALL-crash.log"
            try:
                raise RuntimeError("test crash")
            except RuntimeError as error:
                result = write_crash_report(error, target)

            self.assertEqual(result, target)
            report = target.read_text(encoding="utf-8")
            self.assertIn("RuntimeError: test crash", report)
            self.assertIn("BYTEFALL crash report", report)

    def test_paused_client_keeps_its_network_seat_alive(self):
        import pygame
        from scenes.client_arena import ClientArena

        net = _FakeClientNet()
        arena = ClientArena(
            pygame.display.set_mode((1280, 720)), pygame.time.Clock(),
            existing_net=net, existing_pid=2,
        )
        arena.paused = True
        arena.update(0.016)

        self.assertTrue(net.sent)
        self.assertEqual(net.sent[-1]["t"], "input")
        self.assertEqual(net.sent[-1]["k"], "")

    def test_rematch_restores_each_player_to_a_clean_loadout(self):
        import pygame
        from core.weapon import WEAPONS
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), username="Host")
            player = arena.players[0]
            player.ammo = 0
            player.reloading = True
            player.reload_timer = 0.8
            player.dash_cooldown = 0.2
            player.spawn_timer = 1.0
            player.last_killer_pid = 3

            arena._rematch()

            self.assertEqual(player.ammo, WEAPONS[player.weapon_id].max_ammo)
            self.assertFalse(player.reloading)
            self.assertEqual(player.reload_timer, 0.0)
            self.assertEqual(player.dash_cooldown, 0.0)
            self.assertEqual(player.spawn_timer, 0.0)
            self.assertEqual(player.last_killer_pid, -1)

    def test_held_dash_ends_and_shooting_resumes(self):
        import pygame
        from core.characters import get_character
        from core.entities import Player
        from core.weapon import WEAPONS
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock())
            char = get_character("nova")
            player = Player(1, 640, 360, char.color, char.id)
            arena.players[1] = player
            arena.net.inputs[1] = {"k": "d", "m": [1000, 360], "f": True, "sp": True}

            arena.update(0.016)
            self.assertGreater(player.dash_cooldown, 0.15)
            self.assertEqual(player.ammo, WEAPONS[player.weapon_id].max_ammo)

            for _ in range(45):
                arena.update(0.016)
            self.assertEqual(player.dash_cooldown, 0.0)
            self.assertLess(player.ammo, WEAPONS[player.weapon_id].max_ammo)

            arena.net.inputs[1]["sp"] = False
            arena.update(0.016)
            arena.net.inputs[1]["sp"] = True
            arena.update(0.016)
            self.assertGreater(player.dash_cooldown, 0.15)

    def test_held_ability_activates_once_and_then_ends(self):
        import pygame
        from core.abilities import ABILITIES
        from core.characters import character_list
        from core.entities import Player
        from scenes.host_arena import HostArena

        screen = pygame.display.set_mode((1280, 720))
        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon), patch.dict("os.environ", {"BYTEFALL_TEST": "1"}):
            for char in character_list():
                with self.subTest(character=char.id):
                    arena = HostArena(screen, pygame.time.Clock())
                    player = Player(1, 500, 360, char.color, char.id)
                    player.ability_id = char.ability_id
                    arena.players[1] = player
                    arena.net.inputs[1] = {"k": "", "m": [800, 360], "u": True, "f": False, "sp": False}
                    ability = ABILITIES[char.ability_id]
                    with patch.object(ability, "on_activate", wraps=ability.on_activate) as activate:
                        for _ in range(650):
                            arena.update(0.05)
                        self.assertEqual(activate.call_count, 1)
                    self.assertFalse(player.ult_active)

                    arena.net.inputs[1]["u"] = False
                    arena.update(0.05)
                    arena.net.inputs[1]["u"] = True
                    arena.update(0.05)
                    self.assertTrue(player.ult_active or player.charge < 100)

    def test_spectre_phase_barrage_ends_within_one_short_fight(self):
        import pygame
        from core.abilities import ABILITIES
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), char_id="spectre")
            player = arena.players[0]
            player.charge = 100
            ABILITIES[player.ability_id].on_activate(player, arena)
            self.assertTrue(player.ult_active)
            for _ in range(180):
                arena.update(0.05)
            self.assertFalse(player.ult_active)
            self.assertIsNone(arena.screen_effect)

    def test_player_kill_and_respawn_restore_clean_movement(self):
        import pygame
        from core.characters import get_character
        from core.entities import Player
        from core.weapon import WEAPONS
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock())
            shooter = arena.players[0]
            shooter.x, shooter.y = 400, 360
            char = get_character("nova")
            victim = Player(1, 510, 360, char.color, char.id)
            victim.speed_boost_timer = 5.0
            arena.players[1] = victim
            for _ in range(4):
                arena._fire_weapon(0, 0.0)
            arena.update(0.12)

            self.assertFalse(victim.alive)
            self.assertEqual(victim.deaths, 1)
            self.assertEqual(shooter.kills, 1)
            self.assertGreater(victim.respawn_timer, 0)
            self.assertFalse(arena._build_state()["p"]["1"]["al"])

            for _ in range(60):
                arena.update(0.05)
            self.assertTrue(victim.alive)
            self.assertEqual(victim.hp, victim.max_hp)
            self.assertEqual(victim.ammo, WEAPONS[victim.weapon_id].max_ammo)
            self.assertEqual((victim.kb_x, victim.kb_y), (0.0, 0.0))
            self.assertEqual(victim.speed_boost_timer, 0.0)
            self.assertEqual((victim.x, victim.y), arena.map.spawns[1])
            self.assertGreater(victim.spawn_timer, 0)

    def test_random_buffs_spawn_and_expire_after_pickup(self):
        import pygame
        from core.weapon import WEAPONS
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock())
            arena.buff_spawn_timer = 0.0
            arena.update(0.05)
            self.assertEqual(len(arena.buffs), 1)
            spawned = arena.buffs[0]
            pickup_rect = pygame.Rect(spawned["x"] - 16, spawned["y"] - 16, 32, 32)
            self.assertFalse(any(pickup_rect.colliderect(wall) for wall in arena.walls))
            self.assertEqual(len(arena._build_state()["buffs"]), 1)
            arena.draw()

            player = arena.players[0]
            player.x, player.y = 640, 360
            for kind in ("health", "ammo", "speed"):
                with self.subTest(kind=kind):
                    player.hp = 50
                    player.ammo = 0
                    player.speed_boost_timer = 0.0
                    arena.buffs = [{"id": 100, "kind": kind, "x": player.x, "y": player.y, "life": 10.0}]
                    arena.update(0.05)
                    self.assertEqual(arena.buffs, [])
                    if kind == "health":
                        self.assertEqual(player.hp, 85)
                    elif kind == "ammo":
                        self.assertEqual(player.ammo, WEAPONS[player.weapon_id].max_ammo)
                    else:
                        self.assertGreater(player.speed_boost_timer, 4.9)
                        self.assertGreater(arena._build_state()["p"]["0"]["boost"], 0)
                        for _ in range(110):
                            arena.update(0.05)
                        self.assertEqual(player.speed_boost_timer, 0.0)

    def test_cipher_data_lance_never_hits_behind_its_origin(self):
        import pygame
        from core.abilities import _cipher_check_reel
        from core.characters import get_character
        from core.entities import Player
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), char_id="cipher")
            caster = arena.players[0]
            caster.x, caster.y = 700, 360
            target_char = get_character("vector")
            behind = Player(1, 200, 360, target_char.color, target_char.id)
            ahead = Player(2, 900, 360, target_char.color, target_char.id)
            arena.players[1] = behind
            arena.players[2] = ahead
            reel = {
                "owner": 0, "angle": 0.0, "progress": 0.2, "speed": 0.5,
                "width": 120, "ox": caster.x, "oy": caster.y,
                "cx": caster.x, "cy": caster.y, "hit_pids": [],
            }

            _cipher_check_reel(caster, arena, reel)
            self.assertEqual(behind.hp, behind.max_hp)
            self.assertLess(ahead.hp, ahead.max_hp)

    def test_interrupted_abilities_and_expired_bombs_are_cleaned_up(self):
        import pygame
        from core.abilities import ABILITIES, cancel_ability
        from scenes.host_arena import HostArena

        with patch("scenes.host_arena.HostNet", _FakeHostNet), patch("scenes.host_arena.DiscoveryBeacon", _FakeBeacon):
            arena = HostArena(pygame.display.set_mode((1280, 720)), pygame.time.Clock(), char_id="spectre")
            player = arena.players[0]
            ABILITIES[player.ability_id].on_activate(player, arena)
            self.assertIsNotNone(arena.screen_effect)
            cancel_ability(player, arena)
            self.assertIsNone(arena.screen_effect)
            self.assertFalse(player.ult_active)

            from core.characters import get_character
            nova = get_character("nova")
            player.char_id = nova.id
            player.ability_id = nova.ability_id
            player.angle = 0.0
            ABILITIES[player.ability_id].on_activate(player, arena)
            for _ in range(80):
                if player.ult_active:
                    ABILITIES[player.ability_id].on_tick(player, arena, 0.02)
            self.assertEqual(arena.bombs, [])


if __name__ == "__main__":
    unittest.main()
