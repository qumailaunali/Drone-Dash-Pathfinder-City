"""Shared pieces for all planning algorithms (A* now, SA and GA later).

Every planner works step by step so the GUI can animate it without freezing:
    planner.step()      -> do one small unit of work
    planner.done        -> True when finished
    planner.result      -> SearchResult once done
    planner.stats()     -> list of (label, value) rows for the AI panel
"""
from dataclasses import dataclass, field


@dataclass
class SearchResult:
    found: bool
    path: list = field(default_factory=list)      # list of (row, col), start -> goal
    cost: float = 0.0                             # sum of move costs along the path
    nodes_explored: int = 0                       # nodes taken out of the open set
    explored_order: list = field(default_factory=list)
    time_ms: float = 0.0                          # pure computation time


class Planner:
    name = "PLANNER"

    def __init__(self):
        self.done = False
        self.result = None

    def step(self):
        raise NotImplementedError

    def run(self):
        """Run to completion (no animation)."""
        while not self.done:
            self.step()
        return self.result

    def stats(self):
        return []
