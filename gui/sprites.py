"""Original pixel-art sprites drawn in code (drone, birds, clouds, buildings, cars).
Small low-res canvases are scaled up with nearest-neighbour for a crisp pixel look."""
import math
import random
import pygame
from config import PAL

_cache = {}


def shade(c, f):
    """f > 0 lightens, f < 0 darkens."""
    if f >= 0:
        return tuple(int(v + (255 - v) * f) for v in c[:3])
    return tuple(int(v * (1 + f)) for v in c[:3])


# --------------------------------------------------------------------------
# Hero drone
# --------------------------------------------------------------------------
def drone(body, scale=2, frame=0, blink=False, carrying=False, happy=False):
    key = ("drone", body, scale, frame % 4, blink, carrying, happy)
    if key in _cache:
        return _cache[key]
    s = pygame.Surface((26, 25), pygame.SRCALPHA)
    metal, dark, light = PAL.NAVY3, PAL.NAVY, shade(body, 0.45)
    # rotor blur (alternating lengths reads as spinning)
    blade = (230, 240, 255)
    lens = [10, 6, 9, 4][frame % 4]
    for cx in (5, 21):
        s.fill(blade + (110,), (cx - 6, 3, 12, 1))
        s.fill(blade + (235,), (cx - lens // 2, 3, lens, 1))
        s.fill(metal, (cx - 1, 4, 2, 4))
    s.fill(metal, (3, 7, 20, 2))                                   # arm bar
    s.fill(dark, (13, 3, 1, 3))                                    # antenna
    s.fill(PAL.RED if frame % 4 < 2 else PAL.YELLOW, (13, 2, 1, 1))
    pygame.draw.rect(s, dark, (6, 5, 14, 12), border_radius=4)     # outline
    pygame.draw.rect(s, body, (7, 6, 12, 10), border_radius=3)     # body
    s.fill(light, (9, 7, 7, 1))
    s.fill(shade(body, -0.25), (8, 14, 10, 1))
    pygame.draw.rect(s, dark, (8, 9, 10, 5), border_radius=2)      # visor
    eye = (125, 249, 255)
    if happy:
        for ex in (10, 14):
            s.fill(eye, (ex, 11, 1, 1)); s.fill(eye, (ex + 1, 10, 1, 1)); s.fill(eye, (ex + 2, 11, 1, 1))
    elif blink:
        s.fill(eye, (10, 11, 2, 1)); s.fill(eye, (14, 11, 2, 1))
    else:
        s.fill(eye, (10, 10, 2, 2)); s.fill(eye, (14, 10, 2, 2))
        s.fill((255, 255, 255), (10, 10, 1, 1)); s.fill((255, 255, 255), (14, 10, 1, 1))
    s.fill(PAL.PINK, (9, 12, 1, 1)); s.fill(PAL.PINK, (16, 12, 1, 1))
    s.fill(dark, (9, 16, 1, 2)); s.fill(dark, (16, 16, 1, 2))      # legs + skids
    s.fill(dark, (7, 18, 5, 1)); s.fill(dark, (14, 18, 5, 1))
    if carrying:
        s.fill(dark, (11, 17, 1, 2)); s.fill(dark, (14, 17, 1, 2))
        s.fill(PAL.KRAFT_DARK, (9, 19, 8, 6))
        s.fill(PAL.KRAFT, (10, 19, 6, 5))
        s.fill((242, 210, 155), (12, 19, 2, 5))
    img = pygame.transform.scale(s, (26 * scale, 25 * scale))
    _cache[key] = img
    return img


def bird(frame, scale=2, color=PAL.NAVY):
    key = ("bird", frame % 2, scale, color)
    if key not in _cache:
        rows = (["#.......#", ".#.....#.", "..#.#.#..", "...###...", "....#...."] if frame % 2 == 0 else
                [".........", "...###...", "..##.##..", ".#.....#.", "#.......#"])
        s = pygame.Surface((9, 5), pygame.SRCALPHA)
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch == "#":
                    s.set_at((x, y), color)
        s.set_at((4, 3 if frame % 2 == 0 else 1), (255, 255, 255))
        _cache[key] = pygame.transform.scale(s, (9 * scale, 5 * scale))
    return _cache[key]


def cloud(seed, scale=3, shadow=False):
    key = ("cloud", seed, scale, shadow)
    if key in _cache:
        return _cache[key]
    rng = random.Random(seed)
    w, h = rng.randint(30, 46), 16
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    blobs = [(rng.randint(6, w - 6), rng.randint(7, 10), rng.randint(4, 7)) for _ in range(6)]
    if shadow:
        for x, y, r in blobs:
            pygame.draw.circle(s, (20, 30, 60, 255), (x, y), r)
        s.set_alpha(None)
    else:
        for x, y, r in blobs:
            pygame.draw.circle(s, (205, 228, 248), (x, y + 1), r)
        for x, y, r in blobs:
            pygame.draw.circle(s, (255, 255, 255), (x, y - 1), r - 1)
    img = pygame.transform.scale(s, (w * scale, h * scale))
    img.set_alpha(38 if shadow else 175)
    _cache[key] = img
    return img


def car(color, horizontal):
    key = ("car", color, horizontal)
    if key not in _cache:
        s = pygame.Surface((12, 7), pygame.SRCALPHA)
        pygame.draw.rect(s, PAL.INK, (0, 0, 12, 7), border_radius=2)
        pygame.draw.rect(s, color, (1, 1, 10, 5), border_radius=1)
        s.fill(PAL.SKY_LIGHT, (7, 1, 2, 5))
        s.fill(PAL.YELLOW, (11, 1, 1, 1)); s.fill(PAL.YELLOW, (11, 5, 1, 1))
        _cache[key] = s if horizontal else pygame.transform.rotate(s, -90)
    return _cache[key]


def package(scale=2):
    key = ("pkg", scale)
    if key not in _cache:
        s = pygame.Surface((8, 7), pygame.SRCALPHA)
        s.fill(PAL.KRAFT_DARK); s.fill(PAL.KRAFT, (1, 1, 6, 5)); s.fill((242, 210, 155), (3, 0, 2, 7))
        _cache[key] = pygame.transform.scale(s, (8 * scale, 7 * scale))
    return _cache[key]


# --------------------------------------------------------------------------
# Buildings (3/4 view). Returns (surface, list of window rects, extra info)
# Surface is CELL wide and CELL+OVER tall; blit at (x, y - OVER).
# --------------------------------------------------------------------------
OVER = 12
from environment.map_manager import building_style  # noqa: E402,F401  (single source of truth)
STYLE_NAMES = {"office": "OFFICE", "tower": "SKY TOWER", "shop": "CORNER SHOP",
               "house": "HOUSE", "factory": "FACTORY", "warehouse": "WAREHOUSE"}


def building(style, variant, cell):
    """Returns (surface, info) where info has 'windows' (lit candidates),
    'antenna' (x, y) and 'chimney' (x, y) in surface coords."""
    key = ("bld", style, variant, cell)
    if key in _cache:
        return _cache[key]
    C = cell
    s = pygame.Surface((C, C + OVER), pygame.SRCALPHA)
    rng = random.Random(variant)
    info = {"windows": [], "antenna": None, "chimney": None}
    x0, w = 3, C - 6
    bottom = OVER + C - 3
    out = PAL.INK

    def box(fh, rh, wall, roof):
        top = bottom - fh - rh
        pygame.draw.rect(s, out, (x0 - 1, top - 1, w + 2, fh + rh + 2), border_radius=2)
        s.fill(roof, (x0, top, w, rh))
        s.fill(shade(roof, 0.25), (x0, top, w, 2))
        s.fill(wall, (x0, top + rh, w, fh))
        s.fill(shade(wall, -0.2), (x0, top + rh, w, 2))
        return top, top + rh

    if style == "house":
        roof_c = rng.choice([PAL.CORAL, PAL.PINK, PAL.PURPLE, PAL.TURQUOISE])
        wall = PAL.CREAM
        fh = 12
        wall_top = bottom - fh
        pygame.draw.rect(s, out, (x0 - 1, wall_top - 1, w + 2, fh + 2))
        s.fill(wall, (x0, wall_top, w, fh))
        roof = [(x0 - 2, wall_top + 1), (x0 + 4, wall_top - 14), (x0 + w - 4, wall_top - 14), (x0 + w + 2, wall_top + 1)]
        pygame.draw.polygon(s, out, [(x - (1 if i < 2 else -1), y - 1) for i, (x, y) in enumerate(roof)])
        pygame.draw.polygon(s, roof_c, roof)
        s.fill(shade(roof_c, 0.3), (x0 + 5, wall_top - 13, w - 10, 2))
        s.fill(shade(roof_c, -0.2), (x0 - 1, wall_top - 1, w + 2, 2))
        s.fill(PAL.KRAFT_DARK, (x0 + w // 2 - 3, bottom - 8, 6, 8))     # door
        s.fill(PAL.SKY_LIGHT, (x0 + 3, bottom - 9, 5, 4))
        s.fill(PAL.SKY_LIGHT, (x0 + w - 8, bottom - 9, 5, 4))
    elif style == "shop":
        aw = rng.choice([PAL.CORAL, PAL.TURQUOISE, PAL.YELLOW, PAL.PINK])
        top, wt = box(13, 12, PAL.OFFWHITE, (190, 198, 214))
        for i in range(0, w, 4):
            s.fill(aw if (i // 4) % 2 == 0 else PAL.WHITE, (x0 + i, wt, 4, 5))
        s.fill(PAL.SKY_LIGHT, (x0 + 3, wt + 7, w - 6, 4))
        s.fill((150, 160, 180), (x0 + 4, top + 3, 6, 5))                # AC unit
    elif style == "office":
        wall = rng.choice([PAL.SKY, PAL.TURQUOISE, (120, 200, 230)])
        top, wt = box(18, 12, wall, shade(wall, -0.35))
        for cx in range(3):
            for cy in range(3):
                r = pygame.Rect(x0 + 3 + cx * 8, wt + 3 + cy * 5, 6, 3)
                s.fill(PAL.SKY_LIGHT if rng.random() < 0.5 else shade(wall, -0.3), r)
                info["windows"].append(r)
    elif style == "tower":
        wall = rng.choice([PAL.NAVY2, PAL.PURPLE, (64, 74, 140)])
        top, wt = box(24, 10, wall, shade(wall, -0.3))
        for cx in range(3):
            for cy in range(4):
                r = pygame.Rect(x0 + 3 + cx * 8, wt + 3 + cy * 5, 5, 3)
                s.fill(PAL.YELLOW if rng.random() < 0.4 else shade(wall, -0.4), r)
                info["windows"].append(r)
        ax = x0 + w // 2
        s.fill(out, (ax, top - 9, 1, 9))
        info["antenna"] = (ax, top - 10)
    elif style == "factory":
        wall = (205, 190, 160)
        top, wt = box(14, 12, wall, (141, 153, 174))
        for i in range(3):
            pts = [(x0 + i * 9, wt), (x0 + i * 9 + 9, wt - 8), (x0 + i * 9 + 9, wt)]
            pygame.draw.polygon(s, (110, 122, 145), pts)
        s.fill(out, (x0 + w - 7, top - 10, 6, 12))
        s.fill(PAL.CORAL, (x0 + w - 6, top - 9, 4, 11))
        s.fill(PAL.WHITE, (x0 + w - 6, top - 6, 4, 2))
        info["chimney"] = (x0 + w - 4, top - 11)
        s.fill(PAL.NAVY3, (x0 + 4, bottom - 8, 8, 8))
    else:  # warehouse
        wall = rng.choice([(157, 142, 196), (127, 143, 166)])
        top, wt = box(12, 14, wall, shade(wall, -0.25))
        s.fill(PAL.NAVY3, (x0 + 5, bottom - 10, w - 10, 10))
        for y in range(bottom - 9, bottom, 3):
            s.fill(shade(PAL.NAVY3, 0.2), (x0 + 5, y, w - 10, 1))
        s.fill(PAL.YELLOW, (x0 + 2, wt + 1, w - 4, 1))
    _cache[key] = (s, info)
    return s, info


def warning_sign(scale=2):
    key = ("warn", scale)
    if key not in _cache:
        rows = ["....#....", "...###...", "...#Y#...", "..#YKY#..", "..#YKY#..", ".#YYKYY#.", ".#YYYYY#.", "#YYYKYYY#", "#########"]
        s = pygame.Surface((9, 9), pygame.SRCALPHA)
        cmap = {"#": PAL.INK, "Y": PAL.YELLOW, "K": PAL.INK}
        for y, r in enumerate(rows):
            for x, ch in enumerate(r):
                if ch in cmap:
                    s.set_at((x, y), cmap[ch])
        _cache[key] = pygame.transform.scale(s, (9 * scale, 9 * scale))
    return _cache[key]


def wave_offset(t, i, speed=3.0, amp=4.0):
    return math.sin(t * speed + i * 0.55) * amp
