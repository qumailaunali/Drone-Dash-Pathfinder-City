import unittest
from collections import deque
import config as C
from environment.grid import Grid, CellType
from environment.map_manager import build_default_city
from simulation.simulation import Simulation
from simulation.drone import DroneState


class GridTests(unittest.TestCase):
    def test_start_is_unique(self):
        g = Grid(5, 5)
        g.set((0, 0), CellType.START)
        g.set((2, 2), CellType.START)
        self.assertEqual(g.get((0, 0)), CellType.EMPTY)
        self.assertEqual(g.start, (2, 2))

    def test_passable_and_neighbors(self):
        g = Grid(3, 3)
        g.set((0, 1), CellType.BUILDING)
        g.set((1, 0), CellType.NO_FLY_ZONE)
        self.assertFalse(g.is_passable((0, 1)))
        self.assertFalse(g.is_passable((-1, 0)))
        self.assertEqual(list(g.neighbors((0, 0))), [])
        self.assertEqual(sorted(g.neighbors((1, 1))), [(1, 2), (2, 1)])

    def test_low_building_is_flyable_but_costly(self):
        from environment.obstacles import move_cost
        g = Grid(3, 1)
        g.set((0, 1), CellType.LOW_BUILDING)
        self.assertTrue(g.is_passable((0, 1)))
        self.assertGreater(move_cost(CellType.LOW_BUILDING), move_cost(CellType.EMPTY))

    def test_default_city_is_connected(self):
        g = build_default_city(C.GRID_COLS, C.GRID_ROWS).grid
        seen, q = {g.start}, deque([g.start])
        while q:
            for n in g.neighbors(q.popleft()):
                if n not in seen:
                    seen.add(n)
                    q.append(n)
        self.assertIn(g.destination, seen)


class SimTests(unittest.TestCase):
    def _run(self, sim, t=2.0):
        for _ in range(int(t * 60)):
            sim.update(1 / 60)

    def test_takeoff_and_move(self):
        sim = Simulation()
        s = sim.drone.cell
        d = next(d for d in [(0, 1), (1, 0), (0, -1), (-1, 0)]
                 if sim.grid.is_passable((s[0] + d[0], s[1] + d[1])))
        sim.request_move(d)
        self._run(sim)
        self.assertEqual(sim.drone.cell, (s[0] + d[0], s[1] + d[1]))
        self.assertLess(sim.drone.battery, C.BATTERY_CAPACITY)

    def test_blocked_move(self):
        sim = Simulation()
        sim.drone.state = DroneState.HOVERING
        sim.grid.set((sim.drone.cell[0], sim.drone.cell[1] + 1), CellType.BUILDING)
        sim.request_move((0, 1))
        self.assertEqual(sim.pop_events()[0][0], "blocked")


if __name__ == "__main__":
    unittest.main()
