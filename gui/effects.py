"""Visual effects: particles, floating text, scene transition, CRT overlay, menu sky."""
import math
import random
import pygame
import config as C
from config import PAL
from gui import font, sprites


class Particles:
    def __init__(self):
        self.items = []

    def burst(self, pos, n=24, colors=None, speed=160, gravity=320, life=1.0, size=4):
        colors = colors or [PAL.YELLOW, PAL.CORAL, PAL.PINK, PAL.TURQUOISE, PAL.MINT, PAL.PURPLE]
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1.0) * speed
            self.items.append([pos[0], pos[1], math.cos(a) * v, math.sin(a) * v - speed * 0.5,
                               life * random.uniform(0.6, 1.0), life, random.choice(colors), size, gravity])

    def smoke(self, pos):
        self.items.append([pos[0], pos[1], random.uniform(4, 12), random.uniform(-22, -14), 2.2, 2.2,
                           (235, 235, 240), 5, -2])

    def update(self, dt):
        for p in self.items:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += p[8] * dt
            p[4] -= dt
        self.items = [p for p in self.items if p[4] > 0]

    def draw(self, surf):
        for x, y, _, _, life, ml, col, size, g in self.items:
            k = life / ml
            if g < 0:   # smoke: grows and fades
                r = int(size + (1 - k) * 6)
                s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.circle(s, col + (int(150 * k),), (r, r), r)
                surf.blit(s, (x - r, y - r))
            else:
                sz = max(1, int(size * (0.5 + k * 0.5)))
                surf.fill(col, (int(x), int(y), sz, sz))


class Popups:
    def __init__(self):
        self.items = []

    def add(self, text, pos, color=PAL.YELLOW, scale=2, life=1.3):
        pos = list(pos)
        while any(abs(p[1][0] - pos[0]) < 120 and abs(p[1][1] - pos[1]) < 26 for p in self.items):
            pos[1] -= 30                      # stack upwards instead of overlapping
        self.items.append([text, pos, color, scale, life, life])

    def update(self, dt):
        for p in self.items:
            p[1][1] -= 32 * dt
            p[4] -= dt
        self.items = [p for p in self.items if p[4] > 0]

    def draw(self, surf):
        for text, pos, col, sc, life, ml in self.items:
            img = font.render(text, sc, col, outline=PAL.INK).copy()
            img.set_alpha(int(255 * min(1, life / ml * 2.5)))
            pop = 1 + max(0, (life - ml + 0.15)) * 3
            if pop > 1:
                img = pygame.transform.scale(img, (int(img.get_width() * pop), int(img.get_height() * pop)))
            r = img.get_rect(center=pos)
            r.clamp_ip(surf.get_clip())       # keep popups fully visible at map edges
            surf.blit(img, r)


class Transition:
    """Retro diamond wipe. Calls on_mid when the screen is fully covered."""
    DUR = 0.38

    def __init__(self, on_mid):
        self.t, self.on_mid, self.done, self.switched = 0.0, on_mid, False, False

    def update(self, dt):
        self.t += dt
        if not self.switched and self.t >= self.DUR:
            self.switched = True
            self.on_mid()
        if self.t >= self.DUR * 2:
            self.done = True

    def draw(self, surf):
        p = self.t / self.DUR if self.t < self.DUR else 2 - self.t / self.DUR
        tile = 48
        for gx in range(0, C.SCREEN_W + tile, tile):
            for gy in range(0, C.SCREEN_H + tile, tile):
                local = p * 1.8 - (gx / C.SCREEN_W) * 0.8
                r = max(0.0, min(1.0, local)) * tile * 0.75
                if r > 0:
                    pygame.draw.polygon(surf, PAL.NAVY, [(gx, gy - r), (gx + r, gy), (gx, gy + r), (gx - r, gy)])


def crt_overlay():
    s = pygame.Surface((C.SCREEN_W, C.SCREEN_H), pygame.SRCALPHA)
    for y in range(0, C.SCREEN_H, 3):
        s.fill((0, 0, 0, 34), (0, y, C.SCREEN_W, 1))
    for i in range(40):
        a = int(70 * (1 - i / 40) ** 2)
        pygame.draw.rect(s, (0, 0, 0, a), (i, i, C.SCREEN_W - 2 * i, C.SCREEN_H - 2 * i), 1)
    return s


