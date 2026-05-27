# Display
SCREEN_W = 1280
SCREEN_H = 720
FPS = 60
TITLE = "LAN Arena"

# Network
PORT = 5555

# Colors
BG = (20, 20, 30)
WALL_COLOR = (60, 60, 70)
GRID_COLOR = (35, 35, 45)

PLAYER_COLORS = [
    (0, 255, 255),    # Cyan (Host)
    (255, 0, 128),    # Magenta
    (50, 255, 50),    # Lime
    (255, 200, 0),    # Yellow
    (255, 80, 80),    # Red
    (180, 100, 255),  # Purple
]

# Physics / Gameplay
PLAYER_SIZE = 48
PLAYER_SPEED = 260
PLAYER_HP = 100
RESPAWN_TIME = 2.5
KNOCKBACK_FORCE = 220

# Ability charge
CHARGE_PASSIVE = 8.0      # % per second
CHARGE_DAMAGE = 0.15      # % charge gained per 1 damage dealt
CHARGE_KILL_BONUS = 35.0  # % bonus on kill
