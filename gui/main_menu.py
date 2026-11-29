"""Animated title screen."""
import math
import pygame
import config as C
from config import PAL
from core.scene import Scene
from gui import font, sprites
from gui.widgets import Button

TITLE = "SMART DRONE"
DEVELOPERS = ["QUMAIL AUNALI", "KIRAN ZEHRA", "MANAL MUSTAFA"]
DEV_COLORS = [PAL.YELLOW, PAL.PINK, PAL.MINT]


class MainMenu(Scene):
    def __init__(self, game):
        super().__init__(game)
        cx, w = C.SCREEN_W // 2, 300
        items = [("PLAY", "play", PAL.YELLOW, lambda: game.change_scene("game", new_game=True)),
                 ("CLASSROOM", "grid", PAL.MINT, lambda: game.change_scene("classroom", return_to="menu")),
                 ("HOW TO PLAY", "help", PAL.TURQUOISE, lambda: game.change_scene("tutorial", return_to="menu")),
                 ("SETTINGS", "gear", PAL.PINK, lambda: game.change_scene("settings", return_to="menu")),
                 ("EXIT", "exit", PAL.CORAL, game.quit)]
        self.buttons = [Button(game, (cx - w // 2, 292 + i * 57, w, 46), t, f, ic, col, scale=3)
                        for i, (t, ic, col, f) in enumerate(items)]
        self.sound_btn = Button(game, (C.SCREEN_W - 76, C.SCREEN_H - 92, 56, 52), "", self._toggle_sound, "sound", PAL.MINT)
        self.focus = 0
        self.t = 0.0

    def _toggle_sound(self):
        s = self.game.settings
        s["muted"] = not s["muted"]
        s.save()
        self.game.audio.apply()

    def on_enter(self, **_):
        self.t = 0.0

    def handle_event(self, e):
        for b in self.buttons + [self.sound_btn]:
            if b.handle(e):
                return
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_w):
                self.focus = (self.focus - 1) % len(self.buttons); self.game.audio.play("hover")
            elif e.key in (pygame.K_DOWN, pygame.K_s):
                self.focus = (self.focus + 1) % len(self.buttons); self.game.audio.play("hover")
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.buttons[self.focus].activate()
        elif e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.hover:
                    self.focus = i

    def update(self, dt):
        self.t += dt
        self.sound_btn.icon = "mute" if self.game.settings["muted"] else "sound"
        for i, b in enumerate(self.buttons):
            b.focus = i == self.focus
            b.update(dt)
        self.sound_btn.update(dt)

    def draw(self, surf):
        t = self.t
        self.game.background.draw(surf)
        # title with wavy letters
        scale = 9
        total = font.text_size(TITLE, scale)[0]
        x = C.SCREEN_W // 2 - total // 2
        drop = max(0.0, 1 - t * 2.5) * -160         # slide in from the top
        for i, ch in enumerate(TITLE):
            img = font.render(ch, scale, PAL.YELLOW if i < 5 else PAL.CREAM, outline=PAL.INK, shadow=PAL.CORAL)
            surf.blit(img, (x - scale, 70 + drop + sprites.wave_offset(t, i)))
            x += font.text_size(ch, scale)[0] + scale
        rib = pygame.Rect(0, 0, 470, 50); rib.center = (C.SCREEN_W // 2, 210)
        pygame.draw.polygon(surf, PAL.INK, [(rib.x - 30, rib.y + 6), (rib.x, rib.y + 6), (rib.x, rib.bottom + 6), (rib.x - 30, rib.bottom + 6), (rib.x - 18, rib.centery + 6)])
        pygame.draw.polygon(surf, PAL.INK, [(rib.right + 30, rib.y + 6), (rib.right, rib.y + 6), (rib.right, rib.bottom + 6), (rib.right + 30, rib.bottom + 6), (rib.right + 18, rib.centery + 6)])
        pygame.draw.rect(surf, PAL.INK, rib.inflate(6, 6), border_radius=6)
        pygame.draw.rect(surf, PAL.CORAL, rib, border_radius=4)
        font.draw(surf, "DELIVERY PLANNER", rib.center, 4, PAL.WHITE, "center", shadow=PAL.INK)
        # flight path arc from drone to the house (dashes move)
        dx, dy = 230 + math.sin(t * 0.9) * 40, 430 + math.sin(t * 1.8) * 22
        hx, hy = 1080, 520
        for k in range(26):
            p = (k / 26 + t * 0.15) % 1.0
            px = dx + (hx - dx) * p
            py = dy + (hy - dy) * p - math.sin(p * math.pi) * 230
            if 0.1 < p < 0.92:
                surf.fill(PAL.WHITE, (px - 3, py - 3, 6, 6))
        # destination house
        house, _ = sprites.building("house", 3, 34)
        big = pygame.transform.scale(house, (house.get_width() * 4, house.get_height() * 4))
        surf.blit(big, big.get_rect(midbottom=(hx, C.SCREEN_H - 30)))
        ay = hy - 150 + math.sin(t * 5) * 8
        pygame.draw.polygon(surf, PAL.INK, [(hx - 22, ay - 18), (hx + 22, ay - 18), (hx, ay + 12)])
        pygame.draw.polygon(surf, PAL.YELLOW, [(hx - 16, ay - 14), (hx + 16, ay - 14), (hx, ay + 5)])
        # hero drone
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        img = sprites.drone(skin, 7, int(t * 30), blink=(t % 3) < 0.12, carrying=True)
        img = pygame.transform.rotate(img, math.cos(t * 0.9) * 6)
        sh = pygame.Surface((140, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (20, 20, 60, 70), sh.get_rect())
        surf.blit(sh, sh.get_rect(center=(dx, C.SCREEN_H - 40)))
        surf.blit(img, img.get_rect(center=(dx, dy)))
        for b in self.buttons + [self.sound_btn]:
            b.draw(surf)
        font.draw(surf, C.VERSION + "  -  AI LAB PROJECT", (16, C.SCREEN_H - 18), 2, PAL.CREAM, "midleft")
        # project description under the title
        font.draw(surf, "AN AI LAB PROJECT THAT FINDS AND COMPARES THE BEST DELIVERY PATH",
                  (C.SCREEN_W // 2, 262), 2, PAL.NAVY, "center", shadow=PAL.WHITE)
        self._credits(surf, t)

    def _credits(self, surf, t):
        """Three developer cards with a drone avatar each."""
        cw, ch, gap = 204, 72, 14
        x0 = C.SCREEN_W // 2 - (3 * cw + 2 * gap) // 2
        y0 = 614
        mouse = pygame.mouse.get_pos()
        for i, (name, col) in enumerate(zip(DEVELOPERS, DEV_COLORS)):
            first, last = name.split(" ", 1)
            card = pygame.Rect(x0 + i * (cw + gap), y0, cw, ch)
            lift = -6 if card.collidepoint(mouse) else int(math.sin(t * 2 + i * 1.3) * 2)
            pygame.draw.rect(surf, PAL.INK, card.move(0, 6), border_radius=12)          # 3D lip
            c = card.move(0, lift)
            pygame.draw.rect(surf, PAL.INK, c, border_radius=12)
            pygame.draw.rect(surf, sprites.shade(col, -0.2), c.inflate(-6, -6), border_radius=10)
            pygame.draw.rect(surf, col, c.inflate(-6, -12).move(0, -3), border_radius=10)
            pygame.draw.line(surf, sprites.shade(col, 0.5), (c.x + 14, c.y + 7), (c.right - 14, c.y + 7), 2)
            # avatar: a little drone in the member's colour, in a round badge
            badge = (c.x + 38, c.centery - 1)
            pygame.draw.circle(surf, PAL.INK, badge, 27)
            pygame.draw.circle(surf, PAL.NAVY2, badge, 24)
            av = sprites.drone(col, 2, int(t * 30) + i, blink=(t + i) % 3.5 < 0.12, happy=True)
            surf.blit(av, av.get_rect(center=(badge[0], badge[1] + math.sin(t * 3 + i) * 2)))
            font.draw(surf, first, (c.x + 76, c.y + 13), 3, PAL.INK)
            font.draw(surf, last, (c.x + 77, c.y + 41), 2, sprites.shade(col, -0.6))
        # "DEVELOPED BY" ribbon on top of the cards
        rib = pygame.Rect(0, 0, 200, 22); rib.center = (C.SCREEN_W // 2, 592)   # sits in the gap above the cards
        pygame.draw.rect(surf, PAL.INK, rib.inflate(4, 4), border_radius=7)
        pygame.draw.rect(surf, PAL.NAVY2, rib, border_radius=6)
        font.draw(surf, "DEVELOPED BY", rib.center, 2, PAL.YELLOW, "center")
