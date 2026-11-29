import unittest
from algorithms.benchmark import Benchmark


class BenchmarkTests(unittest.TestCase):
    def test_runs_and_astar_is_reference(self):
        b = Benchmark(30, 20, cities=2, seed=3)
        while not b.done:
            b.step(0.05)
        s = b.summary()
        self.assertEqual(s["A*"]["optimal"], 2)          # A* is exact
        self.assertEqual(s["A*"]["avg_gap"], 0.0)
        for key in ("SA", "GA"):
            self.assertEqual(s[key]["cities"], 2)
            self.assertGreaterEqual(s[key]["avg_gap"], 0.0)   # heuristics never beat the optimum


if __name__ == "__main__":
    unittest.main()
