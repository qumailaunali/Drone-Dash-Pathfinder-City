import unittest
import config as C
from environment.grid import CellType
from environment.map_manager import build_default_city
from environment.map_editor import MapEditor


class EditorTests(unittest.TestCase):
    def setUp(self):
        self.layout = build_default_city(C.GRID_COLS, C.GRID_ROWS)
        self.ed = MapEditor(self.layout)
        self.g = self.layout.grid
        self.free = next(c for c in [(r, k) for r in range(self.g.rows) for k in range(self.g.cols)]
                         if self.g.get(c) == CellType.EMPTY)

    def test_place_and_undo(self):
        ok, _ = self.ed.apply(self.free, "tall")
        self.assertTrue(ok)
        self.assertEqual(self.g.get(self.free), CellType.BUILDING)
        self.assertTrue(self.ed.undo())
        self.assertEqual(self.g.get(self.free), CellType.EMPTY)

    def test_cannot_cover_pad_or_drop(self):
        self.assertFalse(self.ed.apply(self.g.start, "nofly")[0])
        self.assertFalse(self.ed.apply(self.g.destination, "erase")[0])

    def test_move_pad_and_undo(self):
        old = self.g.start
        self.assertTrue(self.ed.apply(self.free, "pad")[0])
        self.assertEqual(self.g.start, self.free)
        self.assertEqual(self.g.get(old), CellType.EMPTY)
        self.ed.undo()
        self.assertEqual(self.g.start, old)
        self.assertEqual(self.g.get(self.free), CellType.EMPTY)

    def test_pad_needs_free_cell(self):
        b = self.g.cells_of_type(CellType.BUILDING)[0]
        self.assertFalse(self.ed.apply(b, "pad")[0])

    def test_route_detection(self):
        self.assertTrue(self.ed.route_exists())
        s = self.g.start
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            n = (s[0] + dr, s[1] + dc)
            if self.g.in_bounds(n):
                self.ed.apply(n, "erase"); self.ed.apply(n, "nofly")
        self.assertFalse(self.ed.route_exists())


if __name__ == "__main__":
    unittest.main()
