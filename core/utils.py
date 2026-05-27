import socket
import pygame


def get_ip() -> str:
    """Best-effort LAN IP for displaying to other players."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(1)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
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
