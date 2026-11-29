"""Map editing with validation and undo. Pure logic (no pygame), so it is testable.

Every edit goes through apply(), which returns (changed, message). Invalid actions
are rejected with a short reason the GUI can show to the player."""
from collections import deque
from environment.grid import CellType
from environment.map_manager import Terrain

# tool name -> cell type it paints
TOOLS = {
    "tall": CellType.BUILDING,
    "low": CellType.LOW_BUILDING,
    "nofly": CellType.NO_FLY_ZONE,
    "erase": CellType.EMPTY,
    "pad": CellType.START,
    "drop": CellType.DESTINATION,
}
TOOL_ORDER = ["tall", "low", "nofly", "erase", "pad", "drop"]


class MapEditor:
    def __init__(self, layout):
        self.layout = layout
        self.grid = layout.grid
        self.history = []          # list of undo steps; each step = list of (cell, old_type, old_terrain)

    # ---------------- validation ----------------
    def check(self, cell, tool):
        """Return (ok, reason). ok=False means the action is not allowed."""
        g = self.grid
        if not g.in_bounds(cell):
            return False, "OUTSIDE THE MAP"
        new, cur = TOOLS[tool], g.get(cell)
        if cur == new:
            return False, ""                       # nothing to do (silent)
        if cur == CellType.START and tool != "pad":
            return False, "MOVE THE PAD FIRST"
        if cur == CellType.DESTINATION and tool != "drop":
            return False, "MOVE THE DROP ZONE FIRST"
        if tool in ("pad", "drop"):
            if cur != CellType.EMPTY:
                return False, "CLEAR THIS CELL FIRST"
        return True, ""

    # ---------------- editing ----------------
    def apply(self, cell, tool, step=None):
        """Apply a tool to a cell. `step` groups several cells (one drag) into one undo."""
        ok, reason = self.check(cell, tool)
        if not ok:
            return False, reason
        g, terr = self.grid, self.layout.terrain
        new = TOOLS[tool]
        changes = [(cell, g.get(cell), terr[cell[0]][cell[1]])]
        old_unique = g.start if new == CellType.START else g.destination if new == CellType.DESTINATION else None
        if old_unique is not None:
            changes.append((old_unique, g.get(old_unique), terr[old_unique[0]][old_unique[1]]))
            if new == CellType.START:
                terr[old_unique[0]][old_unique[1]] = Terrain.PLAZA
        g.set(cell, new)                           # Grid.set clears the old START/DESTINATION
        if new == CellType.START:
            terr[cell[0]][cell[1]] = Terrain.PAD
        elif terr[cell[0]][cell[1]] == Terrain.PAD:
            terr[cell[0]][cell[1]] = Terrain.PLAZA
        if step is None:
            self.history.append(changes)
        else:
            step.extend(changes)
        return True, ""

    def begin_step(self):
        step = []
        self.history.append(step)
        return step

    def end_step(self, step):
        if not step and self.history and self.history[-1] is step:
            self.history.pop()

    def undo(self):
        while self.history:
            step = self.history.pop()
            if not step:
                continue
            for cell, t, terrain in reversed(step):
                if t in (CellType.START, CellType.DESTINATION):
                    self.grid.set(cell, t)
                else:
                    self.grid._cells[cell[0]][cell[1]] = t
                self.layout.terrain[cell[0]][cell[1]] = terrain
            # re-sync unique markers in case undo touched them
            for t, attr in ((CellType.START, "start"), (CellType.DESTINATION, "destination")):
                cells = self.grid.cells_of_type(t)
                setattr(self.grid, attr, cells[0] if cells else None)
            return True
        return False

    # ---------------- grid validation ----------------
    def route_exists(self):
        """Flood fill from the pad: can the drop zone be reached at all?
        (Only checks reachability; finding the BEST route is A*'s job in Phase 3.)"""
        g = self.grid
        if g.start is None or g.destination is None:
            return False
        saved, g.dynamic = g.dynamic, set()      # check the static map only
        try:
            return self._reach(g)
        finally:
            g.dynamic = saved

    def _reach(self, g):
        seen, q = {g.start}, deque([g.start])
        while q:
            c = q.popleft()
            if c == g.destination:
                return True
            for n in g.neighbors(c):
                if n not in seen:
                    seen.add(n)
                    q.append(n)
        return False
