"""Settings screen: audio, animation, speed and visual preferences (saved to disk)."""
import pygame
import config as C
from config import PAL
from core.scene import Scene
from gui import font, sprites
from gui.widgets import Button, Slider, Toggle, Choice, draw_panel


class SettingsScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.return_to = "menu"
        self.panel = pygame.Rect(0, 0, 760, 600)
        self.panel.center = (C.SCREEN_W // 2, C.SCREEN_H // 2)
        self.t = 0.0
        self._build()

    def _set(self, key, audio=False):
        def f(v):
            self.game.settings[key] = v
            self.game.settings.save()
            if audio:
                self.game.audio.apply()
        return f

    def _build(self):
        s, g = self.game.settings, self.game
        x = self.panel.x + 300
        y0 = self.panel.y + 86
        self.rows = []

        def row(label, *widgets):
            self.rows.append((label, y0 + len(self.rows) * 56, widgets))
        y = lambda i: y0 + i * 56
        row("MUSIC", Toggle(g, (x, y(0), 96, 34), s["music_on"], self._set("music_on", True)),
            Slider(g, (x + 120, y(0) + 10, 200, 14), s["music_volume"], self._set("music_volume", True)))
        row("SOUND FX", Toggle(g, (x, y(1), 96, 34), s["sfx_on"], self._set("sfx_on")),
            Slider(g, (x + 120, y(1) + 10, 200, 14), s["sfx_volume"], self._set("sfx_volume")))
        row("MUTE ALL", Toggle(g, (x, y(2), 96, 34), s["muted"], self._set("muted", True)))
        row("ANIMATIONS", Choice(g, (x, y(3), 220, 34), [("FULL", "full"), ("LITE", "lite")], s["animations"], self._set("animations")))
        row("SIM SPEED", Choice(g, (x, y(4), 400, 34), [(f"{v:g}X", v) for v in C.SIM_SPEEDS], s["sim_speed"], self._set("sim_speed")))
        row("GRID LINES", Toggle(g, (x, y(5), 96, 34), s["grid_lines"], self._set("grid_lines")))
        row("CRT EFFECT", Toggle(g, (x, y(6), 96, 34), s["crt"], self._set("crt")))
        row("DRONE SKIN", Choice(g, (x, y(7), 300, 34), [(col, i) for i, (_, col) in enumerate(C.DRONE_SKINS)], s["drone_skin"], self._set("drone_skin")))
        self.back = Button(g, (self.panel.centerx - 110, self.panel.bottom - 34, 220, 52), "BACK", self._back, "left", PAL.YELLOW, scale=3)
        self.widgets = [w for _, _, ws in self.rows for w in ws] + [self.back]

    def _back(self):
        self.game.change_scene(self.return_to)

    def on_enter(self, return_to="menu", **_):
        self.return_to = return_to
        self._build()   # refresh widgets from current settings

    def handle_event(self, e):
        for w in self.widgets:
            if w.handle(e):
                return
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self._back()

    def update(self, dt):
        self.t += dt
        for w in self.widgets:
            w.update(dt)

    def draw(self, surf):
        self.game.background.draw(surf)
        dim = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA); dim.fill((20, 23, 46, 110))
        surf.blit(dim, (0, 0))
        p = self.panel
        draw_panel(surf, p, radius=16)
        font.draw(surf, "SETTINGS", (p.centerx, p.y + 40), 5, PAL.YELLOW, "center", outline=PAL.INK)
        for label, y, _ in self.rows:
            font.draw(surf, label, (p.x + 50, y + 17), 3, PAL.CREAM, "midleft", shadow=PAL.INK)
        for w in self.widgets:
            w.draw(surf)
        skin_name, col = C.DRONE_SKINS[self.game.settings["drone_skin"]]
        img = sprites.drone(col, 3, int(self.t * 30), carrying=True, happy=True)
        y = self.rows[-1][1]
        surf.blit(img, img.get_rect(center=(p.right - 80, y + 4 + sprites.wave_offset(self.t, 0, 3, 4))))
        font.draw(surf, skin_name, (p.right - 80, y + 46), 2, PAL.CREAM, "center")
