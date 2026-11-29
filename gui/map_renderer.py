"""Draws the city. The Grid decides what is passable; this module only paints it.
Static art is pre-rendered once per map; animated bits are drawn each frame."""
import math
import random
import pygame
import config as C
from config import PAL
from environment.grid import CellType, DIRS4
from environment.map_manager import Terrain, style_for
from gui import font, sprites
from gui.effects import Particles
from gui.sprites import shade


class MapRenderer:
    def __init__(self):
        self.c = C.CELL
        self.ox, self.oy = C.MAP_X, C.MAP_Y
        self.rect = pygame.Rect(self.ox, self.oy, C.MAP_W, C.MAP_H)
        self.bounce = {}       # cell -> timer for the selection bounce
        self.climb = 0.0       # extra drone height while over rooftops

    # ---------------- coordinates ----------------
    def cell_rect(self, cell):
        return pygame.Rect(self.ox + cell[1] * self.c, self.oy + cell[0] * self.c, self.c, self.c)

    def cell_center(self, cell):
        return self.cell_rect(cell).center

    def pixel_to_cell(self, pos):
        if not self.rect.collidepoint(pos):
            return None
        return ((pos[1] - self.oy) // self.c, (pos[0] - self.ox) // self.c)

    # ---------------- pre-render ----------------
    def build(self, layout):
        """Full pre-render (new map / reset)."""
        self.layout = g = layout.grid
        self.terrain, self.zones, self.var = layout.terrain, layout.zones, layout.variants
        c = self.c
        self.road_rows = [r for r in range(g.rows) if all(t == Terrain.ROAD for t in self.terrain[r])]
        self.road_cols = [k for k in range(g.cols) if all(self.terrain[r][k] == Terrain.ROAD for r in range(g.rows))]
        self.ground = pygame.Surface((C.MAP_W, C.MAP_H))
        for r in range(g.rows):
            for k in range(g.cols):
                self._terrain(self.ground, r, k)
        self.static = pygame.Surface((C.MAP_W, C.MAP_H))
        self._stripes = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        for i in range(-C.MAP_H, C.MAP_W, 14):
            pygame.draw.polygon(self._stripes, (255, 77, 94, 95), [(i, C.MAP_H), (i + 6, C.MAP_H), (i + 6 + C.MAP_H, 0), (i + C.MAP_H, 0)])
        self._tint = pygame.Surface((c, c), pygame.SRCALPHA); self._tint.fill((255, 90, 80, 55))
        self._shadow = pygame.Surface((c - 6, c - 8), pygame.SRCALPHA); self._shadow.fill((20, 20, 60, 60))
        self._redraw(pygame.Rect(0, 0, C.MAP_W, C.MAP_H))
        self._collect()
        self.gridlines = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
        for k in range(g.cols + 1):
            self.gridlines.fill((20, 23, 46, 34), (k * c, 0, 1, C.MAP_H))
        for r in range(g.rows + 1):
            self.gridlines.fill((20, 23, 46, 34), (0, r * c, C.MAP_W, 1))

    def update_cells(self, cells):
        """Fast partial redraw after map edits (only the area around changed cells)."""
        c, g = self.c, self.layout
        for cell in cells:
            self._terrain(self.ground, *cell)
            area = pygame.Rect(cell[1] * c, cell[0] * c, c, c).inflate(2 * c, 2 * c)
            self._redraw(area.clip(pygame.Rect(0, 0, C.MAP_W, C.MAP_H)))
        self._collect()

    def _redraw(self, area):
        """Repaint ground + no-fly + buildings inside `area` (map-local pixels)."""
        g, c, st = self.layout, self.c, self.static
        st.set_clip(area)
        st.blit(self.ground, area, area)
        r0, r1 = max(0, area.top // c - 1), min(g.rows, area.bottom // c + 2)   # +rows: tall sprites overlap upward
        k0, k1 = max(0, area.left // c - 1), min(g.cols, area.right // c + 1)  # -1: shadows fall to the right
        for r in range(r0, r1):
            for k in range(k0, k1):
                if g.get((r, k)) == CellType.NO_FLY_ZONE:
                    st.blit(self._tint, (k * c, r * c))
                    st.blit(self._stripes, (k * c, r * c), (k * c, r * c, c, c))
        for r in range(r0, r1):
            for k in range(k0, k1):
                t = g.get((r, k))
                if t in (CellType.BUILDING, CellType.LOW_BUILDING):
                    spr, _ = sprites.building(style_for(self.zones[r][k], self.var[r][k], t == CellType.LOW_BUILDING), self.var[r][k], c)
                    st.blit(self._shadow, (k * c + 7, r * c + 8))
                    st.blit(spr, (k * c, r * c - sprites.OVER))
                elif t == CellType.START:
                    self._pad(st, (r, k))
                elif t == CellType.DESTINATION:
                    self._dropzone(st, (r, k))
        st.set_clip(None)

    def _collect(self):
        """Rebuild the lists of animated details (no drawing)."""
        g, c = self.layout, self.c
        self.windows, self.antennas, self.chimneys, self.sprites, self.styles = [], [], [], {}, {}
        nofly = set()
        for r in range(g.rows):
            for k in range(g.cols):
                t = g.get((r, k))
                if t == CellType.NO_FLY_ZONE:
                    nofly.add((r, k))
                if t not in (CellType.BUILDING, CellType.LOW_BUILDING):
                    continue
                v = self.var[r][k]
                style = style_for(self.zones[r][k], v, t == CellType.LOW_BUILDING)
                spr, info = sprites.building(style, v, c)
                x, y = k * c, r * c
                self.sprites[(r, k)], self.styles[(r, k)] = spr, style
                rng = random.Random(v)
                for wr in rng.sample(info["windows"], min(1, len(info["windows"]))):
                    self.windows.append((wr.move(self.ox + x, self.oy + y - sprites.OVER), v, style))
                if info["antenna"]:
                    self.antennas.append((self.ox + x + info["antenna"][0], self.oy + y - sprites.OVER + info["antenna"][1], v))
                if info["chimney"]:
                    self.chimneys.append([self.ox + x + info["chimney"][0], self.oy + y - sprites.OVER + info["chimney"][1], rng.random()])
        self.edges = []
        for r, k in nofly:
            x, y = self.ox + k * c, self.oy + r * c
            for (dr, dk), seg in zip(DIRS4, [((x, y), (x + c, y)), ((x + c, y), (x + c, y + c)),
                                             ((x, y + c), (x + c, y + c)), ((x, y), (x, y + c))]):
                if (r + dr, k + dk) not in nofly:
                    self.edges.append(seg)
        self.regions, left = [], set(nofly)
        while left:
            stack, comp = [left.pop()], []
            while stack:
                cell = stack.pop(); comp.append(cell)
                for dr, dk in DIRS4:
                    n = (cell[0] + dr, cell[1] + dk)
                    if n in left:
                        left.remove(n); stack.append(n)
            cy = sum(p[0] for p in comp) / len(comp); cx = sum(p[1] for p in comp) / len(comp)
            self.regions.append((self.ox + (cx + 0.5) * c, self.oy + (cy + 0.5) * c, len(comp)))

    def _terrain(self, s, r, k):
        c, t, v = self.c, self.terrain[r][k], self.var[r][k]
        x, y = k * c, r * c
        rng = random.Random(v * 31 + 7)
        if t == Terrain.ROAD:
            s.fill(PAL.ROAD, (x, y, c, c))
            h, vert = r in self.road_rows, k in self.road_cols
            if h and not vert:
                for dx in range(3, c, 12):
                    s.fill(PAL.ROAD_LINE, (x + dx, y + c // 2 - 1, 6, 2))
            elif vert and not h:
                for dy in range(3, c, 12):
                    s.fill(PAL.ROAD_LINE, (x + c // 2 - 1, y + dy, 2, 6))
            for (dr, dk), edge in zip(DIRS4, [(x, y, c, 3), (x + c - 3, y, 3, c), (x, y + c - 3, c, 3), (x, y, 3, c)]):
                rr, kk = r + dr, k + dk
                if 0 <= rr < len(self.terrain) and 0 <= kk < len(self.terrain[0]) and self.terrain[rr][kk] != Terrain.ROAD:
                    s.fill(PAL.ROAD_EDGE, edge)
        elif t in (Terrain.GRASS, Terrain.PARK):
            s.fill(PAL.GRASS, (x, y, c, c))
            for _ in range(2):
                s.fill(PAL.GRASS_DARK, (x + rng.randrange(2, c - 4), y + rng.randrange(2, c - 4), 2, 2))
            if rng.random() < 0.08:
                s.fill(rng.choice([PAL.PINK, PAL.YELLOW, PAL.WHITE]), (x + rng.randrange(4, c - 4), y + rng.randrange(4, c - 4), 2, 2))
            if t == Terrain.PARK:
                cx, cy = x + c // 2 + rng.randrange(-4, 5), y + c // 2 + rng.randrange(-2, 4)
                pygame.draw.ellipse(s, PAL.GRASS_DARK, (cx - 11, cy + 4, 24, 9))
                s.fill(PAL.KRAFT_DARK, (cx - 2, cy, 4, 8))
                pygame.draw.circle(s, PAL.INK, (cx, cy - 4), 11)
                pygame.draw.circle(s, PAL.TREE, (cx, cy - 4), 10)
                pygame.draw.circle(s, PAL.TREE_LIGHT, (cx - 3, cy - 7), 5)
        elif t == Terrain.WATER:
            s.fill(PAL.WATER, (x, y, c, c))
            for _ in range(3):
                s.fill(PAL.WATER_LIGHT, (x + rng.randrange(2, c - 8), y + rng.randrange(3, c - 3), 6, 1))
            for (dr, dk), edge in zip(DIRS4, [(x, y, c, 2), (x + c - 2, y, 2, c), (x, y + c - 2, c, 2), (x, y, 2, c)]):
                rr, kk = r + dr, k + dk
                if not (0 <= rr < len(self.terrain) and 0 <= kk < len(self.terrain[0])) or self.terrain[rr][kk] != Terrain.WATER:
                    s.fill(PAL.WHITE, edge)
        else:
            s.fill(PAL.PLAZA, (x, y, c, c))
            s.fill(PAL.PLAZA_LINE, (x, y, c, 1)); s.fill(PAL.PLAZA_LINE, (x, y, 1, c))

    def _pad(self, s, cell):
        c = self.c
        r = pygame.Rect(cell[1] * c + 2, cell[0] * c + 2, c - 4, c - 4)
        pygame.draw.rect(s, PAL.INK, r, border_radius=6)
        pygame.draw.rect(s, PAL.NAVY3, r.inflate(-4, -4), border_radius=5)
        pygame.draw.circle(s, PAL.YELLOW, r.center, c // 2 - 5, 2)
        font.draw(s, "H", r.center, 2, PAL.WHITE, "center")

    def _dropzone(self, s, cell):
        c = self.c
        r = pygame.Rect(cell[1] * c + 3, cell[0] * c + 3, c - 6, c - 6)
        pygame.draw.rect(s, PAL.INK, r, border_radius=5)
        pygame.draw.rect(s, PAL.CORAL, r.inflate(-4, -4), border_radius=4)
        pygame.draw.line(s, PAL.WHITE, (r.x + 8, r.y + 8), (r.right - 9, r.bottom - 9), 3)
        pygame.draw.line(s, PAL.WHITE, (r.right - 9, r.y + 8), (r.x + 8, r.bottom - 9), 3)

    # ---------------- per-frame drawing ----------------
    def draw_world(self, surf, t, grid_lines):
        surf.blit(self.static, (self.ox, self.oy))
        for rect, v, style in self.windows:              # twinkling windows
            on = (int(t * 0.6 + v * 0.37) + v) % 3 == 0
            surf.fill(PAL.YELLOW if style == "tower" else PAL.WHITE, rect) if on else None
        for x, y, v in self.antennas:
            if math.sin(t * 4 + v) > 0.2:
                pygame.draw.circle(surf, (255, 120, 120), (x, y), 3)
                surf.fill(PAL.RED, (x - 1, y - 1, 2, 2))
        for cell, timer in list(self.bounce.items()):    # selection bounce
            self.bounce[cell] = timer - 1 / 60
            if self.bounce[cell] <= 0:
                del self.bounce[cell]
                continue
            if cell in self.sprites:
                cr = self.cell_rect(cell)
                surf.blit(self.ground, cr, (cr.x - self.ox, cr.y - self.oy, self.c, self.c))
                jump = int(math.sin((1 - timer / 0.35) * math.pi) * 7)
                surf.blit(self.sprites[cell], (cr.x, cr.y - sprites.OVER - jump))
        if grid_lines:
            surf.blit(self.gridlines, (self.ox, self.oy))

    def draw_markers(self, surf, t, carrying):
        # pulsing no-fly border + warning signs
        k = (math.sin(t * 4) + 1) / 2
        col = tuple(int(PAL.RED[i] + (PAL.ORANGE[i] - PAL.RED[i]) * k) for i in range(3))
        for a, b in self.edges:
            pygame.draw.line(surf, col, a, b, 3)
        for x, y, n in self.regions:
            if n < 3:
                continue                         # tiny zones: border only, no sign clutter
            sign = sprites.warning_sign(3 if n > 6 else 2)
            surf.blit(sign, sign.get_rect(center=(x, y + math.sin(t * 3 + x) * 3)))
        g = self.layout
        pr = self.cell_rect(g.start)
        for i, (cx, cy) in enumerate([pr.topleft, pr.topright, pr.bottomleft, pr.bottomright]):
            on = int(t * 3 + i) % 2 == 0
            surf.fill(PAL.GREEN_OK if on else PAL.YELLOW, (cx + (3 if i % 2 == 0 else -6), cy + (3 if i < 2 else -6), 3, 3))
        target = g.destination if carrying else g.start
        tc = self.cell_center(target)
        ring = (t * 1.2) % 1.0
        rs = pygame.Surface((60, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(rs, PAL.YELLOW + (int(220 * (1 - ring)),), pygame.Rect(0, 0, 60, 30).inflate(-int(40 * (1 - ring)), -int(20 * (1 - ring))), 3)
        surf.blit(rs, rs.get_rect(center=(tc[0], tc[1] + 4)))
        ay = tc[1] - 30 + math.sin(t * 5) * 5
        pts = [(tc[0] - 9, ay - 8), (tc[0] + 9, ay - 8), (tc[0], ay + 4)]
        pygame.draw.polygon(surf, PAL.INK, [(tc[0] - 12, ay - 10), (tc[0] + 12, ay - 10), (tc[0], ay + 7)])
        pygame.draw.polygon(surf, PAL.YELLOW if carrying else PAL.GREEN_OK, pts)

    def draw_cursor(self, surf, cell, t, color=PAL.YELLOW):
        r = self.cell_rect(cell).inflate(int(math.sin(t * 6) * 2) + 2, int(math.sin(t * 6) * 2) + 2)
        L = 8
        for (cx, cy), (sx, sy) in zip([r.topleft, r.topright, r.bottomleft, r.bottomright], [(1, 1), (-1, 1), (1, -1), (-1, -1)]):
            for col, w in ((PAL.INK, 5), (color, 3)):
                pygame.draw.line(surf, col, (cx, cy), (cx + sx * L, cy), w)
                pygame.draw.line(surf, col, (cx, cy), (cx, cy + sy * L), w)

    def draw_search(self, surf, search, t, path_anim, show_sets=True):
        """A* visualisation: open set, closed set, current node and the final route."""
        c = self.c
        if not hasattr(self, "_set_tiles"):
            self._set_tiles = {}
            for name, col, a in (("closed", PAL.PURPLE, 120), ("open", PAL.YELLOW, 140)):
                tile = pygame.Surface((c, c), pygame.SRCALPHA)
                tile.fill(col + (a,))
                pygame.draw.rect(tile, shade(col, -0.3) + (200,), tile.get_rect(), 1)
                self._set_tiles[name] = tile
        ov = search.overlay()
        if show_sets:
            for n in ov.get("closed", ()):
                surf.blit(self._set_tiles["closed"], (self.ox + n[1] * c, self.oy + n[0] * c))
            for n in ov.get("open", ()):
                surf.blit(self._set_tiles["open"], (self.ox + n[1] * c, self.oy + n[0] * c))
            if ov.get("current"):
                cr = self.cell_rect(ov["current"])
                pygame.draw.rect(surf, PAL.INK, cr.inflate(4, 4), 4, border_radius=4)
                pygame.draw.rect(surf, PAL.WHITE, cr.inflate(2, 2), 2, border_radius=4)
            for n, f in ov.get("labels", {}).items():            # A*: f value inside every cell
                txt = f"{f:g}"
                img = font.render(txt, 2 if len(txt) <= 2 else 1, PAL.INK)
                surf.blit(img, img.get_rect(center=self.cell_center(n)))
            if ov.get("paths"):                      # SA / GA candidate routes
                layer = pygame.Surface((C.MAP_W, C.MAP_H), pygame.SRCALPHA)
                style = {"population": (PAL.PINK + (120,), 3), "current": (PAL.ORANGE + (230,), 5),
                         "best": (PAL.TURQUOISE + (255,), 5)}
                for kind, path in ov["paths"]:
                    if len(path) < 2:
                        continue
                    col, w = style[kind]
                    pts = [(p[1] * c + c // 2, p[0] * c + c // 2) for p in path]
                    if kind != "population":
                        pygame.draw.lines(layer, PAL.INK + (255,), False, pts, w + 4)
                    pygame.draw.lines(layer, col, False, pts, w)
                surf.blit(layer, (self.ox, self.oy))
            blink = int(t * 6) % 2 == 0
            for n in ov.get("removed", ()):                     # SA: piece being replaced
                cr = self.cell_rect(n).inflate(-10, -10)
                pygame.draw.line(surf, PAL.RED, cr.topleft, cr.bottomright, 3)
                pygame.draw.line(surf, PAL.RED, cr.topright, cr.bottomleft, 3)
            for n in ov.get("flash", ()):                       # SA: new piece being tried
                if blink:
                    pygame.draw.rect(surf, PAL.YELLOW, self.cell_rect(n).inflate(-4, -4), 3, border_radius=4)
            for n in ov.get("mutated", ()):                     # GA: cells added by mutation
                pygame.draw.circle(surf, PAL.PURPLE, self.cell_center(n), 5)
                pygame.draw.circle(surf, PAL.INK, self.cell_center(n), 5, 1)
            for n in ov.get("joins", ()):                       # GA: crossover join points
                x, y = self.cell_center(n)
                pts = [(x, y - 9), (x + 9, y), (x, y + 9), (x - 9, y)]
                pygame.draw.polygon(surf, PAL.INK, pts)
                pygame.draw.polygon(surf, PAL.WHITE, [(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)])
        r = search.result
        if r and r.found and len(r.path) > 1:
            pts = [self.cell_center(p) for p in r.path]
            k = int(path_anim)
            shown = pts[:k + 1]
            if k < len(pts) - 1:      # partial segment for a smooth draw-on effect
                a, b = pts[k], pts[k + 1]
                f = path_anim - k
                shown.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            if len(shown) > 1:
                pygame.draw.lines(surf, PAL.INK, False, shown, 10)
                pygame.draw.lines(surf, PAL.TURQUOISE, False, shown, 6)
                for i, p in enumerate(shown):        # marching light dots
                    if int(i - t * 10) % 4 == 0:
                        surf.fill(PAL.WHITE, (p[0] - 2, p[1] - 2, 4, 4))

    def draw_hazard_cells(self, surf, cells, t):
        """Red pulsing tiles: cells that are blocked RIGHT NOW (A* treats them as walls)."""
        a = int(70 + 50 * math.sin(t * 8))
        tile = pygame.Surface((self.c, self.c), pygame.SRCALPHA)
        tile.fill(PAL.RED + (a,))
        pygame.draw.rect(tile, PAL.RED + (230,), tile.get_rect(), 2)
        for cell in cells:
            surf.blit(tile, self.cell_rect(cell))

    def draw_hazards(self, surf, hazards, t):
        c = self.c
        for h in hazards.items:
            x = self.ox + (h.col + 0.5) * c
            y = self.oy + (h.row + 0.5) * c
            if h.kind == "bird":
                img = sprites.bird(int(t * 8 + h.group), 3, PAL.INK)
                if h.vc < 0:
                    img = pygame.transform.flip(img, True, False)
                surf.blit(img, img.get_rect(center=(x, y - 6 + math.sin(t * 5 + h.col) * 3)))
            else:
                pygame.draw.ellipse(surf, (30, 30, 60), (x - 10, y + 8, 20, 6))
                img = sprites.drone(PAL.CORAL, 1, int(t * 30))
                surf.blit(img, img.get_rect(center=(x, y - 8)))

    PREVIEW = {"tall": PAL.NAVY3, "low": PAL.PINK, "nofly": PAL.RED, "erase": PAL.CREAM,
               "pad": PAL.TURQUOISE, "drop": PAL.CORAL}

    def draw_tool_preview(self, surf, cell, tool, ok, t):
        """Ghost of the selected tool under the mouse; red cursor if the action is invalid."""
        r = self.cell_rect(cell)
        ghost = pygame.Surface(r.size, pygame.SRCALPHA)
        ghost.fill(self.PREVIEW[tool] + (int(110 + 40 * math.sin(t * 6)),))
        surf.blit(ghost, r)
        self.draw_cursor(surf, cell, t, PAL.YELLOW if ok else PAL.RED)

    def draw_selection(self, surf, cell, t):
        r = self.cell_rect(cell)
        pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), 3, border_radius=4)
        pygame.draw.rect(surf, PAL.WHITE if int(t * 4) % 2 else PAL.TURQUOISE, r.inflate(2, 2), 2, border_radius=4)

    def draw_drone(self, surf, drone, t, body, happy=False):
        c = self.c
        px = self.ox + (drone.pos[1] + 0.5) * c
        py = self.oy + (drone.pos[0] + 0.5) * c
        if drone.bump > 0:
            k = math.sin(drone.bump / 0.25 * math.pi) * 7
            px += drone.heading[1] * k
            py += drone.heading[0] * k
        alt = drone.altitude
        depleted = drone.state.name == "DEPLETED"
        bob = math.sin(t * 4) * 2 * alt
        over_roof = self.layout.get(drone.cell) == CellType.LOW_BUILDING or (
            drone.state.name == "MOVING" and self.layout.get(drone._to) == CellType.LOW_BUILDING)
        self.climb += ((1.0 if over_roof else 0.0) - self.climb) * 0.15
        lift = alt * (14 + self.climb * 12) + bob
        sh = pygame.Surface((30, 10), pygame.SRCALPHA)
        sw = int(30 * (1 - 0.35 * alt))
        pygame.draw.ellipse(sh, (10, 10, 40, 80), ((30 - sw) // 2, 0, sw, 10))
        surf.blit(sh, (px - 15, py + 6))
        frame = int(t * (32 if alt > 0 else 0)) if not depleted else 0
        img = sprites.drone(shade(body, -0.45) if depleted else body, 2, frame,
                            blink=(t % 3.3) < 0.13 or depleted, carrying=drone.carrying, happy=happy)
        if drone.state.name == "MOVING" and drone.heading[1]:
            img = pygame.transform.rotate(img, -drone.heading[1] * 8)
        surf.blit(img, img.get_rect(center=(px, py - lift - 6)))
        return px, py - lift - 6


class Ambient:
    """Decorative life: cars, smoke, cloud shadows, birds, other drones.
    Purely visual in Phase 1 (birds and drones become real obstacles later)."""

    CAR_COLORS = [PAL.CORAL, PAL.YELLOW, PAL.TURQUOISE, PAL.PINK, PAL.WHITE, PAL.PURPLE]

    def __init__(self, renderer):
        self.r = renderer
        c = renderer.c
        rng = random.Random(5)
        self.cars = []
        for row in renderer.road_rows:
            for i in range(1):
                d = 1 if row % 2 == 0 else -1
                self.cars.append(["h", row, rng.uniform(0, C.MAP_W), d, rng.uniform(40, 70), rng.choice(self.CAR_COLORS)])
        for col in renderer.road_cols:
            for i in range(1):
                d = 1 if col % 2 == 0 else -1
                self.cars.append(["v", col, rng.uniform(0, C.MAP_H), d, rng.uniform(35, 60), rng.choice(self.CAR_COLORS)])
        self.clouds = [[rng.uniform(0, C.MAP_W), rng.uniform(0, C.MAP_H - 60), rng.uniform(10, 16), rng.randrange(99)] for _ in range(2)]
        self.flocks, self.drones = [], []
        self.flock_timer, self.drone_timer = 3.0, 6.0
        self.smoke = Particles()
        self.wildlife = True       # decorative birds/drones (off when real ones fly)

    def update(self, dt):
        for car in self.cars:
            span = C.MAP_W if car[0] == "h" else C.MAP_H
            car[2] = (car[2] + car[3] * car[4] * dt) % (span + 24)
        for cl in self.clouds:
            cl[0] += cl[2] * dt
            if cl[0] > C.MAP_W + 40:
                cl[0], cl[1] = -160, random.uniform(0, C.MAP_H - 60)
        self.flock_timer -= dt
        if self.flock_timer <= 0 and self.wildlife:
            self.flock_timer = random.uniform(12, 20)
            d = random.choice([1, -1])
            x0 = -30 if d > 0 else C.MAP_W + 30
            y0 = random.uniform(60, C.MAP_H - 60)
            self.flocks.append([[x0 - d * i * 22, y0 + abs(i - 1.5) * 14, random.random()] for i in range(4)] + [d])
        for f in self.flocks:
            for b in f[:-1]:
                b[0] += f[-1] * 60 * dt
        self.flocks = [f for f in self.flocks if -120 < f[0][0] < C.MAP_W + 120]
        self.drone_timer -= dt
        if self.drone_timer <= 0 and self.wildlife:
            self.drone_timer = random.uniform(18, 28)
            y = random.uniform(40, C.MAP_H - 40)
            d = random.choice([1, -1])
            self.drones.append([-40 if d > 0 else C.MAP_W + 40, y, d * 75, random.uniform(-12, 12),
                                random.choice([PAL.CORAL, PAL.TURQUOISE, PAL.PINK, PAL.MINT])])
        for dr in self.drones:
            dr[0] += dr[2] * dt; dr[1] += dr[3] * dt
        self.drones = [d for d in self.drones if -60 < d[0] < C.MAP_W + 60]
        for ch in self.r.chimneys:
            ch[2] -= dt
            if ch[2] <= 0:
                ch[2] = random.uniform(1.4, 2.2)
                self.smoke.smoke((ch[0], ch[1]))
        self.smoke.update(dt)

    def draw_ground(self, surf):
        ox, oy, c = self.r.ox, self.r.oy, self.r.c
        for axis, line, pos, d, _, col in self.cars:
            img = sprites.car(col, axis == "h")
            if axis == "h":
                img = img if d > 0 else pygame.transform.flip(img, True, False)
                surf.blit(img, (ox + pos - 12, oy + line * c + c // 2 + (3 if d > 0 else -10)))
            else:
                img = img if d > 0 else pygame.transform.flip(img, False, True)
                surf.blit(img, (ox + line * c + c // 2 + (-10 if d > 0 else 3), oy + pos - 12))
        self.smoke.draw(surf)

    def draw_shadows(self, surf):
        for x, y, _, seed in self.clouds:
            surf.blit(sprites.cloud(seed, 3, shadow=True), (self.r.ox + x + 40, self.r.oy + y + 50))

    def draw_sky(self, surf, t):
        ox, oy = self.r.ox, self.r.oy
        for f in self.flocks:
            for x, y, ph in f[:-1]:
                img = sprites.bird(int(t * 7 + ph * 4))
                if f[-1] < 0:
                    img = pygame.transform.flip(img, True, False)
                surf.blit(img, (ox + x, oy + y + math.sin(t * 3 + ph * 6) * 4))
        for x, y, _, _, col in self.drones:
            pygame.draw.ellipse(surf, (40, 40, 70), (ox + x - 8, oy + y + 22, 16, 5))
            surf.blit(sprites.drone(col, 1, int(t * 30)), (ox + x - 13, oy + y - 12))
        for x, y, _, seed in self.clouds:
            surf.blit(sprites.cloud(seed, 3), (ox + x, oy + y))
