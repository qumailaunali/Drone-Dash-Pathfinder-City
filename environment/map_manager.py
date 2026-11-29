"""Builds the default city. A MapLayout = logical Grid + purely visual decoration
(terrain, zones, variant seeds) that the renderer uses."""
import random
from dataclasses import dataclass
from enum import IntEnum
from environment.grid import Grid, CellType


# Building styles per zone. Houses and shops are LOW (fly-over), the rest are TALL.
STYLES_BY_ZONE = {
    "downtown": ["office", "office", "tower", "tower", "shop"],
    "residential": ["house", "house", "house", "shop"],
    "industrial": ["factory", "warehouse"],
    "nofly_small": ["tower"],
}
LOW_STYLES = {"house", "shop"}


def building_style(zone, variant):
    pool = STYLES_BY_ZONE.get(zone, ["house"])
    return pool[variant % len(pool)]


TALL_POOL = ["office", "tower", "factory", "warehouse"]
LOW_POOL = ["house", "shop"]


def style_for(zone, variant, is_low):
    """Visual style for a building cell; always matches its logical height."""
    style = building_style(zone, variant)
    if (style in LOW_STYLES) != is_low:
        pool = LOW_POOL if is_low else TALL_POOL
        style = pool[variant % len(pool)]
    return style


class Terrain(IntEnum):
    PLAZA = 0
    ROAD = 1
    GRASS = 2
    PARK = 3     # grass with a tree
    WATER = 4
    PAD = 5


@dataclass
class MapLayout:
    grid: Grid
    terrain: list
    zones: list      # "downtown" / "residential" / "industrial" / "park" / ""
    variants: list   # random int per cell for visual variety


def _bands(n, period, offset):
    """Split 0..n-1 by road lines (index % period == offset) into (roads, blocks)."""
    roads = [i for i in range(n) if i % period == offset]
    blocks, cur = [], []
    for i in range(n):
        if i in roads:
            if cur: blocks.append(cur); cur = []
        else:
            cur.append(i)
    if cur: blocks.append(cur)
    return roads, blocks


def _assign_blocks(rng, nrb, ncb):
    """Randomly decide what goes in each city block. Pad and drop zone are placed far apart."""
    blocks = [(i, j) for i in range(nrb) for j in range(ncb)]
    big = [b for b in blocks if b[0] not in (0,)]                  # row-band 0 is only 2 cells tall
    depot = rng.choice(big)
    far = sorted(big, key=lambda b: abs(b[0] - depot[0]) + abs(b[1] - depot[1]), reverse=True)
    dest = rng.choice(far[:3])                                     # one of the 3 farthest blocks
    roles = {depot: "depot", dest: "residential"}
    free = [b for b in blocks if b not in roles]
    rng.shuffle(free)
    inner = [b for b in free if b in big]
    roles[inner[0]] = "nofly"                                      # the big restricted area
    free.remove(inner[0])
    roles[free.pop()] = "nofly_small"
    for _ in range(rng.choice([1, 2])):                            # one or two parks
        roles[free.pop()] = "park"
    for b in free:
        roles[b] = rng.choice(["downtown", "residential", "industrial"])
    return roles, depot, dest


def _connected(grid):
    seen, stack = {grid.start}, [grid.start]
    while stack:
        for n in grid.neighbors(stack.pop()):
            if n not in seen:
                seen.add(n)
                stack.append(n)
    return grid.destination in seen


def build_default_city(cols, rows, seed=7):
    """Generate a city. The same seed always gives the same city; a new seed gives a new one.
    Cities where the drop zone cannot be reached are rejected and regenerated."""
    for attempt in range(50):
        layout = _build(cols, rows, seed * 1000 + attempt)
        if _connected(layout.grid):
            return layout
    return layout


def _build(cols, rows, seed):
    rng = random.Random(seed)
    grid = Grid(cols, rows)
    terrain = [[Terrain.PLAZA] * cols for _ in range(rows)]
    zones = [[""] * cols for _ in range(rows)]
    variants = [[rng.randrange(1000) for _ in range(cols)] for _ in range(rows)]
    road_rows, row_blocks = _bands(rows, 6, 2)
    road_cols, col_blocks = _bands(cols, 7, 3)
    for r in road_rows:
        for c in range(cols): terrain[r][c] = Terrain.ROAD
    for c in road_cols:
        for r in range(rows): terrain[r][c] = Terrain.ROAD

    roles, depot, dest_block = _assign_blocks(rng, len(row_blocks), len(col_blocks))
    for bi, br in enumerate(row_blocks):
        for bj, bc in enumerate(col_blocks):
            kind = roles[(bi, bj)]
            pond_row = br[len(br) // 2]
            for r in br:
                for c in bc:
                    zones[r][c] = kind
                    if kind == "park":
                        terrain[r][c] = Terrain.WATER if (r == pond_row and c in bc[1:-1] and len(br) > 2) else \
                            (Terrain.PARK if rng.random() < 0.35 else Terrain.GRASS)
                    elif kind == "nofly" or (kind == "nofly_small" and r != br[0]):
                        grid.set((r, c), CellType.NO_FLY_ZONE)
                    elif kind in ("downtown", "residential", "industrial", "nofly_small"):
                        if kind == "residential": terrain[r][c] = Terrain.GRASS
                        i, j = r - br[0], c - bc[0]
                        # neat rows of buildings with open alleys between them (easy to read)
                        if i % 3 != 2 and j % 4 != 3 and rng.random() < 0.8:
                            low = building_style(kind, variants[r][c]) in LOW_STYLES
                            grid.set((r, c), CellType.LOW_BUILDING if low else CellType.BUILDING)
            if (bi, bj) == depot:
                start = (br[len(br) // 2], bc[len(bc) // 2])
            if (bi, bj) == dest_block:
                dest = (br[len(br) // 2], bc[len(bc) // 2])

    # clear space around the pad and the drop zone so they are reachable
    for cell in (start, dest):
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                n = (cell[0] + dr, cell[1] + dc)
                if grid.in_bounds(n) and grid.get(n) in (CellType.BUILDING, CellType.LOW_BUILDING) and (dr == 0 or dc == 0):
                    grid.set(n, CellType.EMPTY)
    grid.set(start, CellType.START)
    terrain[start[0]][start[1]] = Terrain.PAD
    grid.set(dest, CellType.DESTINATION)
    terrain[dest[0]][dest[1]] = Terrain.GRASS
    return MapLayout(grid, terrain, zones, variants)
