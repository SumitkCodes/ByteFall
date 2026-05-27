from dataclasses import dataclass
from typing import Dict


@dataclass
class Character:
    id: str
    name: str
    color: tuple
    sprite_file: str   # relative to assets/  e.g. "heads/john.png"
    initials: str


# Final roster: Sonny, Bailey, Jacob, Isaak, Taj, Finn
CHARACTERS: Dict[str, Character] = {
    "sonny":  Character("sonny",  "Sonny",  (0, 255, 255),   "heads/sonny.png",  "SN"),
    "bailey": Character("bailey", "Bailey", (255, 0, 128),   "heads/bailey.png", "BL"),
    "jacob":  Character("jacob",  "Jacob",  (50, 255, 50),   "heads/jacob.png",  "JC"),
    "isaak":  Character("isaak",  "Isaak",  (255, 200, 0),   "heads/isaak.png",  "IS"),
    "taj":    Character("taj",    "Taj",    (255, 80, 80),    "heads/taj.png",    "TJ"),
    "finn":   Character("finn",   "Finn",   (180, 100, 255), "heads/finn.png",   "FN"),
}


def get_character(char_id: str) -> Character:
    return CHARACTERS.get(char_id, CHARACTERS["sonny"])


def character_list() -> list:
    return list(CHARACTERS.values())
