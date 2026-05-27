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


# Final roster: Sonny, Bailey, Jacob, Isaak, Taj, Finn
CHARACTERS: Dict[str, Character] = {
    "sonny":  Character("sonny",  "Sonny",  (0, 255, 255),   "heads/sonny.png",  "SN", "reverse_shell",
                         "Reverse Shell", "Hack a player's controls for 2s"),
    "bailey": Character("bailey", "Bailey", (255, 0, 128),   "heads/bailey.png", "BL", "truth_nuke",
                         "Truth Nuke", "Launch an arcing bomb explosion"),
    "jacob":  Character("jacob",  "Jacob",  (50, 255, 50),   "heads/jacob.png",  "JC", "directors_cut",
                         "Director's Cut", "B&W film overlay + bouncing popcorn bullets"),
    "isaak":  Character("isaak",  "Isaak",  (255, 200, 0),   "heads/isaak.png",  "IS", "chi_blast",
                         "Chi Blast", "Charge a piercing 75-dmg beam"),
    "taj":    Character("taj",    "Taj",    (255, 80, 80),    "heads/taj.png",    "TJ", "doomscroll",
                         "Doomscroll", "Draw a line. Reel instakills."),
    "finn":   Character("finn",   "Finn",   (180, 100, 255), "heads/finn.png",   "FN", "open_bar",
                         "Cheeky Dinghy", "Summon a speedboat — ram enemies for big knockback"),
}


def get_character(char_id: str) -> Character:
    return CHARACTERS.get(char_id, CHARACTERS["sonny"])


def character_list() -> list:
    return list(CHARACTERS.values())
