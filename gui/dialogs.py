"""Pop-up cards shown over the map: welcome guide, YOU WIN, YOU LOSE."""
import math
import pygame
import config as C
from config import PAL
from gui import font, sprites
from gui.widgets import Button, draw_panel


class Dialog:
    def __init__(self, game, title, lines, buttons, color=PAL.YELLOW, stars=None, mood="happy"):
        """buttons: list of (label, callback, colour). First button = Enter key."""
        self.game, self.title, self.lines, self.color = game, title, lines, color
        self.stars, self.mood, self.t = stars, mood, 0.0
        self.rect = pygame.Rect(0, 0, 640, 318 + 26 * len(lines) + (60 if stars is not None else 0))
        self.rect.center = (C.MAP_X + C.MAP_W // 2, C.MAP_Y + C.MAP_H // 2)
        bw = 200
        total = len(buttons) * bw + (len(buttons) - 1) * 20
        x = self.rect.centerx - total // 2
        self.buttons = []
        for label, cb, col in buttons:
            self.buttons.append(Button(game, (x, self.rect.bottom - 70, bw, 50), label, cb, None, col))
            x += bw + 20

    def handle(self, e):
        for b in self.buttons:
            if b.handle(e):
                return True
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.buttons[0].activate()
        return True              # modal: swallow everything

    def update(self, dt):
        self.t += dt
        for b in self.buttons:
            b.update(dt)

    def draw(self, surf):
        dim = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        dim.fill((20, 23, 46, 150))
        surf.blit(dim, (C.MAP_X, C.MAP_Y))
        pop = min(1.0, self.t * 5)
        r = self.rect.inflate(-int((1 - pop) * 200), -int((1 - pop) * 120))
        draw_panel(surf, r, radius=16)
        if pop < 1:
            return
        r = self.rect
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        sad = self.mood == "sad"
        img = sprites.drone(sprites.shade(skin, -0.45) if sad else skin, 4, 0 if sad else int(self.t * 30),
                            blink=sad, carrying=self.mood == "info", happy=self.mood == "happy")
        surf.blit(img, img.get_rect(center=(r.centerx, r.y + 70 + (0 if sad else math.sin(self.t * 4) * 6))))
        font.draw(surf, self.title, (r.centerx, r.y + 168), 5, self.color, "center", outline=PAL.INK, shadow=PAL.INK)
        y = r.y + 208
        if self.stars is not None:
            for i in range(3):
                shown = self.t > 0.4 + i * 0.3
                if shown and abs(self.t - (0.4 + i * 0.3)) < 0.02:
                    self.game.audio.play("pickup" if i < self.stars else "click")
                col = PAL.YELLOW if (i < self.stars and shown) else PAL.NAVY3
                ic = font.icon("star", 5, col)
                surf.blit(ic, ic.get_rect(center=(r.centerx + (i - 1) * 64, y + 22)))
            y += 60
        for i, ln in enumerate(self.lines):
            font.draw(surf, ln, (r.centerx, y + i * 26), 2, PAL.CREAM, "center")
        for b in self.buttons:
            b.draw(surf)
