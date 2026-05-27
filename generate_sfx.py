"""Generate simple sound effects for LAN Arena."""
import struct
import random
import math


def save_wav(path: str, samples: list, sample_rate: int = 22050, channels: int = 1):
    """Save mono or stereo 16-bit PCM samples to a WAV file."""
    data = b"".join(
        struct.pack("<h", max(-32767, min(32767, int(s)))) for s in samples
    )
    if channels == 2:
        # duplicate mono to stereo
        stereo = b""
        for i in range(0, len(data), 2):
            stereo += data[i:i+2] + data[i:i+2]
        data = stereo

    header = b"RIFF"
    header += struct.pack("<I", 36 + len(data))
    header += b"WAVEfmt "
    header += struct.pack("<I", 16)          # subchunk size
    header += struct.pack("<H", 1)           # PCM
    header += struct.pack("<H", channels)    # channels
    header += struct.pack("<I", sample_rate)
    header += struct.pack("<I", sample_rate * channels * 2)  # byte rate
    header += struct.pack("<H", channels * 2) # block align
    header += struct.pack("<H", 16)          # bits per sample
    header += b"data"
    header += struct.pack("<I", len(data))

    with open(path, "wb") as f:
        f.write(header + data)


def generate_gunshot() -> list:
    """White noise with rapid exponential decay."""
    sr = 22050
    duration = 0.12
    samples = int(sr * duration)
    out = []
    for i in range(samples):
        t = i / sr
        env = math.exp(-t / 0.018)
        noise = random.uniform(-1.0, 1.0)
        out.append(noise * env * 25000)
    return out


def generate_footstep() -> list:
    """Short low thud."""
    sr = 22050
    duration = 0.08
    samples = int(sr * duration)
    out = []
    for i in range(samples):
        t = i / sr
        env = math.exp(-t / 0.025)
        # mix low freq sine + noise
        sine = math.sin(t * 2 * math.pi * 120) * 0.4
        noise = random.uniform(-0.3, 0.3)
        out.append((sine + noise) * env * 12000)
    return out


if __name__ == "__main__":
    save_wav("assets/gunshot.wav", generate_gunshot(), channels=2)
    save_wav("assets/footstep.wav", generate_footstep(), channels=1)
    print("Generated assets/gunshot.wav and assets/footstep.wav")
