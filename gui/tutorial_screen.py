"""How to Play: illustrated pages. Pages are data, so later phases just append new ones."""
import math
import pygame
import config as C
from config import PAL
from core.scene import Scene
from gui import font, sprites
from gui.widgets import Button, draw_panel

PAGES = [
    ("WELCOME, PILOT!", "drone",
     "YOU RUN A TINY DRONE DELIVERY SERVICE. YOUR DRONE PICKS UP PACKAGES AT THE PAD "
     "AND DELIVERS THEM ACROSS A BUSY CITY. SOON IT WILL PLAN ITS OWN ROUTES USING AI!"),
    ("TEST FLIGHT", "keys",
     "USE THE ARROW KEYS OR WASD TO FLY ONE CELL AT A TIME. THE DRONE TAKES OFF BY ITSELF. "
     "REACH THE RED DROP ZONE TO DELIVER, THEN FLY BACK TO THE PAD TO RELOAD AND RECHARGE."),
    ("THE CITY MAP", "legend",
     "THE CITY IS A 30 X 20 GRID. ROADS, PARKS AND PLAZAS ARE OPEN SKY. HOUSES AND SHOPS ARE LOW: "
     "YOU CAN FLY OVER THEM, BUT CLIMBING COSTS 2.5X BATTERY. OFFICES, TOWERS AND FACTORIES ARE TOO "
     "TALL, AND STRIPED NO-FLY ZONES ARE FORBIDDEN. CLICK ANY CELL TO INSPECT IT."),
    ("MAP EDITOR", "editor",
     "PRESS EDIT (OR E) TO BUILD YOUR OWN CITY. PICK A TOOL WITH 1-6: TALL BUILDING, LOW BUILDING, "
     "NO-FLY ZONE, ERASE, PAD OR DROP ZONE. CLICK OR DRAG TO PAINT, RIGHT-CLICK TO ERASE, CTRL+Z TO "
     "UNDO. THE EDITOR WARNS YOU IF THE DROP ZONE CAN NO LONGER BE REACHED."),
    ("BATTERY", "battery",
     "EVERY CELL YOU FLY USES BATTERY, AND CARRYING A PACKAGE USES MORE. BELOW 25% YOU GET A "
     "WARNING. AT 0% THE DRONE LANDS - PRESS RESET. LANDING ON THE PAD RECHARGES IT."),
    ("THE AI BRAIN", "ai",
     "THREE AI ALGORITHMS FIND THE ROUTE. A* EXPANDS THE CELL WITH THE LOWEST F = G + H AND IS "
     "ALWAYS OPTIMAL. SIMULATED ANNEALING IMPROVES ONE ROUTE WHILE COOLING DOWN. THE GENETIC "
     "ALGORITHM EVOLVES A POPULATION OF ROUTES. PRESS C IN GAME FOR THE ALGORITHM BATTLE!"),
]


class TutorialScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.page, self.t, self.return_to = 0, 0.0, "menu"
        self.panel = pygame.Rect(0, 0, 1000, 560)
        self.panel.center = (C.SCREEN_W // 2, C.SCREEN_H // 2)
        p = self.panel
        self.prev = Button(game, (p.x + 40, p.bottom - 36, 180, 52), "PREV", lambda: self._go(-1), "left", PAL.SKY)
        self.next = Button(game, (p.right - 220, p.bottom - 36, 180, 52), "NEXT", lambda: self._go(1), "right", PAL.YELLOW)
        self.back = Button(game, (p.centerx - 90, p.bottom - 36, 180, 52), "BACK", self._back, "exit", PAL.CORAL)
        self.buttons = [self.prev, self.next, self.back]

    def _go(self, d):
        self.page = max(0, min(len(PAGES) - 1, self.page + d))
        self.t = 0.0

    def _back(self):
        self.game.change_scene(self.return_to)

    def on_enter(self, return_to="menu", **_):
        self.return_to, self.page, self.t = return_to, 0, 0.0

    def handle_event(self, e):
        for b in self.buttons:
            if b.enabled and b.handle(e):
                return
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_RIGHT:
                self.game.audio.play("click"); self._go(1)
            elif e.key == pygame.K_LEFT:
                self.game.audio.play("click"); self._go(-1)
            elif e.key == pygame.K_ESCAPE:
                self._back()

    def update(self, dt):
        self.t += dt
        self.prev.enabled = self.page > 0
        self.next.enabled = self.page < len(PAGES) - 1
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        self.game.background.draw(surf)
        p = self.panel
        draw_panel(surf, p, radius=16)
        title, art, text = PAGES[self.page]
        font.draw(surf, "HOW TO PLAY", (p.centerx, p.y + 32), 3, PAL.SKY_LIGHT, "center")
        font.draw(surf, title, (p.centerx, p.y + 76), 5, PAL.YELLOW, "center", outline=PAL.INK)
        art_r = pygame.Rect(p.x + 40, p.y + 120, 400, 320)
        pygame.draw.rect(surf, PAL.INK, art_r.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surf, PAL.SKY, art_r, border_radius=10)
        self._art(surf, art, art_r)
        for i, line in enumerate(font.wrap(text, 2, 480)):
            font.draw(surf, line, (p.x + 480, p.y + 140 + i * 28), 2, PAL.CREAM, shadow=PAL.INK)
        for i in range(len(PAGES)):
            col = PAL.YELLOW if i == self.page else PAL.NAVY3
            pygame.draw.rect(surf, col, (p.centerx - len(PAGES) * 12 + i * 24, p.bottom - 82, 14, 14), border_radius=3)
        for b in self.buttons:
            b.draw(surf)

    def _art(self, surf, kind, r):
        t = self.t
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        cx, cy = r.center
        if kind == "drone":
            img = sprites.drone(skin, 8, int(t * 30), blink=(t % 3) < 0.12, carrying=True)
            surf.blit(img, img.get_rect(center=(cx, cy + math.sin(t * 3) * 10)))
        elif kind == "keys":
            for (dx, dy), lab in [((0, -1), "W"), ((-1, 0), "A"), ((0, 0), "S"), ((1, 0), "D")]:
                k = pygame.Rect(0, 0, 64, 60)
                k.center = (cx + dx * 72, cy + 70 + dy * 68)
                press = int(t * 2) % 4 == [(0, -1), (1, 0), (0, 0), (-1, 0)].index((dx, dy))
                k.y += 4 if press else 0
                pygame.draw.rect(surf, PAL.INK, k.move(0, 6 - (4 if press else 0)), border_radius=8)
                pygame.draw.rect(surf, PAL.YELLOW if press else PAL.CREAM, k, border_radius=8)
                font.draw(surf, lab, k.center, 4, PAL.INK, "center")
            img = sprites.drone(skin, 4, int(t * 30), carrying=True)
            surf.blit(img, img.get_rect(center=(cx, r.y + 70 + math.sin(t * 4) * 6)))
        elif kind == "legend":
            gs = self.game.scenes["game"]
            g, rend = gs.sim.grid, gs.renderer
            items = [(g.start, "PAD"), (g.destination, "DROP")]
            items += [(g.cells_of_type(ty)[0], lab) for ty, lab in [(6, "LOW"), (2, "NO-FLY")] if g.cells_of_type(ty)]
            for i, (cell, lab) in enumerate(items):
                x, y = r.x + 70 + (i % 2) * 190, r.y + 22 + (i // 2) * 150
                tile = rend.static.subsurface((cell[1] * rend.c, max(0, cell[0] * rend.c - 10), rend.c, rend.c + 10))
                big = pygame.transform.scale(tile, (rend.c * 2 + 24, (rend.c + 10) * 2 + 24))
                pygame.draw.rect(surf, PAL.INK, (x - 3, y - 3, big.get_width() + 6, big.get_height() + 6), border_radius=6)
                surf.blit(big, (x, y))
                font.draw(surf, lab, (x + big.get_width() // 2, y + big.get_height() + 14), 2, PAL.INK, "center")
        elif kind == "editor":
            n, s = 6, 44
            ox, oy = cx - n * s // 2, cy - n * s // 2
            cols = {"T": PAL.NAVY3, "L": PAL.PINK, "N": PAL.RED, "P": PAL.TURQUOISE, "D": PAL.CORAL}
            layout = ["P.T...", "..T.L.", "..T.L.", "NN....", "NN.TT.", ".....D"]
            reveal = int(t * 6) % 24
            k = 0
            for i, row in enumerate(layout):
                for j, ch in enumerate(row):
                    shown = ch in ".PD" or k < reveal
                    if ch not in ".PD":
                        k += 1
                    col = cols.get(ch, PAL.PLAZA) if shown else PAL.PLAZA
                    pygame.draw.rect(surf, PAL.INK, (ox + j * s - 2, oy + i * s - 2, s + 1, s + 1), border_radius=5)
                    pygame.draw.rect(surf, col, (ox + j * s, oy + i * s, s - 3, s - 3), border_radius=4)
        elif kind == "battery":
            b = (math.cos(t * 0.8) + 1) / 2
            br = pygame.Rect(0, 0, 260, 90); br.center = (cx - 10, cy)
            col = PAL.GREEN_OK if b > 0.5 else (PAL.YELLOW if b > 0.25 else PAL.RED)
            pygame.draw.rect(surf, PAL.INK, br.inflate(12, 12), border_radius=12)
            surf.fill(PAL.INK, (br.right + 6, br.centery - 18, 16, 36))
            pygame.draw.rect(surf, PAL.NAVY3, br, border_radius=8)
            pygame.draw.rect(surf, col, (br.x + 6, br.y + 6, int((br.w - 12) * b), br.h - 12), border_radius=6)
            font.draw(surf, f"{int(b * 100)}%", br.center, 5, PAL.INK, "center")
        elif kind == "ai":
            n, s = 6, 44
            ox, oy = cx - n * s // 2, cy - n * s // 2 + 10
            walls = {(1, 2), (2, 2), (3, 2), (3, 3), (1, 4)}
            for i in range(n):
                for j in range(n):
                    col = PAL.PLAZA if (i, j) not in walls else PAL.NAVY3
                    pygame.draw.rect(surf, col, (ox + j * s, oy + i * s, s - 3, s - 3), border_radius=4)
            pygame.draw.rect(surf, PAL.GREEN_OK, (ox, oy + 2 * s, s - 3, s - 3), border_radius=4)
            pygame.draw.rect(surf, PAL.CORAL, (ox + 5 * s, oy + 2 * s, s - 3, s - 3), border_radius=4)
            font.draw(surf, "S", (ox + s // 2 - 1, oy + 2 * s + s // 2 - 1), 3, PAL.INK, "center")
            font.draw(surf, "G", (ox + 5 * s + s // 2 - 1, oy + 2 * s + s // 2 - 1), 3, PAL.WHITE, "center")
            font.draw(surf, "F = G + H", (cx, r.bottom - 22), 3, PAL.INK, "center")
            font.draw(surf, "A* SEARCH", (cx, r.y + 18), 2, PAL.NAVY, "center")
