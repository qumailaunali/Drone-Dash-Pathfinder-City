"""Genetic Algorithm for drone routes, written from scratch.

Idea (like evolution):
  * A POPULATION of random routes. Fitness = route cost (lower is fitter).
  * Each GENERATION:
      - elitism:    the 2 best routes survive unchanged
      - selection:  tournament - pick 3 random routes, the cheapest becomes a parent
      - crossover:  two parents that share a cell are joined there
                    (start of parent 1 + end of parent 2)
      - mutation:   sometimes re-route a short random piece
  * Stop after N generations or when the best route stops improving.
GA is a heuristic: usually very good, but NOT guaranteed optimal.
"""
import random
import time
from algorithms.base import Planner, SearchResult
from algorithms.path_utils import path_cost, random_route, reroute, loop_erase


class GeneticAlgorithm(Planner):
    name = "GENETIC ALGORITHM"
    short = "GA"
    anim_rate = 7           # generations per second when animated
    battle_rate = 30

    def __init__(self, grid, start, goal, seed=None, pop_size=30, generations=100,
                 mutation_rate=0.4, elite=2, patience=25):
        super().__init__()
        self.grid, self.start, self.goal = grid, start, goal
        self.rng = random.Random(seed)
        self.pop_size, self.max_gen, self.mut_rate = pop_size, generations, mutation_rate
        self.elite, self.patience = elite, patience
        self.generation = self.crossovers = self.mutations = self._stale = 0
        self.joins, self.mutated = [], set()     # this generation's crossover points / mutated cells
        t = time.perf_counter()
        pop = []
        for _ in range(pop_size * 3):
            if len(pop) >= pop_size:
                break
            p = random_route(grid, start, goal, self.rng, tries=4)
            if p:
                pop.append(p)
        self._elapsed = time.perf_counter() - t
        self.work = len(pop)
        self.history = []
        if not pop:
            self.population, self.best = [], None
            self.last = ("NO ROUTES BORN", "RANDOM WALKS NEVER REACHED IT")
            self._finish()
            return
        self._set_population(pop)
        self.history.append(self.best_cost)
        self.last = (f"{len(pop)} RANDOM ROUTES", f"BEST {self.best_cost:g}  AVG {self.avg_cost:.1f}")

    def _set_population(self, pop):
        scored = sorted(((path_cost(self.grid, p), p) for p in pop), key=lambda x: x[0])
        self.costs = [c for c, _ in scored]
        self.population = [p for _, p in scored]
        self.best, self.best_cost = self.population[0], self.costs[0]
        self.avg_cost = sum(self.costs) / len(self.costs)

    def _tournament(self, k=3):
        idx = min(self.rng.sample(range(len(self.population)), min(k, len(self.population))))
        return self.population[idx]              # population is sorted, so lowest index = cheapest

    def _crossover(self, p1, p2):
        common = list(set(p1[1:-1]) & set(p2[1:-1]))
        if not common:
            return p1
        c = self.rng.choice(common)
        self.crossovers += 1
        self.joins.append(c)
        return loop_erase(p1[:p1.index(c)] + p2[p2.index(c):])

    def step(self):
        """One generation."""
        if self.done:
            return
        t0 = time.perf_counter()
        old_best = self.best_cost
        new = [list(p) for p in self.population[:self.elite]]
        self.joins, self.mutated = [], set()
        while len(new) < self.pop_size:
            child = self._crossover(self._tournament(), self._tournament())
            if self.rng.random() < self.mut_rate:
                before = set(child)
                child = reroute(self.grid, child, self.rng)
                self.mutated.update(p for p in child if p not in before)
                self.mutations += 1
            new.append(child)
        self.work += self.pop_size - self.elite
        self._set_population(new)
        self.generation += 1
        self.history.append(self.best_cost)
        self._stale = 0 if self.best_cost < old_best else self._stale + 1
        self.last = (f"GENERATION {self.generation}",
                     f"BEST {self.best_cost:g}  AVG {self.avg_cost:.1f}")
        self._elapsed += time.perf_counter() - t0
        if self.generation >= self.max_gen or self._stale >= self.patience:
            self._finish()

    def _finish(self):
        self.done = True
        found = self.best is not None
        self.result = SearchResult(found=found, path=self.best or [], cost=self.best_cost if found else 0.0,
                                   nodes_explored=self.work, time_ms=self._elapsed * 1000)
        if found:
            why = "NO GAIN" if self._stale >= self.patience else "LAST GEN"
            self.last = (f"DONE: {why}", f"BEST ROUTE COST {self.best_cost:g}")

    # ----- for the GUI -----
    def overlay(self):
        if self.done or self.best is None:
            return {"paths": []}
        return {"paths": [("population", p) for p in self.population[1:10]] + [("best", self.best)],
                "joins": self.joins[:12], "mutated": self.mutated}

    def explain(self):
        return self.last

    def stats(self):
        ok = self.best is not None
        return [
            ("GENERATION", f"{self.generation}/{self.max_gen}"),
            ("POPULATION", len(self.population)),
            ("BEST COST", f"{self.best_cost:g}" if ok else "-"),
            ("AVERAGE COST", f"{self.avg_cost:.1f}" if ok else "-"),
            ("CROSSOVERS", self.crossovers),
            ("CPU TIME", f"{self._elapsed * 1000:.1f}MS"),
        ]
