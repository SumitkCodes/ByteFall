"""Extract cover frame + audio from an Instagram reel MP4 for Cipher's ability.

Usage:
    .venv/Scripts/python extract_reel.py path/to/reel.mp4

Outputs:
    assets/reels/cipher_reel_cover.png
    assets/reels/cipher_reel_audio.ogg
"""
import sys
import subprocess
import os


def extract_reel(mp4_path: str):
    if not os.path.exists(mp4_path):
        print(f"File not found: {mp4_path}")
        sys.exit(1)

    os.makedirs("assets/reels", exist_ok=True)

    # Extract first frame
    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_path,
        "-ss", "00:00:00", "-vframes", "1",
        "-update", "1",
        "assets/reels/cipher_reel_cover.png"
    ], check=True, capture_output=True)
    print("Extracted cover frame -> assets/reels/cipher_reel_cover.png")

    # Extract audio (first 3 seconds)
    subprocess.run([
        "ffmpeg", "-y", "-i", mp4_path,
        "-vn", "-acodec", "libvorbis", "-q:a", "4",
        "-t", "3",
        "assets/reels/cipher_reel_audio.ogg"
    ], check=True, capture_output=True)
    print("Extracted audio -> assets/reels/cipher_reel_audio.ogg")

    print("Done! Restart the game to load the new assets.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python extract_reel.py path/to/reel.mp4")
        sys.exit(1)
    extract_reel(sys.argv[1])
