"""Ability sound effects. Lazy-loaded so missing files don't crash."""

import pygame
import os
from core.assets import asset_path

_sounds = {}


def _load(name: str):
    if name in _sounds:
        return _sounds[name]
    path = asset_path(name)
    # Try WAV first, then OGG, then MP3
    base, _ = os.path.splitext(path)
    for ext in [".wav", ".ogg", ".mp3"]:
        try_path = base + ext
        if os.path.exists(try_path):
            try:
                _sounds[name] = pygame.mixer.Sound(try_path)
                print(f"[SOUND] Loaded: {try_path}")
                return _sounds[name]
            except Exception as e:
                print(f"[SOUND] Failed to load {try_path}: {e}")
                continue
    print(f"[SOUND] Not found: {path} (.wav, .ogg, or .mp3)")
    _sounds[name] = None
    return None


def play(name: str, volume: float = 0.7):
    snd = _load(name)
    if snd:
        snd.set_volume(volume)
        snd.play()
    else:
        print(f"[SOUND] Cannot play (not loaded): {name}")


def play_gunshot(volume: float = 0.35):
    play("gunshot", volume)


def play_footstep(volume: float = 0.15):
    play("footstep", volume)


def play_ability(ability_id: str, index: int = 0):
    """Play the sound effect for a given ability.
    index is used for doomscroll to pick which reel audio to play."""
    mapping = {
        "chi_blast": ("ability_chi_blast", 0.72),
        "truth_nuke": ("ability_truth_nuke", 0.76),
        "doomscroll": ("ability_doomscroll", 0.68),
    }
    if ability_id in mapping:
        name, vol = mapping[ability_id]
        play(name, vol)


def play_truth_nuke(volume: float = 0.9):
    """Play the synthesized impact for Nova's Core Burst."""
    play("ability_truth_nuke", volume)
