"""Simulated Annealing for drone routes, written from scratch.

Idea (like cooling metal):
  1. Start with a rough random route.
  2. Make a small random change (re-route one short piece).
  3. Better route?  -> always accept it.
     Worse route?   -> accept it with probability  e^(-delta / T).
  4. Cool down: T = T * alpha.  Hot = adventurous, cold = picky.
Accepting worse routes early helps escape "local minimum" routes.
SA is a heuristic: usually very good, but NOT guaranteed optimal.
"""
import math
import random
import time
from algorithms.base import Planner, SearchResult
from algorithms.path_utils import path_cost, random_route, reroute


class SimulatedAnnealing(Planner):
    name = "SIMULATED ANNEALING"
    short = "SA"
    anim_rate = 90          # iterations per second when animated
    battle_rate = 450

    def __init__(self, grid, start, goal, seed=None, t0=10.0, alpha=0.994, t_min=0.05, max_iter=1500):
        super().__init__()
        self.grid, self.start, self.goal = grid, start, goal
        self.rng = random.Random(seed)
        self.T, self.t0, self.alpha, self.t_min, self.max_iter = t0, t0, alpha, t_min, max_iter
        self.iteration = self.accepted_worse = self.rejected = 0
        self.changed, self.removed = [], []      # last tried change (for the visualisation)
        self.last_delta, self.last_p = 0.0, 1.0
        t = time.perf_counter()
        self.current = random_route(grid, start, goal, self.rng)
        self._elapsed = time.perf_counter() - t
        self.history = []
        self.work = 1
        if self.current is None:
            self.best = None
            self.last = ("NO FIRST ROUTE", "RANDOM WALKS NEVER REACHED IT")
            self._finish()
            return
        self.cur_cost = path_cost(grid, self.current)
        self.best, self.best_cost = self.current, self.cur_cost
        self.history.append(self.best_cost)
        self.last = ("RANDOM 1ST ROUTE", f"COST {self.cur_cost:g}  T {self.T:.1f}")

    def step(self):
        if self.done:
            return
        t0 = time.perf_counter()
        cand = reroute(self.grid, self.current, self.rng)
        c = path_cost(self.grid, cand)
        delta = c - self.cur_cost
        old = set(self.current)
        self.changed = [p for p in cand if p not in old]
        new = set(cand)
        self.removed = [p for p in self.current if p not in new]
        self.last_delta, self.last_p = delta, (1.0 if delta <= 0 else math.exp(-delta / self.T))
        self.work += 1
        if delta <= 0:
            self.current, self.cur_cost = cand, c
            self.last = ("BETTER - KEPT" if delta < 0 else "SAME COST - KEPT", f"NEW {c:g}  T {self.T:.2f}")
        else:
            p = math.exp(-delta / self.T)
            if self.rng.random() < p:
                self.current, self.cur_cost = cand, c
                self.accepted_worse += 1
                self.last = ("WORSE BUT KEPT!", f"+{delta:g}  CHANCE {p * 100:.0f}%")
            else:
                self.rejected += 1
                self.last = ("WORSE - REJECTED", f"+{delta:g}  CHANCE {p * 100:.0f}%")
        if self.cur_cost < self.best_cost:
            self.best, self.best_cost = self.current, self.cur_cost
        self.T *= self.alpha
        self.iteration += 1
        self.history.append(self.best_cost)
        self._elapsed += time.perf_counter() - t0
        if self.T < self.t_min or self.iteration >= self.max_iter:
            self._finish()

    def _finish(self):
        self.done = True
        found = self.best is not None
        self.result = SearchResult(found=found, path=self.best or [], cost=self.best_cost if found else 0.0,
                                   nodes_explored=self.work, time_ms=self._elapsed * 1000)
        if found:
            self.last = ("COOLED DOWN: DONE", f"BEST ROUTE COST {self.best_cost:g}")

    # ----- for the GUI -----
    def overlay(self):
        if self.done or self.best is None:
            return {"paths": []}
        return {"paths": [("current", self.current), ("best", self.best)],
                "flash": self.changed, "removed": self.removed}

    def explain(self):
        return self.last

    def stats(self):
        ok = self.best is not None
        return [
            ("TEMPERATURE", f"{self.T:.2f}"),
            ("ITERATION", f"{self.iteration}/{self.max_iter}"),
            ("CURRENT COST", f"{self.cur_cost:g}" if ok else "-"),
            ("BEST COST", f"{self.best_cost:g}" if ok else "-"),
            ("WORSE KEPT", self.accepted_worse),
            ("CPU TIME", f"{self._elapsed * 1000:.1f}MS"),
        ]
