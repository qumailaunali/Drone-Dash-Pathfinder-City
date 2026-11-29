import unittest
from algorithms.astar import astar
from environment.grid import Grid, CellType
from simulation.hazards import HazardField
from simulation.simulation import Simulation
from simulation.drone import DroneState


class DynamicTests(unittest.TestCase):
    def test_dynamic_cell_blocks_but_keeps_map(self):
        g = Grid(3, 3)
        g.dynamic = {(0, 1)}
        self.assertFalse(g.is_passable((0, 1)))
        self.assertEqual(g.get((0, 1)), CellType.EMPTY)       # the map itself is unchanged
        r = astar(g, (0, 0), (0, 2))
        self.assertNotIn((0, 1), r.path)
        self.assertEqual(r.cost, 4)                           # detour through row 1

    def test_hazards_move_and_occupy_cells(self):
        f = HazardField(20, 30, seed=1)
        for _ in range(300):
            f.update(1 / 30)
        self.assertTrue(f.items)
        self.assertTrue(all(0 <= r < 20 and 0 <= c < 30 for r, c in f.occupied()))

    def test_autopilot_reports_blocked_route(self):
        sim = Simulation()
        sim.drone.state = DroneState.HOVERING
        sim.drone.altitude = 1.0
        s = sim.drone.cell
        path = [s]
        for d in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            n = (s[0] + d[0], s[1] + d[1])
            if sim.grid.is_passable(n):
                path.append(n)
                break
        sim.follow_path(path)
        sim.dynamic = True
        sim.hazards.items = []
        sim.hazards._spawn_timer = 99                         # no random spawns in this test
        from simulation.hazards import Hazard
        sim.hazards.items.append(Hazard("bird", path[1][0], path[1][1], 0, 0, 0))
        sim.update(1 / 60)
        self.assertIn("path_blocked", [n for n, _ in sim.pop_events()])
        self.assertEqual(sim.drone.cell, s)                   # did not fly into the bird


if __name__ == "__main__":
    unittest.main()
