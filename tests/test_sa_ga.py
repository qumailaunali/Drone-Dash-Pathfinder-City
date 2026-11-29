import random
import unittest
import config as C
from algorithms.astar import astar
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.genetic_algorithm import GeneticAlgorithm
from algorithms.path_utils import loop_erase, is_valid, path_cost, random_walk
from environment.grid import Grid, CellType
from environment.map_manager import build_default_city


class PathUtilTests(unittest.TestCase):
    def test_loop_erase(self):
        p = [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0), (0, 1), (0, 2)]
        self.assertEqual(loop_erase(p), [(0, 0), (0, 1), (0, 2)])

    def test_random_walk_valid(self):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS).grid
        p = random_walk(g, g.start, g.destination, random.Random(1))
        self.assertTrue(p is None or is_valid(g, p, g.start, g.destination))


class HeuristicPlannerTests(unittest.TestCase):
    def _check(self, cls, seed):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS, seed).grid
        best = astar(g, g.start, g.destination).cost
        r = cls(g, g.start, g.destination, seed=seed).run()
        self.assertTrue(r.found)
        self.assertTrue(is_valid(g, r.path, g.start, g.destination))
        self.assertAlmostEqual(r.cost, path_cost(g, r.path))
        self.assertGreaterEqual(r.cost, best - 1e-9)          # can never beat the optimum
        return r.cost / best

    def test_sa_valid_and_close(self):
        ratios = [self._check(SimulatedAnnealing, s) for s in (1, 2, 3)]
        self.assertLess(sum(ratios) / 3, 1.5)                  # reasonably close to optimal

    def test_ga_valid_and_close(self):
        ratios = [self._check(GeneticAlgorithm, s) for s in (1, 2, 3)]
        self.assertLess(sum(ratios) / 3, 1.5)

    def test_same_seed_same_result(self):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS).grid
        a = SimulatedAnnealing(g, g.start, g.destination, seed=5).run()
        b = SimulatedAnnealing(g, g.start, g.destination, seed=5).run()
        self.assertEqual(a.path, b.path)

    def test_unreachable(self):
        g = Grid(3, 3)
        for c in [(0, 1), (1, 1), (2, 1)]:
            g.set(c, CellType.BUILDING)
        self.assertFalse(SimulatedAnnealing(g, (0, 0), (0, 2), seed=1).run().found)
        self.assertFalse(GeneticAlgorithm(g, (0, 0), (0, 2), seed=1).run().found)


if __name__ == "__main__":
    unittest.main()
