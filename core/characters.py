from dataclasses import dataclass
from typing import Dict


@dataclass
class Character:
    id: str
    name: str
    color: tuple
    sprite_file: str   # relative to assets/  e.g. "heads/john.png"
    initials: str
    ability_id: str
    ability_name: str
    ability_desc: str


CHARACTERS: Dict[str, Character] = {
    "vector": Character("vector", "Vector", (0, 255, 255), "operators/vector.png", "VC", "reverse_shell",
                        "Packet Scramble", "Reverses a nearby enemy's controls"),
    "nova": Character("nova", "Nova", (255, 0, 128), "operators/nova.png", "NV", "truth_nuke",
                      "Core Burst", "Throws a bomb that explodes"),
    "spectre": Character("spectre", "Spectre", (50, 255, 50), "operators/spectre.png", "SP", "directors_cut",
                         "Phase Barrage", "Makes your shots bounce off walls"),
    "sentinel": Character("sentinel", "Sentinel", (255, 200, 0), "operators/sentinel.png", "ST", "chi_blast",
                          "Rail Pulse", "Fires a powerful straight beam"),
    "cipher": Character("cipher", "Cipher", (255, 80, 80), "operators/cipher.png", "CP", "doomscroll",
                        "Data Lance", "Sends a wide blast forward"),
    "warden": Character("warden", "Warden", (180, 100, 255), "operators/warden.png", "WD", "open_bar",
                        "Overdrive", "Move faster and ram enemies"),
}


def get_character(char_id: str) -> Character:
    return CHARACTERS.get(char_id, CHARACTERS["vector"])


def character_list() -> list:
    return list(CHARACTERS.values())
