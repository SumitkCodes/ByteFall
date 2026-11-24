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
                        "Packet Scramble", "Invert a rival's controls for two seconds"),
    "nova": Character("nova", "Nova", (255, 0, 128), "operators/nova.png", "NV", "truth_nuke",
                      "Core Burst", "Launch an arcing area-damage charge"),
    "spectre": Character("spectre", "Spectre", (50, 255, 50), "operators/spectre.png", "SP", "directors_cut",
                         "Phase Barrage", "Fire a burst of ricocheting projectiles"),
    "sentinel": Character("sentinel", "Sentinel", (255, 200, 0), "operators/sentinel.png", "ST", "chi_blast",
                          "Rail Pulse", "Charge a piercing high-damage beam"),
    "cipher": Character("cipher", "Cipher", (255, 80, 80), "operators/cipher.png", "CP", "doomscroll",
                        "Data Lance", "Aim and launch a wide energy lane"),
    "warden": Character("warden", "Warden", (180, 100, 255), "operators/warden.png", "WD", "open_bar",
                        "Overdrive", "Gain speed and heavy impact knockback"),
}


def get_character(char_id: str) -> Character:
    return CHARACTERS.get(char_id, CHARACTERS["vector"])


def character_list() -> list:
    return list(CHARACTERS.values())
