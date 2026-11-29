"""Moving obstacles (bird flocks and other drones). Pure logic - no pygame.

Each hazard has a continuous position (row, col) and a velocity in cells/second.
The cell it is currently in counts as BLOCKED, so A* has to plan around it.
"""
import random

BIRD_SPEED = 1.3      # cells per second (our drone flies ~4.5)
DRONE_SPEED = 1.8
TARGET_FLOCKS = 2     # flocks of 3 birds, flying left/right along a row
TARGET_DRONES = 2     # single drones, flying up/down along a column


class Hazard:
    def __init__(self, kind, row, col, vr, vc, group):
        self.kind, self.row, self.col, self.vr, self.vc, self.group = kind, row, col, vr, vc, group

    @property
    def cell(self):
        return (int(round(self.row)), int(round(self.col)))


class HazardField:
    def __init__(self, rows, cols, seed=None):
        self.rows, self.cols = rows, cols
        self.rng = random.Random(seed)
        self.items = []
        self._next_group = 0
        self._spawn_timer = 0.0

    def clear(self):
        self.items = []

    def _groups(self, kind):
        return {h.group for h in self.items if h.kind == kind}

    def spawn(self, kind):
        g = self._next_group
        self._next_group += 1
        if kind == "bird":
            row = self.rng.randrange(1, self.rows - 1)
            d = self.rng.choice([1, -1])
            start = -1 if d > 0 else self.cols
            for i in range(3):                                  # 3 birds in a line
                self.items.append(Hazard("bird", row, start - d * i, 0, d * BIRD_SPEED, g))
        else:
            col = self.rng.randrange(1, self.cols - 1)
            d = self.rng.choice([1, -1])
            self.items.append(Hazard("drone", -1 if d > 0 else self.rows, col, d * DRONE_SPEED, 0, g))

    def update(self, dt):
        self._spawn_timer -= dt
        if self._spawn_timer <= 0:                              # top up, one group at a time
            self._spawn_timer = self.rng.uniform(1.5, 3.0)
            if len(self._groups("bird")) < TARGET_FLOCKS:
                self.spawn("bird")
            elif len(self._groups("drone")) < TARGET_DRONES:
                self.spawn("drone")
        for h in self.items:
            h.row += h.vr * dt
            h.col += h.vc * dt
        margin = 4
        self.items = [h for h in self.items
                      if -margin <= h.row <= self.rows + margin and -margin <= h.col <= self.cols + margin]

    def occupied(self):
        """Grid cells currently blocked by a moving obstacle."""
        return {h.cell for h in self.items if 0 <= h.cell[0] < self.rows and 0 <= h.cell[1] < self.cols}