class SkyBackground:
    """Animated menu background: banded sky, sun, parallax pixel skyline, clouds, birds."""

    def __init__(self):
        W, H = C.SCREEN_W, C.SCREEN_H
        self.sky = pygame.Surface((W, H))
        top, mid, bot = (82, 186, 255), (170, 228, 255), (255, 226, 190)
        bands = 18
        for i in range(bands):
            k = i / (bands - 1)
            a, b, kk = (top, mid, k * 2) if k < 0.5 else (mid, bot, (k - 0.5) * 2)
            col = tuple(int(a[j] + (b[j] - a[j]) * kk) for j in range(3))
            self.sky.fill(col, (0, i * H // bands, W, H // bands + 1))
        pygame.draw.circle(self.sky, (255, 240, 170), (980, 470), 120)
        pygame.draw.circle(self.sky, (255, 222, 120), (980, 470), 100)
        rng = random.Random(3)
        self.layers = []
        for depth, (col, hmin, hmax, speed) in enumerate([((157, 140, 220), 120, 230, 10), (PAL.NAVY2, 70, 170, 24)]):
            lay = pygame.Surface((W * 2, 260), pygame.SRCALPHA)
            x = 0
            while x < W * 2:
                bw, bh = rng.randrange(40, 110, 8), rng.randrange(hmin, hmax, 8)
                lay.fill(col, (x, 260 - bh, bw, bh))
                if rng.random() < 0.4:
                    lay.fill(col, (x + bw // 2 - 2, 260 - bh - 18, 4, 18))
                for wx in range(x + 8, x + bw - 8, 12):
                    for wy in range(260 - bh + 12, 250, 16):
                        if rng.random() < (0.25 if depth == 0 else 0.35):
                            lay.fill((255, 226, 130) if depth else (200, 190, 245), (wx, wy, 5, 6))
                x += bw + rng.randrange(0, 16, 4)
            half = lay.subsurface((0, 0, W, 260)).copy()
            lay.fill((0, 0, 0, 0), (W, 0, W, 260))
            lay.blit(half, (W, 0))          # make the layer tile seamlessly
            self.layers.append([lay, 0.0, speed])
        self.ground = (PAL.NAVY, H - 24)
        self.clouds = [[rng.uniform(0, W), rng.uniform(30, 300), rng.uniform(8, 20), rng.randrange(99), rng.choice([3, 4])] for _ in range(6)]
        self.birds = []
        self.t = 0.0
        self.bird_timer = 2.0

    def update(self, dt):
        self.t += dt
        for lay in self.layers:
            lay[1] = (lay[1] + lay[2] * dt) % C.SCREEN_W
        for c in self.clouds:
            c[0] += c[2] * dt
            if c[0] > C.SCREEN_W + 20:
                c[0] = -200
        self.bird_timer -= dt
        if self.bird_timer <= 0:
            self.bird_timer = random.uniform(5, 9)
            y = random.uniform(120, 320)
            self.birds += [[-40 - i * 26, y + abs(i - 2) * 14, random.random()] for i in range(5)]
        for b in self.birds:
            b[0] += 70 * dt
        self.birds = [b for b in self.birds if b[0] < C.SCREEN_W + 40]

    def draw(self, surf):
        surf.blit(self.sky, (0, 0))
        for c in self.clouds:
            surf.blit(sprites.cloud(c[3], c[4]), (c[0], c[1]))
        for b in self.birds:
            surf.blit(sprites.bird(int(self.t * 7 + b[2] * 4), 2, PAL.NAVY2), (b[0], b[1] + math.sin(self.t * 3 + b[2] * 6) * 5))
        for lay, off, _ in self.layers:
            surf.blit(lay, (-off, C.SCREEN_H - 280))
        surf.fill(PAL.NAVY, (0, C.SCREEN_H - 24, C.SCREEN_W, 24))
