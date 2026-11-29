"""CLASSROOM: a tiny puzzle with big cells to explain each algorithm step by step.

A*  - every visited cell shows g (top-left), h (top-right) and f (centre),
      an arrow to its parent, and the side table lists the open set sorted by f.
SA  - shows the route being tried, the piece that changed, and the live
      acceptance maths  P = e^(-delta / T).
GA  - shows the population, crossover join points, mutations and a ranked list.
"""
import math
import pygame
import config as C
from config import PAL
from core.scene import Scene
from algorithms.astar import AStar
from algorithms.simulated_annealing import SimulatedAnnealing
from algorithms.genetic_algorithm import GeneticAlgorithm
from environment.grid import Grid, CellType
from gui import font
from gui.battle import ALGO_COLORS, ALGO_NAMES
from gui.widgets import Button, draw_panel

PUZZLES = [
    ("THE WALL", ["S..#.....",
                  "...#..L..",
                  "...#..L..",
                  "...#.....",
                  "......##.",
                  "..LL....G"]),
    ("ROOFTOP SHORTCUT?", ["S.L......",
                          "..L.###..",
                          "..L...#..",
                          "..LLL.#..",
                          "......#..",
                          "####....G"]),
    ("NO WAY THROUGH", ["S...#....",
                       "....#....",
                       "....#..G.",
                       "....#....",
                       "....#....",
                       "....#...."]),
]
CODES = {"#": CellType.BUILDING, "L": CellType.LOW_BUILDING, "S": CellType.START, "G": CellType.DESTINATION}
AUTO_RATE = {"A*": 2.5, "SA": 18, "GA": 2.0}          # steps per second in AUTO mode
CELL = 84
MAP = pygame.Rect(24, 78, 9 * CELL, 6 * CELL)
SIDE = pygame.Rect(800, 78, 456, 576)


def build_puzzle(rows):
    g = Grid(len(rows[0]), len(rows))
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in CODES:
                g.set((r, c), CODES[ch])
    return g


class ClassroomScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.return_to, self.algo, self.puzzle = "menu", "A*", 0
        self.auto, self.t, self._acc = False, 0.0, 0.0
        y = 606
        self.step_btn = Button(game, (24, y, 140, 48), "STEP", self.step, "right", PAL.YELLOW)
        self.auto_btn = Button(game, (176, y, 140, 48), "AUTO", self.toggle_auto, "play", PAL.MINT)
        self.buttons = [
            self.step_btn, self.auto_btn,
            Button(game, (328, y, 140, 48), "RESET", self.reset, "reset", PAL.CORAL),
            Button(game, (480, y, 148, 48), "PUZZLE", self.next_puzzle, "grid", PAL.SKY),
            Button(game, (640, y, 140, 48), "BACK", self.back, "left", PAL.PINK),
        ]
        self.tabs = {}
        for i, key in enumerate(("A*", "SA", "GA")):
            self.tabs[key] = Button(game, (SIDE.x + 160 + i * 100, 18, 90, 42), key, lambda k=key: self.set_algo(k),
                                    None, ALGO_COLORS[key], sound="select")
        self.reset()

    # ---------------- control ----------------
    def on_enter(self, return_to="menu", **_):
        self.return_to = return_to
        self.reset()

    def back(self):
        self.game.change_scene(self.return_to)

    def set_algo(self, key):
        self.algo = key
        self.reset()

    def next_puzzle(self):
        self.puzzle = (self.puzzle + 1) % len(PUZZLES)
        self.reset()

    def toggle_auto(self):
        self.auto = not self.auto

    def reset(self):
        self.grid = build_puzzle(PUZZLES[self.puzzle][1])
        g = self.grid
        if self.algo == "A*":
            self.planner = AStar(g, g.start, g.destination)
        elif self.algo == "SA":
            self.planner = SimulatedAnnealing(g, g.start, g.destination, t0=6.0, alpha=0.97, max_iter=250)
        else:
            self.planner = GeneticAlgorithm(g, g.start, g.destination, pop_size=16, generations=30, patience=10)
        self.steps, self.auto, self._acc = 0, False, 0.0

    def step(self):
        if not self.planner.done:
            self.planner.step()
            self.steps += 1
            self.game.audio.play("move")
            if self.planner.done:
                self.game.audio.play("bonus" if self.planner.result.found else "fail")
                self.auto = False

    # ---------------- loop ----------------
    def handle_event(self, e):
        for b in self.buttons + list(self.tabs.values()):
            if b.handle(e):
                return
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k in (pygame.K_n, pygame.K_RIGHT):
                self.step()
            elif k == pygame.K_SPACE:
                self.toggle_auto()
            elif k == pygame.K_r:
                self.reset()
            elif k == pygame.K_p:
                self.next_puzzle()
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.set_algo(("A*", "SA", "GA")[k - pygame.K_1])
            elif k == pygame.K_ESCAPE:
                self.back()

    def update(self, dt):
        self.t += dt
        if self.auto and not self.planner.done:
            self._acc += dt * AUTO_RATE[self.algo]
            while self._acc >= 1 and not self.planner.done:
                self._acc -= 1
                self.step()
        self.auto_btn.text, self.auto_btn.icon = ("PAUSE", "pause") if self.auto else ("AUTO", "play")
        self.step_btn.enabled = not self.planner.done
        for key, b in self.tabs.items():
            b.focus = key == self.algo
        for b in self.buttons + list(self.tabs.values()):
            b.update(dt)

    # ---------------- drawing ----------------
    def center(self, cell):
        return MAP.x + cell[1] * CELL + CELL // 2, MAP.y + cell[0] * CELL + CELL // 2

    def draw(self, surf):
        self.game.background.draw(surf)
        dim = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
        dim.fill((20, 23, 46, 150))
        surf.blit(dim, (0, 0))
        font.draw(surf, "CLASSROOM", (24, 18), 5, PAL.YELLOW, outline=PAL.INK, shadow=PAL.INK)
        font.draw(surf, f"PUZZLE {self.puzzle + 1}: {PUZZLES[self.puzzle][0]}", (330, 30), 2, PAL.CREAM, shadow=PAL.INK)
        font.draw(surf, "ALGORITHM:", (SIDE.x, 32), 2, PAL.SKY_LIGHT)
        pygame.draw.rect(surf, PAL.INK, MAP.inflate(12, 12), border_radius=10)
        self._draw_cells(surf)
        self._draw_overlay(surf)
        self._draw_side(surf)
        for b in self.buttons + list(self.tabs.values()):
            if b.focus:
                pygame.draw.rect(surf, PAL.WHITE, b.rect.inflate(8, 10).move(0, int(b.lift)), 3, border_radius=10)
            b.draw(surf)
        font.draw(surf, "N/STEP   SPACE AUTO   R RESET   P PUZZLE   1-3 ALGORITHM   ESC BACK",
                  (24, 684), 2, PAL.SKY_LIGHT)

    def _draw_cells(self, surf):
        g = self.grid
        for r in range(g.rows):
            for c in range(g.cols):
                t = g.get((r, c))
                rect = pygame.Rect(MAP.x + c * CELL, MAP.y + r * CELL, CELL - 3, CELL - 3)
                col = {CellType.BUILDING: PAL.NAVY3, CellType.LOW_BUILDING: PAL.PINK,
                       CellType.START: PAL.GREEN_OK, CellType.DESTINATION: PAL.CORAL}.get(t, PAL.PLAZA)
                pygame.draw.rect(surf, col, rect, border_radius=6)
                if t == CellType.BUILDING:
                    font.draw(surf, "WALL", rect.center, 2, PAL.SKY_LIGHT, "center")
                elif t == CellType.LOW_BUILDING:
                    font.draw(surf, "ROOF", (rect.centerx, rect.bottom - 6), 1, PAL.INK, "midbottom")
                    font.draw(surf, "2.5", (rect.right - 5, rect.y + 5), 1, PAL.INK, "topright")
                elif t == CellType.START:
                    font.draw(surf, "S", (rect.x + 8, rect.y + 6), 2, PAL.INK)
                elif t == CellType.DESTINATION:
                    font.draw(surf, "G", (rect.x + 8, rect.y + 6), 2, PAL.WHITE)

    def _draw_overlay(self, surf):
        p = self.planner
        if isinstance(p, AStar):
            tint = pygame.Surface((CELL - 3, CELL - 3), pygame.SRCALPHA)
            for cells, col in ((p.closed_set, PAL.PURPLE + (130,)), (p.open_set, PAL.YELLOW + (150,))):
                tint.fill(col)
                for n in cells:
                    surf.blit(tint, (MAP.x + n[1] * CELL, MAP.y + n[0] * CELL))
            for n in p.g:                                     # parent arrows + g, h, f numbers
                x, y = self.center(n)
                if n in p.came_from:
                    px, py = self.center(p.came_from[n])
                    dx, dy = (px - x) / CELL, (py - y) / CELL         # unit direction to the parent
                    a, b = (x + dx * 30, y + dy * 30), (x + dx * 44, y + dy * 44)
                    pygame.draw.line(surf, PAL.INK, a, b, 4)               # short arrow at the cell edge
                    pygame.draw.circle(surf, PAL.INK, (int(b[0]), int(b[1])), 4)
                g_, h_ = p.g[n], p.h(n, p.goal)
                font.draw(surf, f"{g_:g}", (x - CELL // 2 + 6, y - CELL // 2 + 5), 2, PAL.NAVY2)
                font.draw(surf, f"{h_:g}", (x + CELL // 2 - 9, y - CELL // 2 + 5), 2, PAL.CORAL, "topright")
                font.draw(surf, f"{g_ + h_:g}", (x - 2, y + 8), 3, PAL.INK, "center")
            if p.current and not p.done:
                cr = pygame.Rect(MAP.x + p.current[1] * CELL, MAP.y + p.current[0] * CELL, CELL - 3, CELL - 3)
                pygame.draw.rect(surf, PAL.WHITE, cr.inflate(4, 4), 5, border_radius=8)
            if p.done and p.result.found:
                self._line(surf, p.result.path, PAL.TURQUOISE, 9)
            return
        ov = p.overlay()
        if p.done and p.result and p.result.found:
            self._line(surf, p.result.path, PAL.TURQUOISE, 9)
            return
        for kind, path in ov.get("paths", []):
            if kind == "population":
                self._line(surf, path, PAL.PINK, 3, outline=False)
        for kind, path in ov.get("paths", []):
            if kind != "population":
                self._line(surf, path, PAL.ORANGE if kind == "current" else PAL.TURQUOISE, 7 if kind == "best" else 5)
        blink = int(self.t * 5) % 2 == 0
        for n in ov.get("removed", ()):
            x, y = self.center(n)
            pygame.draw.line(surf, PAL.RED, (x - 16, y - 16), (x + 16, y + 16), 5)
            pygame.draw.line(surf, PAL.RED, (x + 16, y - 16), (x - 16, y + 16), 5)
        for n in ov.get("flash", ()):
            if blink:
                r = pygame.Rect(MAP.x + n[1] * CELL, MAP.y + n[0] * CELL, CELL - 3, CELL - 3)
                pygame.draw.rect(surf, PAL.YELLOW, r, 5, border_radius=8)
        for n in ov.get("mutated", ()):
            pygame.draw.circle(surf, PAL.INK, self.center(n), 10)
            pygame.draw.circle(surf, PAL.PURPLE, self.center(n), 8)
        for n in ov.get("joins", ()):
            x, y = self.center(n)
            pygame.draw.polygon(surf, PAL.INK, [(x, y - 15), (x + 15, y), (x, y + 15), (x - 15, y)])
            pygame.draw.polygon(surf, PAL.WHITE, [(x, y - 11), (x + 11, y), (x, y + 11), (x - 11, y)])

    def _line(self, surf, path, col, w, outline=True):
        if len(path) < 2:
            return
        pts = [self.center(n) for n in path]
        if outline:
            pygame.draw.lines(surf, PAL.INK, False, pts, w + 4)
        pygame.draw.lines(surf, col, False, pts, w)

    # ---------------- side panel ----------------
    def _draw_side(self, surf):
        p, key = self.planner, self.algo
        draw_panel(surf, SIDE, radius=12)
        x, y = SIDE.x + 16, SIDE.y + 14
        font.draw(surf, ALGO_NAMES[key], (x, y), 3, ALGO_COLORS[key], shadow=PAL.INK)
        unit = {"A*": "NODE", "SA": "ROUTE CHANGE", "GA": "GENERATION"}[key]
        font.draw(surf, f"STEP {self.steps}   (1 STEP = 1 {unit})", (x, y + 32), 2, PAL.SKY_LIGHT)
        head, detail = p.explain()
        if p.done and not p.result.found:
            head, detail = "NO ROUTE FOUND!", ("OPEN SET EMPTY - GOAL UNREACHABLE" if key == "A*" else "RANDOM WALKS NEVER REACHED G")
        box = pygame.Rect(x - 4, y + 58, SIDE.w - 24, 52)
        pygame.draw.rect(surf, PAL.INK, box, border_radius=8)
        font.draw(surf, head, (box.x + 10, box.y + 8), 2, PAL.WHITE)
        font.draw(surf, detail, (box.x + 10, box.y + 30), 2, PAL.PINK)
        y = box.bottom + 16
        if key == "A*":
            self._side_astar(surf, x, y)
        elif key == "SA":
            self._side_sa(surf, x, y)
        else:
            self._side_ga(surf, x, y)

    def _row(self, surf, x, y, label, value, col=PAL.YELLOW):
        font.draw(surf, label, (x, y), 2, PAL.SKY_LIGHT)
        font.draw(surf, str(value), (SIDE.right - 20, y), 2, col, "topright")

    def _side_astar(self, surf, x, y):
        p = self.planner
        font.draw(surf, "OPEN SET - LOWEST F IS PICKED NEXT", (x, y), 2, PAL.CREAM)
        y += 26
        heads = [("CELL", 0), ("G", 150), ("H", 220), ("F", 290)]
        for label, dx in heads:
            font.draw(surf, label, (x + dx, y), 2, PAL.SKY_LIGHT)
        rows = sorted(p.open_set, key=lambda n: (p.f(n), p.h(n, p.goal)))[:9]
        for i, n in enumerate(rows):
            yy = y + 24 + i * 24
            if i == 0 and not p.done:
                pygame.draw.rect(surf, PAL.NAVY3, (x - 6, yy - 4, SIDE.w - 20, 22), border_radius=4)
                font.draw(surf, "NEXT", (SIDE.right - 20, yy), 2, PAL.GREEN_OK, "topright")
            g_, h_ = p.g[n], p.h(n, p.goal)
            for val, dx in ((f"R{n[0]} C{n[1]}", 0), (f"{g_:g}", 150), (f"{h_:g}", 220), (f"{g_ + h_:g}", 290)):
                font.draw(surf, val, (x + dx, yy), 2, PAL.CREAM if dx != 290 else PAL.YELLOW)
        if not rows:
            font.draw(surf, "(EMPTY)", (x, y + 24), 2, PAL.CREAM)
        yy = SIDE.bottom - 92
        self._row(surf, x, yy, "CLOSED (CHECKED)", len(p.closed_set))
        r = p.result
        self._row(surf, x, yy + 24, "PATH COST", f"{r.cost:g}" if (r and r.found) else "-", PAL.GREEN_OK)
        font.draw(surf, "CELL: G TOP-LEFT  H TOP-RIGHT  F MIDDLE", (x, yy + 52), 1, PAL.SKY_LIGHT)

    def _side_sa(self, surf, x, y):
        p = self.planner
        if p.best is None:
            return
        self._row(surf, x, y, "TEMPERATURE T", f"{p.T:.2f}")
        self._row(surf, x, y + 24, "CURRENT COST", f"{p.cur_cost:g}")
        self._row(surf, x, y + 48, "BEST COST", f"{p.best_cost:g}", PAL.GREEN_OK)
        self._row(surf, x, y + 72, "WORSE ROUTES KEPT", p.accepted_worse)
        box = pygame.Rect(x - 4, y + 104, SIDE.w - 24, 84)
        pygame.draw.rect(surf, PAL.INK, box, border_radius=8)
        font.draw(surf, "SHOULD WE KEEP THE NEW ROUTE?", (box.x + 10, box.y + 8), 2, PAL.SKY_LIGHT)
        d = p.last_delta
        if self.steps == 0:
            lines = ["PRESS STEP TO TRY A CHANGE", ""]
        elif d <= 0:
            lines = [f"DELTA = {d:g}  (NOT WORSE)", "ALWAYS KEEP IT!"]
        else:
            lines = [f"DELTA = +{d:g}  (WORSE)",
                     f"P = E^(-{d:g}/{p.T / p.alpha:.2f}) = {p.last_p * 100:.0f}%"]
        font.draw(surf, lines[0], (box.x + 10, box.y + 34), 2, PAL.CREAM)
        font.draw(surf, lines[1], (box.x + 10, box.y + 56), 2, PAL.YELLOW)
        self._graph(surf, pygame.Rect(x - 4, y + 200, SIDE.w - 24, SIDE.bottom - y - 216), p.history, "BEST COST", PAL.ORANGE)

    def _side_ga(self, surf, x, y):
        p = self.planner
        if p.best is None:
            return
        self._row(surf, x, y, "GENERATION", p.generation)
        self._row(surf, x, y + 24, "BEST / AVERAGE", f"{p.best_cost:g} / {p.avg_cost:.1f}")
        font.draw(surf, "POPULATION (CHEAPEST FIRST)", (x, y + 56), 2, PAL.CREAM)
        for i, (cost, path) in enumerate(list(zip(p.costs, p.population))[:7]):
            yy = y + 80 + i * 22
            col = PAL.TURQUOISE if i == 0 else PAL.PINK
            pygame.draw.rect(surf, col, (x, yy + 2, 12, 12), border_radius=2)
            font.draw(surf, f"#{i + 1}  COST {cost:g}  ({len(path) - 1} MOVES)", (x + 20, yy), 2, PAL.CREAM)
        font.draw(surf, "WHITE = CROSSOVER JOIN, PURPLE = MUTATION", (x, y + 240), 1, PAL.SKY_LIGHT)
        self._graph(surf, pygame.Rect(x - 4, y + 256, SIDE.w - 24, SIDE.bottom - y - 272), p.history, "BEST COST", PAL.PINK)

    def _graph(self, surf, box, hist, label, col):
        if box.h < 40:
            return
        pygame.draw.rect(surf, PAL.INK, box, border_radius=8)
        font.draw(surf, label + " OVER TIME", (box.x + 10, box.y + 6), 1, PAL.SKY_LIGHT)
        if len(hist) < 2:
            return
        lo, hi = min(hist), max(hist)
        hi = hi if hi > lo else lo + 1
        plot = box.inflate(-24, -30).move(0, 8)
        pts = [(plot.x + i / (len(hist) - 1) * plot.w, plot.bottom - (v - lo) / (hi - lo) * plot.h) for i, v in enumerate(hist)]
        pygame.draw.lines(surf, col, False, pts, 3)
        font.draw(surf, f"{hi:g}", (box.right - 8, box.y + 6), 1, PAL.CREAM, "topright")
        font.draw(surf, f"{lo:g}", (box.right - 8, box.bottom - 6), 1, PAL.CREAM, "bottomright")
