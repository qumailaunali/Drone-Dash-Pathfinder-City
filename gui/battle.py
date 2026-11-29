"""Algorithm Battle results: one table + one convergence graph + a winner banner."""
import math
import pygame
import config as C
from config import PAL
from gui import font, sprites
from gui.widgets import Button, draw_panel

ALGO_COLORS = {"A*": PAL.TURQUOISE, "SA": PAL.ORANGE, "GA": PAL.PINK}
ALGO_NAMES = {"A*": "A* SEARCH", "SA": "SIM. ANNEALING", "GA": "GENETIC ALGO"}


def pick_winner(results):
    """Cheapest route wins; if equal cost, the faster one wins."""
    found = [r for r in results if r["result"].found]
    if not found:
        return None
    return min(found, key=lambda r: (round(r["result"].cost, 6), r["result"].time_ms))


class BattleDialog:
    def __init__(self, game, results, on_fly, on_again, on_close, on_bench=None):
        self.game, self.results, self.t = game, results, 0.0
        self.winner = pick_winner(results)
        costs = [r["result"].cost for r in results if r["result"].found]
        self.best_cost = min(costs) if costs else None
        self.rect = pygame.Rect(0, 0, 900, 600)
        self.rect.center = (C.MAP_X + C.MAP_W // 2, C.MAP_Y + C.MAP_H // 2)
        r = self.rect
        self.close_btn = Button(game, (r.right - 58, r.y + 12, 44, 40), "", on_close, "exit", PAL.CORAL)
        self.fly_btn = Button(game, (r.centerx - 420, r.bottom - 66, 270, 48), "FLY WINNER", on_fly, "play", PAL.YELLOW)
        self.again_btn = Button(game, (r.centerx - 135, r.bottom - 66, 270, 48), "BATTLE AGAIN", on_again, "reset", PAL.SKY)
        self.bench_btn = Button(game, (r.centerx + 150, r.bottom - 66, 270, 48), "TEST 10 CITIES", on_bench, "star", PAL.ORANGE)
        self.fly_btn.enabled = self.winner is not None
        self.buttons = [self.close_btn, self.fly_btn, self.again_btn, self.bench_btn]
        self.on_close = on_close

    def handle(self, e):
        for b in self.buttons:
            if b.enabled and b.handle(e):
                return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_close()
        return True

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        dim.fill((20, 23, 46, 170))
        surf.blit(dim, (C.MAP_X, C.MAP_Y))
        r = self.rect
        draw_panel(surf, r, radius=16)
        font.draw(surf, "ALGORITHM BATTLE", (r.centerx, r.y + 36), 5, PAL.YELLOW, "center", outline=PAL.INK, shadow=PAL.INK)
        font.draw(surf, "SAME CITY, SAME START, SAME GOAL", (r.centerx, r.y + 70), 2, PAL.SKY_LIGHT, "center")
        self._table(surf, pygame.Rect(r.x + 30, r.y + 92, r.w - 60, 150))
        self._graph(surf, pygame.Rect(r.x + 30, r.y + 262, r.w - 60, 170))
        self._verdict(surf, pygame.Rect(r.x + 30, r.y + 446, r.w - 60, 70))
        for b in self.buttons:
            b.draw(surf)

    def _table(self, surf, box):
        cols = [("ALGORITHM", 0), ("COST", 250), ("MOVES", 350), ("CHECKED", 460), ("TIME", 590), ("RESULT", 700)]
        pygame.draw.rect(surf, PAL.INK, box, border_radius=10)
        for label, x in cols:
            font.draw(surf, label, (box.x + 16 + x, box.y + 12), 2, PAL.SKY_LIGHT)
        for i, row in enumerate(self.results):
            y = box.y + 42 + i * 34
            res, key = row["result"], row["short"]
            win = self.winner is row
            if win:
                glow = 120 + int(60 * math.sin(self.t * 5))
                pygame.draw.rect(surf, (glow, glow // 2 + 60, 30), (box.x + 6, y - 6, box.w - 12, 30), 2, border_radius=6)
            pygame.draw.rect(surf, ALGO_COLORS[key], (box.x + 16, y, 16, 16), border_radius=3)
            font.draw(surf, ALGO_NAMES[key], (box.x + 40, y + 1), 2, PAL.WHITE)
            if res.found:
                cells = [f"{res.cost:g}", f"{len(res.path) - 1}",
                         f"{res.nodes_explored} {'NODES' if key == 'A*' else 'ROUTES'}", f"{res.time_ms:.1f}MS"]
                gap = (res.cost - self.best_cost) / self.best_cost * 100 if self.best_cost else 0
                verdict = ("BEST", PAL.GREEN_OK) if gap < 1e-6 else (f"+{gap:.0f}% COST", PAL.ORANGE)
            else:
                cells, verdict = ["-", "-", f"{res.nodes_explored}", f"{res.time_ms:.1f}MS"], ("FAILED", PAL.RED)
            for (label, x), val in zip(cols[1:5], cells):
                font.draw(surf, val, (box.x + 16 + x, y + 1), 2, PAL.CREAM)
            font.draw(surf, verdict[0], (box.x + 16 + cols[5][1], y + 1), 2, verdict[1])
            if win:
                ic = font.icon("star", 2, PAL.YELLOW)
                surf.blit(ic, (box.right - 30, y))

    def _graph(self, surf, box):
        """Best cost found vs. progress of each algorithm (A* has one point: its answer)."""
        pygame.draw.rect(surf, PAL.INK, box, border_radius=10)
        font.draw(surf, "BEST COST FOUND OVER TIME", (box.x + 16, box.y + 10), 2, PAL.SKY_LIGHT)
        plot = pygame.Rect(box.x + 70, box.y + 34, box.w - 100, box.h - 56)
        hist = {r["short"]: r["history"] for r in self.results if r["history"]}
        if not hist:
            return
        lo = min(min(h) for h in hist.values())
        hi = max(max(h) for h in hist.values())
        hi = hi if hi > lo else lo + 1
        surf.fill(PAL.NAVY3, (plot.x, plot.bottom, plot.w, 2))
        surf.fill(PAL.NAVY3, (plot.x - 2, plot.y, 2, plot.h))
        font.draw(surf, f"{hi:g}", (plot.x - 8, plot.y), 2, PAL.CREAM, "topright")
        font.draw(surf, f"{lo:g}", (plot.x - 8, plot.bottom), 2, PAL.CREAM, "bottomright")
        font.draw(surf, "START", (plot.x, plot.bottom + 6), 1, PAL.SKY_LIGHT)
        font.draw(surf, "END   (TIME, LOG SCALE)", (plot.right, plot.bottom + 6), 1, PAL.SKY_LIGHT, "topright")
        reveal = min(1.0, self.t / 1.2)
        # log-scale time axis: SA and GA improve most at the start, so stretch the beginning
        for key, h in sorted(hist.items(), key=lambda kv: kv[0] == "A*"):    # draw A* last (on top)
            ys = lambda v: plot.bottom - (v - lo) / (hi - lo) * plot.h
            if key == "A*":                          # exact answer: a flat dashed line
                y = ys(h[-1])
                for x in range(plot.x, int(plot.x + plot.w * reveal), 14):
                    surf.fill(ALGO_COLORS[key], (x, y - 1, 8, 3))
                continue
            n = max(2, int(len(h) * reveal))
            step = max(1, len(h) // 200)
            lx_ = lambda i: plot.x + math.log1p(i) / math.log1p(len(h) - 1) * plot.w
            pts = [(lx_(i), ys(h[i])) for i in range(0, n, step)] if len(h) > 1 else []
            if len(pts) > 1:
                pygame.draw.lines(surf, ALGO_COLORS[key], False, pts, 3)
        lx = plot.right - 300
        for i, key in enumerate(hist):
            surf.fill(ALGO_COLORS[key], (lx + i * 100, box.y + 14, 14, 6))
            font.draw(surf, key, (lx + i * 100 + 20, box.y + 10), 2, PAL.CREAM)

    def _verdict(self, surf, box):
        w = self.winner
        if w is None:
            font.draw(surf, "NO ALGORITHM FOUND A ROUTE - EDIT THE MAP!", box.center, 3, PAL.RED, "center")
            return
        key = w["short"]
        font.draw(surf, f"WINNER: {ALGO_NAMES[key]}", (box.centerx, box.y + 8), 3, ALGO_COLORS[key],
                  "midtop", outline=PAL.INK)
        if key == "A*":
            msg = "A* IS EXACT - ALWAYS THE CHEAPEST ROUTE, AND IT CHECKS FAR FEWER CELLS."
        else:
            msg = "A HEURISTIC WON THIS TIME - A* MAY HAVE TIED IN COST BUT BEEN SLOWER."
        font.draw(surf, msg, (box.centerx, box.y + 44), 2, PAL.CREAM, "midtop")


class BenchmarkDialog:
    """Runs A*, SA and GA on 10 random cities (a little each frame) and shows averages."""

    def __init__(self, game, on_close, cities=10):
        from algorithms.benchmark import Benchmark
        self.game, self.on_close, self.t, self.cities = game, on_close, 0.0, cities
        self.bench = Benchmark(C.GRID_COLS, C.GRID_ROWS, cities)
        self.rect = pygame.Rect(0, 0, 900, 560)
        self.rect.center = (C.MAP_X + C.MAP_W // 2, C.MAP_Y + C.MAP_H // 2)
        r = self.rect
        self.close_btn = Button(game, (r.right - 58, r.y + 12, 44, 40), "", on_close, "exit", PAL.CORAL)
        self.again_btn = Button(game, (r.centerx - 150, r.bottom - 66, 300, 48), "TEST 10 NEW CITIES", self._again, "reset", PAL.SKY)
        self.buttons = [self.close_btn, self.again_btn]

    def _again(self):
        self.__init__(self.game, self.on_close, self.cities)

    def handle(self, e):
        for b in self.buttons:
            if b.enabled and b.handle(e):
                return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.on_close()
        return True

    def update(self, dt):
        self.t += dt
        was = self.bench.done
        self.bench.step(0.012)                    # ~12 ms of work per frame keeps the game smooth
        if self.bench.done and not was:
            self.game.audio.play("success")
        self.again_btn.enabled = self.bench.done
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        dim.fill((20, 23, 46, 170))
        surf.blit(dim, (C.MAP_X, C.MAP_Y))
        r = self.rect
        draw_panel(surf, r, radius=16)
        font.draw(surf, f"BATTLE: {self.cities} RANDOM CITIES", (r.centerx, r.y + 36), 4, PAL.YELLOW, "center",
                  outline=PAL.INK, shadow=PAL.INK)
        font.draw(surf, "EACH CITY: SAME START AND GOAL FOR ALL 3.  A* COST = THE BEST POSSIBLE.",
                  (r.centerx, r.y + 68), 2, PAL.SKY_LIGHT, "center")
        b = self.bench
        if not b.done:
            bar = pygame.Rect(r.x + 80, r.centery - 20, r.w - 160, 34)
            pygame.draw.rect(surf, PAL.INK, bar.inflate(6, 6), border_radius=10)
            pygame.draw.rect(surf, PAL.NAVY3, bar, border_radius=8)
            fill = bar.copy(); fill.w = int(bar.w * b.progress)
            if fill.w > 4:
                pygame.draw.rect(surf, ALGO_COLORS[b.current], fill, border_radius=8)
            font.draw(surf, f"CITY {b.city_i + 1}/{self.cities}:  {ALGO_NAMES[b.current]} IS SEARCHING...",
                      (r.centerx, bar.y - 30), 2, PAL.CREAM, "center")
            font.draw(surf, f"{int(b.progress * 100)}%", bar.center, 2, PAL.WHITE, "center")
        else:
            self._results(surf, r)
        for btn in self.buttons:
            btn.draw(surf)

    def _results(self, surf, r):
        s = self.bench.summary()
        box = pygame.Rect(r.x + 30, r.y + 92, r.w - 60, 150)
        pygame.draw.rect(surf, PAL.INK, box, border_radius=10)
        cols = [("ALGORITHM", 0), ("FOUND BEST", 230), ("AVG EXTRA", 400), ("AVG CHECKED", 540), ("AVG TIME", 710)]
        for label, x in cols:
            font.draw(surf, label, (box.x + 16 + x, box.y + 12), 2, PAL.SKY_LIGHT)
        for i, key in enumerate(("A*", "SA", "GA")):
            v, y = s[key], box.y + 44 + i * 34
            pygame.draw.rect(surf, ALGO_COLORS[key], (box.x + 16, y, 16, 16), border_radius=3)
            font.draw(surf, ALGO_NAMES[key], (box.x + 40, y + 1), 2, PAL.WHITE)
            ok = v["optimal"] == v["cities"]
            font.draw(surf, f"{v['optimal']}/{v['cities']}", (box.x + 16 + 230, y + 1), 2, PAL.GREEN_OK if ok else PAL.ORANGE)
            font.draw(surf, f"+{v['avg_gap']:.1f}%", (box.x + 16 + 400, y + 1), 2, PAL.GREEN_OK if v["avg_gap"] < 1e-9 else PAL.ORANGE)
            unit = "NODES" if key == "A*" else "ROUTES"
            font.draw(surf, f"{v['avg_work']:.0f} {unit}", (box.x + 16 + 540, y + 1), 2, PAL.CREAM)
            font.draw(surf, f"{v['avg_time']:.1f}MS", (box.x + 16 + 710, y + 1), 2, PAL.CREAM)
        # bar chart: how often each algorithm found the best route
        chart = pygame.Rect(r.x + 30, r.y + 256, r.w - 60, 150)
        pygame.draw.rect(surf, PAL.INK, chart, border_radius=10)
        font.draw(surf, "HOW OFTEN DID IT FIND THE BEST ROUTE?", (chart.x + 16, chart.y + 10), 2, PAL.SKY_LIGHT)
        grow = min(1.0, self.t * 1.5)
        for i, key in enumerate(("A*", "SA", "GA")):
            v = s[key]
            y = chart.y + 40 + i * 34
            font.draw(surf, key, (chart.x + 16, y + 4), 2, ALGO_COLORS[key])
            full = chart.w - 160
            surf.fill(PAL.NAVY3, (chart.x + 70, y, full, 24))
            w = int(full * v["optimal"] / max(1, v["cities"]) * grow)
            if w:
                surf.fill(ALGO_COLORS[key], (chart.x + 70, y, w, 24))
            font.draw(surf, f"{v['optimal'] * 100 // max(1, v['cities'])}%", (chart.right - 16, y + 4), 2, PAL.CREAM, "topright")
        a, sa, ga = s["A*"], s["SA"], s["GA"]
        faster = min(sa["avg_time"], ga["avg_time"]) / max(a["avg_time"], 1e-6)
        msg = (f"A* IS EXACT (ALWAYS THE BEST ROUTE) AND WAS ABOUT {faster:.0f}X FASTER. "
               f"SA FOUND THE BEST ROUTE {sa['optimal']}/{sa['cities']} TIMES, GA {ga['optimal']}/{ga['cities']} TIMES.")
        for i, line in enumerate(font.wrap(msg, 2, r.w - 80)):
            font.draw(surf, line, (r.centerx, r.y + 420 + i * 22), 2, PAL.CREAM, "center")
