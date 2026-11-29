"""Logical grid used by the simulation and AI. No graphics here.
Cells are addressed as (row, col)."""
from enum import IntEnum


class CellType(IntEnum):
    EMPTY = 0
    BUILDING = 1
    NO_FLY_ZONE = 2
    START = 3
    DESTINATION = 4
    DYNAMIC_OBSTACLE = 5
    LOW_BUILDING = 6      # houses/shops: drone can climb over them at extra cost


DIRS4 = [(-1, 0), (0, 1), (1, 0), (0, -1)]   # N, E, S, W


class Grid:
    def __init__(self, cols, rows):
        self.cols, self.rows = cols, rows
        self._cells = [[CellType.EMPTY] * cols for _ in range(rows)]
        self.start = None
        self.destination = None
        self.dynamic = set()      # cells blocked RIGHT NOW by moving birds/drones (separate layer)

    def in_bounds(self, cell):
        r, c = cell
        return 0 <= r < self.rows and 0 <= c < self.cols

    def get(self, cell):
        return self._cells[cell[0]][cell[1]]

    def set(self, cell, t):
        """Set a cell. START / DESTINATION are unique, so the old one is cleared."""
        if not self.in_bounds(cell):
            raise IndexError(cell)
        for attr, kind in (("start", CellType.START), ("destination", CellType.DESTINATION)):
            if getattr(self, attr) == cell and t != kind:
                setattr(self, attr, None)
            if t == kind:
                old = getattr(self, attr)
                if old is not None and old != cell:
                    self._cells[old[0]][old[1]] = CellType.EMPTY
                setattr(self, attr, cell)
        self._cells[cell[0]][cell[1]] = t

    def is_passable(self, cell):
        from environment.obstacles import is_blocking
        return self.in_bounds(cell) and not is_blocking(self.get(cell)) and cell not in self.dynamic

    def neighbors(self, cell):
        """Passable 4-directional neighbours (what A* will expand)."""
        r, c = cell
        for dr, dc in DIRS4:
            n = (r + dr, c + dc)
            if self.is_passable(n):
                yield n

    def cells_of_type(self, t):
        return [(r, c) for r in range(self.rows) for c in range(self.cols) if self._cells[r][c] == t]
