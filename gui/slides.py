"""Intro slides shown when a game starts (and from the HELP button).
Simple words, one idea per slide, with a close (X) button."""
import math
import pygame
import config as C
from config import PAL
from gui import font, sprites
from gui.widgets import Button, draw_panel

SLIDES = [
    ("SMART DRONE DELIVERY", "project", [
        "AN AI LAB PROJECT: A DRONE MUST DELIVER A PACKAGE",
        "ACROSS A CITY. THE AI FINDS THE BEST (CHEAPEST)",
        "PATH, AND WE COMPARE HOW AI ALGORITHMS DO IT.",
        "",
        "DEVELOPED BY:",
        "QUMAIL AUNALI  -  KIRAN ZEHRA  -  MANAL MUSTAFA",
    ]),
    ("THE MAP AND RULES", "map", [
        "THE CITY IS A GRID OF 30 X 20 CELLS.",
        "ROADS, PARKS, PLAZAS = FREE TO FLY (COST 1).",
        "HOUSES + SHOPS = LOW, FLY OVER THEM (COST 2.5).",
        "TALL BUILDINGS + RED NO-FLY ZONES = BLOCKED.",
        "EVERY MOVE USES BATTERY. 0% = YOU LOSE!",
    ]),
    ("HOW A* FINDS THE PATH", "astar", [
        "A* GIVES EVERY CELL A SCORE:  F = G + H",
        "G = COST TRAVELLED FROM THE START SO FAR",
        "H = GUESS TO THE GOAL (MANHATTAN DISTANCE)",
        "IT ALWAYS CHECKS THE CELL WITH THE LOWEST F FIRST.",
        "YELLOW = WAITING, PURPLE = CHECKED, TEAL = PATH.",
        "THE GUESS NEVER OVERESTIMATES, SO THE PATH IS OPTIMAL.",
    ]),
    ("SIMULATED ANNEALING", "sa", [
        "START WITH A ROUGH RANDOM ROUTE, THEN KEEP CHANGING",
        "A SMALL PIECE OF IT. BETTER? KEEP IT. WORSE? KEEP IT",
        "ONLY SOMETIMES - LIKELY WHEN HOT, RARELY WHEN COLD.",
        "TEMPERATURE DROPS EVERY STEP (LIKE COOLING METAL).",
        "ORANGE = ROUTE BEING TRIED, TEAL = BEST SO FAR.",
    ]),
    ("GENETIC ALGORITHM", "ga", [
        "A POPULATION OF 30 RANDOM ROUTES EVOLVES.",
        "CHEAPEST ROUTES ARE PARENTS (SELECTION). TWO PARENTS",
        "JOIN AT A SHARED CELL (CROSSOVER). SOME CHILDREN GET",
        "A RANDOM CHANGE (MUTATION). REPEAT FOR GENERATIONS.",
        "PINK = POPULATION, TEAL = FITTEST ROUTE.",
    ]),
    ("ALGORITHM BATTLE", "battle", [
        "PRESS BATTLE (OR C): A*, SA AND GA SEARCH THE SAME",
        "ROUTE ONE AFTER ANOTHER. THEN A TABLE COMPARES COST,",
        "CELLS/ROUTES CHECKED AND TIME, AND A GRAPH SHOWS HOW",
        "EACH ONE IMPROVED. A* IS EXACT, SA AND GA ARE CLEVER",
        "RANDOM SEARCHES. TRY 'TEST 10 CITIES' FOR A FAIR TEST.",
        "CLASSROOM (MENU OR KEY L) EXPLAINS EACH STEP ON A TINY MAP.",
    ]),
    ("MOVING OBSTACLES", "birds", [
        "PRESS THE BIRDS BUTTON (OR B) TO TURN THEM ON.",
        "BIRDS AND OTHER DRONES BLOCK THE CELL THEY ARE IN",
        "(RED CELLS). THE DRONE LOOKS 2 CELLS AHEAD - IF THE",
        "ROUTE IS BLOCKED, A* RE-PLANS A NEW PATH FROM WHERE",
        "IT IS. GETTING HIT COSTS 4% BATTERY!",
    ]),
    ("BUILD YOUR OWN CITY", "editor", [
        "PRESS EDIT (OR E) TO CHANGE THE MAP.",
        "PICK A TOOL (KEYS 1-6): TALL, LOW, NO-FLY,",
        "ERASE, PAD (START) OR DROP (GOAL).",
        "CLICK OR DRAG TO PAINT, RIGHT-CLICK TO ERASE.",
        "CTRL+Z = UNDO.  PRESS E AGAIN WHEN DONE.",
    ]),
    ("HOW TO WIN", "win", [
        "1. PICK AN ALGORITHM (1-3), PRESS F TO SEARCH.",
        "   (PRESS N TO WATCH IT ONE STEP AT A TIME)",
        "2. PRESS F AGAIN - THE DRONE FLIES THE ROUTE.",
        "3. DELIVER, THEN RETURN TO THE PAD = YOU WIN!",
        "MORE BATTERY LEFT = MORE STARS.",
    ]),
]


