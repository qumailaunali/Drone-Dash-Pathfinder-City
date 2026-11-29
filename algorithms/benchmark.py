"""Fair comparison over many random cities (no pygame).

For each city we run A*, SA and GA on the same start and goal.
A* is exact, so its cost is the reference "best possible" cost.
The work is done in small time slices (step) so the game never freezes.
"""
import random
import time
from algorithms import registry
from environment.map_manager import build_default_city


class Benchmark:
    def __init__(self, cols, rows, cities=10, seed=None):
        rng = random.Random(seed)
        self.cols, self.rows, self.n = cols, rows, cities
        self.seeds = [rng.randrange(1, 10 ** 6) for _ in range(cities)]
        self.city_i = self.algo_i = 0
        self.planner, self.grid = None, None
        self.records = {k: [] for k in registry.ORDER}      # per algorithm: list of per-city dicts
        self._row = {}
        self.done = False

    @property
    def progress(self):
        return min(1.0, (self.city_i + self.algo_i / len(registry.ORDER)) / self.n)

    @property
    def current(self):
        return registry.ORDER[self.algo_i] if not self.done else None

    def step(self, budget_s=0.012):
        """Do roughly `budget_s` seconds of work, then return (keeps the game smooth)."""
        end = time.perf_counter() + budget_s
        while not self.done and time.perf_counter() < end:
            if self.planner is None:
                if self.algo_i == 0:
                    self.grid = build_default_city(self.cols, self.rows, self.seeds[self.city_i]).grid
                    self._row = {}
                g = self.grid
                self.planner = registry.make(registry.ORDER[self.algo_i], g, g.start, g.destination)
            self.planner.step()
            if self.planner.done:
                self._row[registry.ORDER[self.algo_i]] = self.planner.result
                self.planner = None
                self.algo_i += 1
                if self.algo_i == len(registry.ORDER):
                    self._record_city()
                    self.algo_i = 0
                    self.city_i += 1
                    self.done = self.city_i >= self.n

    def _record_city(self):
        best = self._row["A*"].cost if self._row["A*"].found else None
        for key, r in self._row.items():
            gap = (r.cost - best) / best * 100 if (r.found and best) else None
            self.records[key].append({"found": r.found, "cost": r.cost, "gap": gap,
                                      "work": r.nodes_explored, "time": r.time_ms,
                                      "optimal": r.found and best is not None and abs(r.cost - best) < 1e-6})

    def summary(self):
        out = {}
        for key, rows in self.records.items():
            gaps = [r["gap"] for r in rows if r["gap"] is not None]
            out[key] = {
                "optimal": sum(r["optimal"] for r in rows),
                "found": sum(r["found"] for r in rows),
                "avg_gap": sum(gaps) / len(gaps) if gaps else 0.0,
                "worst_gap": max(gaps) if gaps else 0.0,
                "avg_work": sum(r["work"] for r in rows) / max(1, len(rows)),
                "avg_time": sum(r["time"] for r in rows) / max(1, len(rows)),
                "cities": len(rows),
            }
        return out
