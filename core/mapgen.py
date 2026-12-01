import random
import math
from typing import List, Tuple, Literal
from dataclasses import dataclass
from core.maps import Map


CELL = 40
COLS = 32   # 1280 / 40
ROWS = 18   # 720 / 40

# Minimum empty cells between any two walls (cells within this distance of a
# wall are forbidden for new wall placement). One cell is a 40 px gap.
# for a 48-px player to squeeze through without walls touching.
CLEARANCE = 1


@dataclass
class GenConfig:
    size: Literal["small", "medium", "large"] = "medium"
    symmetry: Literal["none", "horizontal", "vertical", "both"] = "none"
    density: Literal["sparse", "normal", "dense"] = "normal"
    spawn_spread: Literal["corners", "spread", "random"] = "spread"


class MapGenerator:
    def __init__(self, config: GenConfig = None, seed: int = None):
        self.config = config or GenConfig()
        self.rng = random.Random(seed)
        self.grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
        self.spawns: List[Tuple[int, int]] = []

    def generate(self) -> Map:
        for _ in range(50):
            self.grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
            self.spawns = []
            if self._place_walls() and self._check_connectivity() and self._place_spawns():
                break
        else:
            # Fallback to an empty arena.
            self.grid = [[0 for _ in range(COLS)] for _ in range(ROWS)]
            self._place_spawns()

        walls = self._extract_walls()
        borders = [
            (-100, -100, 1480, 100),
            (-100, 720, 1480, 100),
            (-100, 0, 100, 720),
            (1280, 0, 100, 720),
        ]
        name = f"Generated {self.config.size.title()}"
        return Map(name=name, walls=borders + walls, spawns=self.spawns)

    # ------------------------------------------------------------------
    # Wall placement
    # ------------------------------------------------------------------
    def _place_walls(self) -> bool:
        base_targets = {"small": 7, "medium": 11, "large": 16}[self.config.size]
        density_mult = {"sparse": 0.55, "normal": 1.0, "dense": 1.6}[self.config.density]
        target = int(base_targets * density_mult)

        # Adjust target for symmetry (each placed wall spawns mirrors)
        if self.config.symmetry == "both":
            target = max(4, int(target * 0.5))
        elif self.config.symmetry in ("horizontal", "vertical"):
            target = max(4, int(target * 0.7))
        else:
            target = max(4, target)

        # Determine quadrant for generation when symmetry is active
        if self.config.symmetry == "none":
            qw, qh = COLS, ROWS
        elif self.config.symmetry == "horizontal":
            qw, qh = COLS // 2, ROWS
        elif self.config.symmetry == "vertical":
            qw, qh = COLS, ROWS // 2
        else:  # both
            qw, qh = COLS // 2, ROWS // 2

        # blocked[r][c] = True means this cell is within CLEARANCE of a placed wall
        blocked = [[False for _ in range(COLS)] for _ in range(ROWS)]

        def add_wall_to_blocked(x, y, w, h):
            for r in range(max(0, y - CLEARANCE), min(ROWS, y + h + CLEARANCE)):
                for c in range(max(0, x - CLEARANCE), min(COLS, x + w + CLEARANCE)):
                    blocked[r][c] = True

        def wall_fits(x, y, w, h):
            for r in range(max(0, y - CLEARANCE), min(ROWS, y + h + CLEARANCE)):
                for c in range(max(0, x - CLEARANCE), min(COLS, x + w + CLEARANCE)):
                    if blocked[r][c]:
                        return False
            return True

        walls = []  # grid-cell rects

        for _ in range(target * 50):
            if len(walls) >= target:
                break

            # Rich mix of shapes: long barriers, tall pillars, blocks
            shape_roll = self.rng.random()
            if shape_roll < 0.30:
                w = self.rng.randint(3, 7)
                h = self.rng.randint(1, 2)
            elif shape_roll < 0.55:
                w = self.rng.randint(1, 2)
                h = self.rng.randint(3, 6)
            elif shape_roll < 0.80:
                w = self.rng.randint(2, 4)
                h = self.rng.randint(2, 4)
            else:
                # Occasional big block
                w = self.rng.randint(3, 5)
                h = self.rng.randint(3, 5)

            # Ensure we can fit inside the quadrant with border + clearance margin
            if qw - w - CLEARANCE * 2 < CLEARANCE or qh - h - CLEARANCE * 2 < CLEARANCE:
                continue

            x = self.rng.randint(CLEARANCE, qw - w - CLEARANCE)
            y = self.rng.randint(CLEARANCE, qh - h - CLEARANCE)

            # Keep away from quadrant centre so the map stays open
            cx, cy = x + w / 2, y + h / 2
            if math.hypot(cx - qw / 2, cy - qh / 2) < 3.0:
                continue

            # Must fit in the primary position
            if not wall_fits(x, y, w, h):
                continue

            # Build list of all mirror positions and verify they fit too
            candidates = [(x, y, w, h)]
            mirrors_ok = True

            if self.config.symmetry in ("horizontal", "both"):
                mx = COLS - x - w
                if not wall_fits(mx, y, w, h):
                    mirrors_ok = False
                else:
                    candidates.append((mx, y, w, h))

            if self.config.symmetry in ("vertical", "both"):
                my = ROWS - y - h
                if not wall_fits(x, my, w, h):
                    mirrors_ok = False
                else:
                    candidates.append((x, my, w, h))

            if self.config.symmetry == "both":
                mx = COLS - x - w
                my = ROWS - y - h
                if not wall_fits(mx, my, w, h):
                    mirrors_ok = False
                else:
                    candidates.append((mx, my, w, h))

            if not mirrors_ok:
                continue

            # Commit: mark all blocked cells and record walls
            for wx, wy, ww, wh in candidates:
                add_wall_to_blocked(wx, wy, ww, wh)
                walls.append((wx, wy, ww, wh))

        # Paint onto grid (actual wall cells only, not the clearance margin)
        for x, y, w, h in walls:
            for r in range(y, min(y + h, ROWS)):
                for c in range(x, min(x + w, COLS)):
                    self.grid[r][c] = 1
        return True

    # ------------------------------------------------------------------
    # Connectivity check (flood-fill)
    # ------------------------------------------------------------------
    def _check_connectivity(self) -> bool:
        start = None
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == 0:
                    start = (c, r)
                    break
            if start:
                break
        if not start:
            return False

        visited = set()
        stack = [start]
        while stack:
            x, y = stack.pop()
            if (x, y) in visited:
                continue
            visited.add((x, y))
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < COLS and 0 <= ny < ROWS:
                    if self.grid[ny][nx] == 0 and (nx, ny) not in visited:
                        stack.append((nx, ny))

        total_floor = sum(1 for r in range(ROWS) for c in range(COLS) if self.grid[r][c] == 0)
        return len(visited) == total_floor

    # ------------------------------------------------------------------
    # Spawn placement
    # ------------------------------------------------------------------
    def _place_spawns(self):
        # A player is wider than one cell, so keep one empty cell around each spawn.
        floors = [(c, r) for r in range(1, ROWS - 1) for c in range(1, COLS - 1)
                  if all(self.grid[rr][cc] == 0
                         for rr in range(r - 1, r + 2) for cc in range(c - 1, c + 2))]
        if len(floors) < 6:
            return False

        if self.config.spawn_spread == "corners":
            candidates = [
                min(floors, key=lambda p: p[0] + p[1]),
                min(floors, key=lambda p: (COLS - p[0]) + p[1]),
                min(floors, key=lambda p: p[0] + (ROWS - p[1])),
                min(floors, key=lambda p: (COLS - p[0]) + (ROWS - p[1])),
                min(floors, key=lambda p: abs(p[0] - COLS / 2) + abs(p[1] - ROWS / 2)),
            ]
            chosen = list(dict.fromkeys(candidates))
            remaining = [cell for cell in floors if cell not in chosen]
            self.rng.shuffle(remaining)
            chosen.extend(remaining[:6 - len(chosen)])
        elif self.config.spawn_spread == "spread":
            self.rng.shuffle(floors)
            chosen = []
            while len(chosen) < 6 and floors:
                best = max(
                    floors,
                    key=lambda p: min(
                        abs(p[0] - s[0]) + abs(p[1] - s[1]) for s in chosen
                    ) if chosen else 9999,
                )
                chosen.append(best)
                floors.remove(best)
        else:
            n = min(6, len(floors))
            chosen = self.rng.sample(floors, n)

        self.spawns = [
            (c * CELL + CELL // 2, r * CELL + CELL // 2) for c, r in chosen
        ]
        return True

    # ------------------------------------------------------------------
    # Wall extraction (merge adjacent cells into rectangles)
    # ------------------------------------------------------------------
    def _extract_walls(self) -> List[Tuple[int, int, int, int]]:
        walls: List[Tuple[int, int, int, int]] = []
        visited = [[False] * COLS for _ in range(ROWS)]

        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == 1 and not visited[r][c]:
                    # Max width on this row
                    w = 0
                    while c + w < COLS and self.grid[r][c + w] == 1 and not visited[r][c + w]:
                        w += 1

                    # Max height with that width
                    h = 1
                    while r + h < ROWS:
                        can_extend = True
                        for k in range(w):
                            if self.grid[r + h][c + k] != 1 or visited[r + h][c + k]:
                                can_extend = False
                                break
                        if not can_extend:
                            break
                        h += 1

                    # Mark visited
                    for dr in range(h):
                        for dc in range(w):
                            visited[r + dr][c + dc] = True

                    walls.append((c * CELL, r * CELL, w * CELL, h * CELL))
        return walls
