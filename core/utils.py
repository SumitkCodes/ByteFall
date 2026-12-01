import socket
import pygame

try:
    import psutil
    _HAS_PSUTIL = True
except ImportError:
    _HAS_PSUTIL = False


def _is_bad_ip(ip: str) -> bool:
    """Filter out loopback, VPN/tunnel, and virtual adapters."""
    if ip.startswith("127."):
        return True
    # Tailscale, WireGuard, other CGNAT VPNs (100.64.0.0/10)
    if ip.startswith("100."):
        try:
            oct2 = int(ip.split(".")[1])
            if 64 <= oct2 <= 127:
                return True
        except ValueError:
            pass
    # VirtualBox host-only
    if ip.startswith("192.168.56."):
        return True
    # VMware / Hyper-V common ranges
    if ip.startswith("192.168.183.") or ip.startswith("192.168.159."):
        return True
    # Link-local (APIPA) is not a usable LAN address here.
    if ip.startswith("169.254."):
        return True
    return False


def _score_adapter(name: str) -> int:
    """Higher score = more likely to be the LAN adapter."""
    name_lo = name.lower()
    if any(x in name_lo for x in ["wi-fi", "wifi", "wireless"]):
        return 10
    if "ethernet" in name_lo:
        return 8
    if "local area connection" in name_lo:
        return 6
    # Penalise virtual/tunnel adapters
    if any(x in name_lo for x in ["tailscale", "wireguard", "tun", "tap", "vpn", "virtual", "vmware", "hyper-v", "wsl"]):
        return -5
    return 0


def get_ip() -> str:
    """Find the best LAN IP for other players to connect to.

    Uses psutil if available (no subprocess, no console windows).
    Prefers Wi-Fi > Ethernet > anything else.
    Filters out VPN, virtual, and loopback interfaces.
    """
    if _HAS_PSUTIL:
        candidates = []
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        for name, addr_list in addrs.items():
            iface_stats = stats.get(name)
            if not iface_stats or not iface_stats.isup:
                continue

            score = _score_adapter(name)
            if score < 0:
                continue  # skip VPN/virtual

            for addr in addr_list:
                if addr.family != socket.AF_INET:
                    continue
                ip = addr.address
                if _is_bad_ip(ip):
                    continue
                candidates.append((score, ip, name))

        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return candidates[0][1]

    # --- Fallback 1: hidden subprocess ipconfig (Windows) ---
    import subprocess
    import re
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE

        result = subprocess.run(
            ["ipconfig"],
            capture_output=True,
            text=True,
            timeout=3,
            startupinfo=startupinfo,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        output = result.stdout

        adapters = re.split(r'\n(?=\w)', output)
        candidates = []

        for block in adapters:
            ip_match = re.search(r'IPv4 Address[^:]*:\s+(\d+\.\d+\.\d+\.\d+)', block)
            if not ip_match:
                continue
            ip = ip_match.group(1)
            if _is_bad_ip(ip):
                continue

            has_gateway = bool(re.search(r'Default Gateway[^:]*:\s+\d+\.\d+\.\d+\.\d+', block))
            name = block.split("\n")[0].strip().rstrip(":")
            score = _score_adapter(name)
            if score < 0:
                continue
            if has_gateway:
                score += 5

            candidates.append((score, ip, name))

        if candidates:
            candidates.sort(key=lambda x: x[0], reverse=True)
            return candidates[0][1]
    except Exception:
        pass

    # --- Fallback 2: socket hostname ---
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        pass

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