class SlideDialog:
    """Multi-page intro with BACK / NEXT, page dots and a close (X) button."""

    def __init__(self, game, scene, on_close):
        self.game, self.scene, self.on_close = game, scene, on_close
        self.page, self.t = 0, 0.0
        self.rect = pygame.Rect(0, 0, 820, 560)
        self.rect.center = (C.MAP_X + C.MAP_W // 2, C.MAP_Y + C.MAP_H // 2)
        r = self.rect
        self.close_btn = Button(game, (r.right - 58, r.y + 12, 44, 40), "", on_close, "exit", PAL.CORAL)
        self.back_btn = Button(game, (r.x + 30, r.bottom - 66, 170, 48), "BACK", lambda: self.go(-1), "left", PAL.SKY)
        self.next_btn = Button(game, (r.right - 200, r.bottom - 66, 170, 48), "NEXT", lambda: self.go(1), "right", PAL.YELLOW)
        self.buttons = [self.close_btn, self.back_btn, self.next_btn]

    def go(self, d):
        if self.page + d >= len(SLIDES):
            self.on_close()
            return
        self.page = max(0, self.page + d)
        self.t = 0.0

    def handle(self, e):
        for b in self.buttons:
            if b.enabled and b.handle(e):
                return True
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_SPACE):
                self.game.audio.play("click")
                self.go(1)
            elif e.key == pygame.K_LEFT and self.page > 0:
                self.game.audio.play("click")
                self.go(-1)
            elif e.key == pygame.K_ESCAPE:
                self.game.audio.play("click")
                self.on_close()
        return True                      # modal: swallow everything

    def update(self, dt):
        self.t += dt
        self.back_btn.enabled = self.page > 0
        last = self.page == len(SLIDES) - 1
        self.next_btn.text, self.next_btn.icon = ("START!", "play") if last else ("NEXT", "right")
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        dim.fill((20, 23, 46, 160))
        surf.blit(dim, (C.MAP_X, C.MAP_Y))
        r = self.rect
        draw_panel(surf, r, radius=16)
        title, art, lines = SLIDES[self.page]
        font.draw(surf, f"{self.page + 1} / {len(SLIDES)}", (r.x + 24, r.y + 24), 2, PAL.SKY_LIGHT)
        font.draw(surf, title, (r.centerx, r.y + 46), 4, PAL.YELLOW, "center", outline=PAL.INK, shadow=PAL.INK)
        art_r = pygame.Rect(r.x + 40, r.y + 84, r.w - 80, 170)
        pygame.draw.rect(surf, PAL.INK, art_r.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surf, PAL.SKY, art_r, border_radius=10)
        self._art(surf, art, art_r)
        for i, ln in enumerate(lines):
            col = PAL.YELLOW if ln.endswith(":") else PAL.CREAM
            font.draw(surf, ln, (r.centerx, r.y + 280 + i * 26), 2, col, "center")
        for i in range(len(SLIDES)):
            col = PAL.YELLOW if i == self.page else PAL.NAVY3
            pygame.draw.rect(surf, col, (r.centerx - len(SLIDES) * 12 + i * 24, r.bottom - 50, 14, 14), border_radius=3)
        for b in self.buttons:
            b.draw(surf)

    def _art(self, surf, kind, r):
        t = self.t
        cx, cy = r.center
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        if kind in ("project", "win"):
            img = sprites.drone(skin, 5, int(t * 30), blink=(t % 3) < 0.12, carrying=kind == "project", happy=kind == "win")
            surf.blit(img, img.get_rect(center=(cx, cy + math.sin(t * 3) * 8)))
            if kind == "win":
                ic = font.icon("star", 5, PAL.YELLOW)
                for x in (cx - 200, cx - 140, cx + 140, cx + 200):
                    surf.blit(ic, ic.get_rect(center=(x, cy + math.sin(t * 4 + x) * 6)))
        elif kind == "map":
            rend, g = self.scene.renderer, self.scene.sim.grid
            items = [(g.start, "PAD"), (g.destination, "DROP")]
            for ty, lab in ((6, "LOW"), (1, "TALL"), (2, "NO-FLY")):
                cells = g.cells_of_type(ty)
                if cells:
                    items.append((cells[len(cells) // 2], lab))
            x = cx - len(items) * 70 + 20
            for cell, lab in items:
                tile = rend.static.subsurface((cell[1] * rend.c, cell[0] * rend.c, rend.c, rend.c))
                big = pygame.transform.scale(tile, (rend.c * 3, rend.c * 3))
                pygame.draw.rect(surf, PAL.INK, (x - 3, r.y + 17, big.get_width() + 6, big.get_height() + 6), border_radius=6)
                surf.blit(big, (x, r.y + 20))
                font.draw(surf, lab, (x + big.get_width() // 2, r.y + 146), 2, PAL.INK, "center")
                x += 140
        elif kind == "astar":
            n, s = 9, 30
            ox, oy = cx - 300, cy - 2 * s
            walls = {(0, 4), (1, 4), (2, 4)}
            path = [(1, 0), (1, 1), (1, 2), (1, 3), (2, 3), (3, 3), (3, 4), (3, 5), (2, 5), (1, 5), (1, 6), (1, 7), (1, 8)]
            shown = int(t * 4) % (len(path) + 6)
            for i in range(4):
                for j in range(n):
                    col = PAL.NAVY3 if (i, j) in walls else PAL.PLAZA
                    if (i, j) in path[:shown]:
                        col = PAL.TURQUOISE
                    pygame.draw.rect(surf, col, (ox + j * s, oy + i * s, s - 3, s - 3), border_radius=4)
            pygame.draw.rect(surf, PAL.GREEN_OK, (ox, oy + s, s - 3, s - 3), border_radius=4)
            pygame.draw.rect(surf, PAL.CORAL, (ox + 8 * s, oy + s, s - 3, s - 3), border_radius=4)
            box = pygame.Rect(cx + 60, cy - 50, 220, 100)
            pygame.draw.rect(surf, PAL.INK, box, border_radius=10)
            font.draw(surf, "F = G + H", (box.centerx, box.y + 28), 3, PAL.YELLOW, "center")
            font.draw(surf, "LOWEST F", (box.centerx, box.y + 58), 2, PAL.CREAM, "center")
            font.draw(surf, "IS CHECKED FIRST", (box.centerx, box.y + 78), 2, PAL.CREAM, "center")
        elif kind in ("sa", "ga", "battle"):
            from gui.battle import ALGO_COLORS
            if kind == "battle":
                for i, key in enumerate(("A*", "SA", "GA")):
                    b = pygame.Rect(0, 0, 150, 90)
                    b.center = (cx - 190 + i * 190, cy + math.sin(t * 3 + i) * 6)
                    pygame.draw.rect(surf, PAL.INK, b.move(0, 5), border_radius=12)
                    pygame.draw.rect(surf, ALGO_COLORS[key], b, border_radius=12)
                    font.draw(surf, key, b.center, 6, PAL.INK, "center")
                font.draw(surf, "VS", (cx - 95, cy), 3, PAL.INK, "center")
                font.draw(surf, "VS", (cx + 95, cy), 3, PAL.INK, "center")
            else:
                # a cost curve dropping over time
                plot = pygame.Rect(cx - 280, r.y + 24, 560, 120)
                pygame.draw.rect(surf, PAL.INK, plot.inflate(16, 16), border_radius=8)
                col = ALGO_COLORS["SA" if kind == "sa" else "GA"]
                n = int(min(1, (t % 4) / 3) * 60) + 2
                pts = []
                for i in range(n):
                    k = i / 60
                    noise = (math.sin(i * 1.7) * 0.15 * (1 - k)) if kind == "sa" else 0
                    v = 0.1 + 0.85 * math.exp(-4 * k) + noise
                    if kind == "ga":
                        v = 0.1 + 0.85 * math.exp(-4 * (int(k * 12) / 12))      # steps per generation
                    pts.append((plot.x + k * plot.w, plot.bottom - (1 - v) * plot.h * 0 - v * plot.h))
                if len(pts) > 1:
                    pygame.draw.lines(surf, col, False, pts, 3)
                font.draw(surf, "COST", (plot.x + 6, plot.y + 4), 2, PAL.CREAM)
                font.draw(surf, "TEMPERATURE COOLS" if kind == "sa" else "GENERATIONS", (plot.right - 6, plot.bottom - 4), 2, PAL.CREAM, "bottomright")
        elif kind == "birds":
            s = 40
            ox, oy = cx - 5 * s, cy - s
            bx = (t * 1.5) % 7
            for j in range(10):
                for i in range(2):
                    pygame.draw.rect(surf, PAL.PLAZA, (ox + j * s, oy + i * s, s - 3, s - 3), border_radius=4)
            bc = int(round(bx)) + 1
            pygame.draw.rect(surf, PAL.RED, (ox + bc * s, oy, s - 3, s - 3), border_radius=4)
            img = sprites.bird(int(t * 8), 4, PAL.INK)
            surf.blit(img, img.get_rect(center=(ox + (bx + 1.5) * s, oy + s // 2 - 4)))
            d = sprites.drone(skin, 2, int(t * 30), carrying=True)
            surf.blit(d, d.get_rect(center=(ox + 0.5 * s, oy + s + s // 2 - 8)))
            font.draw(surf, "RED = BLOCKED NOW", (cx, oy + 2 * s + 24), 2, PAL.INK, "center")
        elif kind == "editor":
            tools = [("1 TALL", PAL.NAVY3), ("2 LOW", PAL.PINK), ("3 NO-FLY", PAL.RED),
                     ("4 ERASE", PAL.CREAM), ("5 PAD", PAL.TURQUOISE), ("6 DROP", PAL.CORAL)]
            for i, (lab, col) in enumerate(tools):
                b = pygame.Rect(0, 0, 210, 40)
                b.center = (cx - 230 + (i % 3) * 230, cy - 30 + (i // 3) * 60)
                lift = -4 if int(t * 2) % 6 == i else 0
                pygame.draw.rect(surf, PAL.INK, b.move(0, 4), border_radius=8)
                pygame.draw.rect(surf, col, b.move(0, lift), border_radius=8)
                dark = col in (PAL.NAVY3, PAL.RED)
                font.draw(surf, lab, b.move(0, lift).center, 2, PAL.WHITE if dark else PAL.INK, "center")
