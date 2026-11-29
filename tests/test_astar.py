import heapq
import unittest
import config as C
from algorithms.astar import AStar, astar
from environment.grid import Grid, CellType
from environment.map_manager import build_default_city
from environment.obstacles import move_cost


def dijkstra_cost(grid, s, t):
    """Reference answer (no heuristic) to check A* is optimal."""
    dist, pq = {s: 0}, [(0, s)]
    while pq:
        d, n = heapq.heappop(pq)
        if n == t:
            return d
        if d > dist[n]:
            continue
        for nb in grid.neighbors(n):
            nd = d + move_cost(grid.get(nb))
            if nd < dist.get(nb, 1e9):
                dist[nb] = nd
                heapq.heappush(pq, (nd, nb))
    return None


class AStarTests(unittest.TestCase):
    def test_straight_line(self):
        g = Grid(5, 1)
        r = astar(g, (0, 0), (0, 4))
        self.assertTrue(r.found)
        self.assertEqual(r.path, [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)])
        self.assertEqual(r.cost, 4)

    def test_detour_around_wall(self):
        g = Grid(3, 3)
        g.set((0, 1), CellType.BUILDING)
        g.set((1, 1), CellType.NO_FLY_ZONE)
        r = astar(g, (0, 0), (0, 2))
        self.assertTrue(r.found)
        self.assertEqual(r.cost, 6)
        self.assertNotIn((0, 1), r.path)

    def test_no_path(self):
        g = Grid(3, 3)
        for c in [(0, 1), (1, 1), (2, 1)]:
            g.set(c, CellType.BUILDING)
        r = astar(g, (0, 0), (0, 2))
        self.assertFalse(r.found)
        self.assertEqual(r.path, [])

    def test_rooftop_tradeoff(self):
        # over the low building: 2.5 + 1 = 3.5 ; around it: 4  -> go over
        g = Grid(3, 2)
        g.set((0, 1), CellType.LOW_BUILDING)
        self.assertEqual(astar(g, (0, 0), (0, 2)).cost, 3.5)
        # 2 low buildings in a row: over = 2.5+2.5+1 = 6 ; around via row 1 = 5 -> go around
        g = Grid(4, 2)
        g.set((0, 1), CellType.LOW_BUILDING); g.set((0, 2), CellType.LOW_BUILDING)
        self.assertEqual(astar(g, (0, 0), (0, 3)).cost, 5)

    def test_optimal_on_default_city(self):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS).grid
        r = astar(g, g.start, g.destination)
        self.assertTrue(r.found)
        self.assertAlmostEqual(r.cost, dijkstra_cost(g, g.start, g.destination))
        for a, b in zip(r.path, r.path[1:]):
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)
            self.assertTrue(g.is_passable(b))

    def test_stepwise_matches_instant(self):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS).grid
        s = AStar(g, g.start, g.destination)
        steps = 0
        while not s.done:
            s.step(); steps += 1
        self.assertEqual(s.result.cost, astar(g, g.start, g.destination).cost)
        self.assertEqual(steps, s.result.nodes_explored)


if __name__ == "__main__":
    unittest.main()
