import socket
import subprocess
import re
import pygame


def get_ip() -> str:
    """Best-effort LAN IP for displaying to other players.

    Parses ipconfig on Windows to find the actual WiFi/Ethernet adapter
    with a default gateway, avoiding VPN/tunnel interfaces like Tailscale.
    """
    try:
        result = subprocess.run(["ipconfig"], capture_output=True, text=True, timeout=3)
        output = result.stdout

        # Split into adapter blocks
        adapters = re.split(r'\n(?=\w)', output)
        candidates = []

        for block in adapters:
            # Look for IPv4 address
            ip_match = re.search(r'IPv4 Address[^:]*:\s+(\d+\.\d+\.\d+\.\d+)', block)
            if not ip_match:
                continue
            ip = ip_match.group(1)

            # Skip loopback
            if ip.startswith("127."):
                continue

            # Skip VPN/CGNAT ranges (Tailscale, etc.)
            # 100.64.0.0/10 is CGNAT used by Tailscale, WireGuard, etc.
            if ip.startswith("100."):
                oct2 = int(ip.split(".")[1])
                if 64 <= oct2 <= 127:
                    continue

            # Check for default gateway
            has_gateway = bool(re.search(r'Default Gateway[^:]*:\s+\d+\.\d+\.\d+\.\d+', block))

            # Check adapter name for hints
            name = block.split("\n")[0].strip().rstrip(":")
            is_wifi = any(x in name.lower() for x in ["wi-fi", "wifi", "wireless"])
            is_eth = any(x in name.lower() for x in ["ethernet", "local area connection"])

            # Score: higher = better candidate
            score = 0
            if has_gateway:
                score += 10
            if is_wifi:
                score += 5
            if is_eth:
                score += 3

            candidates.append((score, ip, name))

        if candidates:
            # Sort by score descending, pick best
            candidates.sort(key=lambda x: x[0], reverse=True)
            return candidates[0][1]

    except Exception:
        pass

    # Fallbacks
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "127.0.0.1"


def keys_to_str(keys) -> str:
    """Compress key state into a tiny string for the network."""
    s = ""
    if keys[pygame.K_w] or keys[pygame.K_UP]:
        s += "w"
    if keys[pygame.K_s] or keys[pygame.K_DOWN]:
        s += "s"
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        s += "a"
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        s += "d"
    return s
