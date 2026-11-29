"""Reusable retro UI widgets: Button, Slider, Toggle, Choice, and panel drawing."""
import math
import pygame
from config import PAL
from gui import font
from gui.sprites import shade


def draw_panel(surf, rect, fill=PAL.NAVY2, border=PAL.INK, radius=10, title=None, title_color=PAL.YELLOW):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, (0, 0, 0, 0), rect)
    sh = rect.move(0, 4)
    pygame.draw.rect(surf, shade(border, -0.3), sh, border_radius=radius)
    pygame.draw.rect(surf, border, rect, border_radius=radius)
    pygame.draw.rect(surf, fill, rect.inflate(-6, -6), border_radius=max(2, radius - 3))
    pygame.draw.line(surf, shade(fill, 0.15), (rect.x + radius, rect.y + 4), (rect.right - radius, rect.y + 4), 2)
    if title:
        font.draw(surf, title, (rect.x + 12, rect.y + 10), 2, title_color, shadow=PAL.INK)


class Widget:
    def __init__(self, game, rect):
        self.game, self.rect = game, pygame.Rect(rect)
        self.hover = False
        self.enabled = True

    def handle(self, e):
        return False

    def update(self, dt):
        pass


class Button(Widget):
    def __init__(self, game, rect, text, on_click, icon=None, color=PAL.YELLOW, text_color=PAL.INK, scale=2, sound="click"):
        super().__init__(game, rect)
        self.text, self.on_click, self.icon = text, on_click, icon
        self.color, self.text_color, self.scale, self.sound = color, text_color, scale, sound
        self.pressed = False
        self.focus = False          # keyboard focus (main menu)
        self.lift = 0.0
        self.t = 0.0

    def handle(self, e):
        if not self.enabled:
            return False
        if e.type == pygame.MOUSEMOTION:
            h = self.rect.collidepoint(e.pos)
            if h and not self.hover:
                self.game.audio.play("hover")
            self.hover = h
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.pressed = True
            return True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.pressed:
            self.pressed = False
            if self.rect.collidepoint(e.pos):
                self.activate()
            return True
        return False

    def activate(self):
        if self.sound:
            self.game.audio.play(self.sound)
        self.on_click()

    def update(self, dt):
        self.t += dt
        target = -3 if (self.hover or self.focus) and not self.pressed else (2 if self.pressed else 0)
        self.lift += (target - self.lift) * min(1, dt * 18)

    def draw(self, surf):
        r = self.rect.copy()
        hot = (self.hover or self.focus) and self.enabled
        base = self.color if self.enabled else (120, 124, 150)
        face = shade(base, 0.18) if hot else base
        pygame.draw.rect(surf, PAL.INK, r.move(0, 5), border_radius=8)                # lip shadow
        fr = r.move(0, int(self.lift))
        pygame.draw.rect(surf, PAL.INK, fr, border_radius=8)
        pygame.draw.rect(surf, shade(face, -0.25), fr.inflate(-4, -4), border_radius=6)
        pygame.draw.rect(surf, face, fr.inflate(-4, -8).move(0, -2), border_radius=6)
        pygame.draw.line(surf, shade(face, 0.45), (fr.x + 8, fr.y + 5), (fr.right - 9, fr.y + 5), 2)
        if hot:   # shine sweep
            clip = surf.get_clip()
            surf.set_clip(fr.inflate(-4, -4))
            sx = fr.x + int((self.t * 260) % (fr.w + 80)) - 40
            pygame.draw.polygon(surf, shade(face, 0.55), [(sx, fr.y), (sx + 14, fr.y), (sx - 6, fr.bottom), (sx - 20, fr.bottom)])
            surf.set_clip(clip)
        label = font.render(self.text, self.scale, self.text_color) if self.text else None
        ic = font.icon(self.icon, self.scale, self.text_color) if self.icon else None
        w = (label.get_width() if label else 0) + (ic.get_width() + (8 if label else 0) if ic else 0)
        x = fr.centerx - w // 2
        cy = fr.centery - 2
        if ic:
            surf.blit(ic, (x, cy - ic.get_height() // 2))
            x += ic.get_width() + 8
        if label:
            surf.blit(label, (x, cy - label.get_height() // 2))


class Slider(Widget):
    def __init__(self, game, rect, value, on_change):
        super().__init__(game, rect)
        self.value, self.on_change, self.drag = value, on_change, False

    def _set(self, x):
        v = min(1.0, max(0.0, (x - self.rect.x) / self.rect.w))
        if abs(v - self.value) > 0.001:
            self.value = round(v, 2)
            self.on_change(self.value)

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.inflate(16, 20).collidepoint(e.pos):
            self.drag = True
            self._set(e.pos[0])
            return True
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.rect.inflate(16, 20).collidepoint(e.pos)
            if self.drag:
                self._set(e.pos[0])
        if e.type == pygame.MOUSEBUTTONUP and self.drag:
            self.drag = False
            self.game.audio.play("select")
            return True
        return False

    def draw(self, surf):
        r = self.rect
        pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), border_radius=6)
        pygame.draw.rect(surf, PAL.NAVY3, r, border_radius=5)
        fill = r.copy(); fill.w = int(r.w * self.value)
        if fill.w > 0:
            pygame.draw.rect(surf, PAL.TURQUOISE, fill, border_radius=5)
        kx = r.x + int(r.w * self.value)
        k = pygame.Rect(0, 0, 16, r.h + 14); k.center = (kx, r.centery)
        pygame.draw.rect(surf, PAL.INK, k.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surf, shade(PAL.YELLOW, 0.2) if (self.hover or self.drag) else PAL.YELLOW, k, border_radius=3)
        font.draw(surf, f"{int(self.value * 100)}%", (r.right + 18, r.centery), 2, PAL.CREAM, "midleft")


class Toggle(Widget):
    def __init__(self, game, rect, value, on_change):
        super().__init__(game, rect)
        self.value, self.on_change = value, on_change
        self.anim = 1.0 if value else 0.0

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.rect.collidepoint(e.pos):
            self.value = not self.value
            self.game.audio.play("select" if self.value else "click")
            self.on_change(self.value)
            return True
        return False

    def update(self, dt):
        self.anim += ((1.0 if self.value else 0.0) - self.anim) * min(1, dt * 14)

    def draw(self, surf):
        r = self.rect
        col = PAL.GREEN_OK if self.value else PAL.NAVY3
        pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), border_radius=r.h // 2 + 2)
        pygame.draw.rect(surf, col, r, border_radius=r.h // 2)
        font.draw(surf, "ON" if self.value else "OFF", (r.x + (12 if self.value else r.w - 12), r.centery),
                  2, PAL.INK if self.value else PAL.CREAM, "midleft" if self.value else "midright")
        kx = r.x + 4 + int((r.w - r.h) * self.anim)
        k = pygame.Rect(kx, r.y + 4, r.h - 8, r.h - 8)
        pygame.draw.rect(surf, PAL.INK, k.inflate(2, 2), border_radius=6)
        pygame.draw.rect(surf, PAL.CREAM, k, border_radius=5)


class Choice(Widget):
    """Segmented selector. options: list of (label, value). Labels may be colours (swatches)."""

    def __init__(self, game, rect, options, value, on_change):
        super().__init__(game, rect)
        self.options, self.value, self.on_change = options, value, on_change

    def _seg(self, i):
        w = self.rect.w // len(self.options)
        return pygame.Rect(self.rect.x + i * w, self.rect.y, w - 6, self.rect.h)

    def handle(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for i, (_, v) in enumerate(self.options):
                if self._seg(i).collidepoint(e.pos):
                    if v != self.value:
                        self.value = v
                        self.game.audio.play("select")
                        self.on_change(v)
                    return True
        return False

    def draw(self, surf):
        for i, (label, v) in enumerate(self.options):
            r = self._seg(i)
            on = v == self.value
            pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), border_radius=7)
            if isinstance(label, tuple):
                pygame.draw.rect(surf, label, r, border_radius=6)
                if on:
                    pygame.draw.rect(surf, PAL.WHITE, r.inflate(-4, -4), 3, border_radius=5)
                    font.draw(surf, "", r.center, 2)
            else:
                pygame.draw.rect(surf, PAL.YELLOW if on else PAL.NAVY3, r, border_radius=6)
                font.draw(surf, label, r.center, 2, PAL.INK if on else PAL.CREAM, "center")
