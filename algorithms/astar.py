"""A* search, written from scratch.

Idea: always expand the node with the smallest  f(n) = g(n) + h(n)
    g(n) = real cost from the start to n (sum of cell move costs)
    h(n) = estimated cost from n to the goal (Manhattan distance)
Because every move costs at least 1, Manhattan distance never over-estimates,
so A* is guaranteed to return the cheapest path.
"""
import heapq
import itertools
import time
from algorithms.base import Planner, SearchResult
from environment.obstacles import move_cost


def manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class AStar(Planner):
    name = "A* SEARCH"
    short = "A*"
    anim_rate = 12          # nodes expanded per second when animated
    battle_rate = 60

    def __init__(self, grid, start, goal, heuristic=manhattan):
        super().__init__()
        self.grid, self.start, self.goal, self.h = grid, start, goal, heuristic
        self._tie = itertools.count()                 # breaks ties in the heap
        h0 = heuristic(start, goal)
        # heap entries: (f, h, tie, node)  -> lowest f first, then closest to goal
        self.heap = [(h0, h0, next(self._tie), start)]
        self.open_set = {start}                       # nodes waiting in the heap
        self.closed_set = set()                       # nodes already expanded
        self.g = {start: 0.0}
        self.came_from = {}
        self.order = []                               # expansion order (for visualisation)
        self.current = None
        self._elapsed = 0.0
        self.history = []

    def f(self, node):
        return self.g[node] + self.h(node, self.goal)

    def step(self):
        """Expand ONE node. Call repeatedly until self.done is True."""
        if self.done:
            return
        t0 = time.perf_counter()
        node = None
        while self.heap:                              # skip stale heap entries
            _, _, _, cand = heapq.heappop(self.heap)
            if cand not in self.closed_set:
                node = cand
                break
        if node is None:                              # open set empty -> no path exists
            self._finish(None, t0)
            return
        self.open_set.discard(node)
        self.closed_set.add(node)
        self.order.append(node)
        self.current = node
        if node == self.goal:
            self._finish(node, t0)
            return
        for nb in self.grid.neighbors(node):          # passable 4-direction neighbours
            if nb in self.closed_set:
                continue
            new_g = self.g[node] + move_cost(self.grid.get(nb))
            if new_g < self.g.get(nb, float("inf")):  # found a cheaper way to nb
                self.g[nb] = new_g
                self.came_from[nb] = node
                h = self.h(nb, self.goal)
                heapq.heappush(self.heap, (new_g + h, h, next(self._tie), nb))
                self.open_set.add(nb)
        self._elapsed += time.perf_counter() - t0

    def _finish(self, goal_node, t0):
        self._elapsed += time.perf_counter() - t0
        path = []
        if goal_node is not None:                     # walk parents back to the start
            n = goal_node
            while n != self.start:
                path.append(n)
                n = self.came_from[n]
            path.append(self.start)
            path.reverse()
        self.done = True
        self.result = SearchResult(
            found=goal_node is not None, path=path,
            cost=self.g.get(goal_node, 0.0) if goal_node else 0.0,
            nodes_explored=len(self.closed_set), explored_order=self.order,
            time_ms=self._elapsed * 1000)
        self.history = [self.result.cost] if goal_node else []

    @property
    def work(self):
        return len(self.closed_set)

    def overlay(self):
        labels = {n: self.g[n] + self.h(n, self.goal) for n in self.open_set | self.closed_set}
        return {"open": self.open_set, "closed": self.closed_set,
                "current": None if self.done else self.current, "paths": [], "labels": labels}

    def explain(self):
        """Plain-English description of the last step (shown in the AI panel)."""
        if self.current is None:
            return "START", f"PUT R{self.start[0]} C{self.start[1]} IN THE QUEUE"
        g, h = self.g[self.current], self.h(self.current, self.goal)
        head = f"PICKED R{self.current[0]} C{self.current[1]}"
        if self.done:
            head = "GOAL REACHED!" if self.result.found else "QUEUE EMPTY!"
        return head, f"F {g + h:g} = G {g:g} + H {h:g}"

    def stats(self):
        r = self.result
        cur = f"R{self.current[0]} C{self.current[1]}" if self.current else "-"
        return [
            ("CURRENT", cur),
            ("OPEN SET", len(self.open_set)),
            ("CLOSED SET", len(self.closed_set)),
            ("PATH LENGTH", f"{len(r.path) - 1}" if r and r.found else "-"),
            ("PATH COST", f"{r.cost:g}" if r and r.found else "-"),
            ("CPU TIME", f"{self._elapsed * 1000:.2f}MS"),
        ]


def astar(grid, start, goal):
    """Convenience: run A* instantly and return a SearchResult."""
    return AStar(grid, start, goal).run()
