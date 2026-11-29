"""Top status bar (HUD) and right-hand control panel."""
import math
import pygame
import config as C
from config import PAL
from environment.grid import CellType
from environment.obstacles import RULES
from environment.map_editor import TOOL_ORDER
from gui.battle import ALGO_COLORS, ALGO_NAMES
from simulation.drone import DroneState
from gui import font, sprites
from gui.widgets import Button, draw_panel

SEARCH_KEYS = {
    "A*": [("OPEN", PAL.YELLOW), ("CLOSED", PAL.PURPLE), ("CURRENT", PAL.WHITE), ("PATH", PAL.TURQUOISE)],
    "SA": [("TRYING", PAL.ORANGE), ("BEST", PAL.TURQUOISE)],
    "GA": [("ROUTES", PAL.PINK), ("BEST", PAL.TURQUOISE)],
}
TERRAIN_NAMES = ["PLAZA", "ROAD", "GRASS", "PARK TREE", "POND", "PAD"]


def pill(surf, x, text, icon=None, color=PAL.NAVY2, text_color=PAL.CREAM, icon_color=PAL.YELLOW):
    label = font.render(text, 2, text_color)
    w = label.get_width() + 20 + (26 if icon else 0)
    r = pygame.Rect(x, 7, w, 26)
    pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), border_radius=9)
    pygame.draw.rect(surf, color, r, border_radius=8)
    tx = r.x + 10
    if icon:
        surf.blit(font.icon(icon, 2, icon_color), (tx, r.y + 4))
        tx += 26
    surf.blit(label, (tx, r.y + 6))
    return r.right + 10


class HUD:
    def __init__(self, game):
        self.game = game
        self.shown_score = 0.0

    def update(self, dt, sim):
        self.shown_score += (sim.score - self.shown_score) * min(1, dt * 6)

    def draw(self, surf, sim, t):
        surf.fill(PAL.NAVY, (0, 0, C.SCREEN_W, C.HUD_H))
        surf.fill(PAL.TURQUOISE, (0, C.HUD_H - 3, C.SCREEN_W, 3))
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        surf.blit(sprites.drone(skin, 1, int(t * 30)), (8, 7))
        x = font.draw(surf, "SMART DRONE", (40, 13), 2, PAL.YELLOW, shadow=PAL.INK).right + 16
        editing = self.game.scenes["game"].editing
        x = pill(surf, x, "MAP EDITOR" if editing else "DELIVERY", "grid" if editing else "flag", icon_color=PAL.CORAL)
        d = sim.drone
        if d.state == DroneState.DEPLETED:
            x = pill(surf, x, "OUT OF POWER", "bolt", PAL.RED, PAL.WHITE, PAL.WHITE)
        elif d.carrying:
            x = pill(surf, x, "PACKAGE LOADED", "box", icon_color=PAL.KRAFT)
        else:
            x = pill(surf, x, "RETURN TO PAD", "check", icon_color=PAL.GREEN_OK)
        # battery bar
        b = d.battery / C.BATTERY_CAPACITY
        col = PAL.GREEN_OK if b > 0.5 else (PAL.YELLOW if b > C.BATTERY_LOW / 100 else PAL.RED)
        if b <= C.BATTERY_LOW / 100 and int(t * 4) % 2:
            col = PAL.WHITE
        r = pygame.Rect(x, 9, 110, 22)
        pygame.draw.rect(surf, PAL.INK, r.inflate(4, 4), border_radius=5)
        surf.fill(PAL.INK, (r.right + 2, r.y + 6, 5, 10))
        pygame.draw.rect(surf, PAL.NAVY3, r, border_radius=4)
        if b > 0:
            pygame.draw.rect(surf, col, (r.x + 2, r.y + 2, int((r.w - 4) * b), r.h - 4), border_radius=3)
        font.draw(surf, f"{int(d.battery)}%", r.center, 2, PAL.INK, "center")
        x = r.right + 18
        pill(surf, x, f"DELIVERIES {sim.deliveries}", "star", icon_color=PAL.YELLOW)
        score = font.render(f"{int(round(self.shown_score)):06d}", 2, PAL.YELLOW, shadow=PAL.INK)
        surf.blit(score, (C.SCREEN_W - score.get_width() - 12, 13))
        font.draw(surf, "SCORE", (C.SCREEN_W - score.get_width() - 22, 13), 2, PAL.CREAM, "topright")


class ControlPanel:
    """Right-hand panel. The middle area switches between:
    INSPECTOR+LEGEND (normal), AI BRAIN (AI vision on), TOOLS+LEGEND (map editor)."""

    def __init__(self, game, scene):
        self.game, self.scene = game, scene
        x0, w = C.PANEL_X + 10, C.PANEL_W - 20
        bw = (w - 8) // 2
        x1 = x0 + bw + 8
        s = scene
        self.find_btn = Button(game, (x0, 166, w - 82, 38), "FIND PATH", s.primary_action, "play", PAL.YELLOW, sound=None)
        self.algo_btn = Button(game, (x0 + w - 74, 166, 74, 38), "A*", s.cycle_algo, None, PAL.TURQUOISE, sound="select")
        self.battle_btn = Button(game, (x0, 640, bw, 36), "BATTLE", s.start_battle, "star", PAL.ORANGE, sound="start")
        self.dyn_btn = Button(game, (C.SCREEN_W - 420, 5, 160, 30), "BIRDS OFF", s.toggle_dynamic, None, PAL.NAVY3, PAL.CREAM)
        self.music_btn = Button(game, (C.SCREEN_W - 252, 5, 44, 30), "", s.toggle_music, "music", PAL.MINT)
        self.pause_btn = Button(game, (x0, 212, bw, 38), "PAUSE", s.toggle_pause, "pause", PAL.MINT)
        self.edit_btn = Button(game, (x0, 258, bw, 38), "EDIT", s.toggle_edit, "grid", PAL.SKY)
        self.ai_btn = Button(game, (x1, 258, bw, 38), "AI ON", s.toggle_ai, "bolt", PAL.PURPLE, PAL.WHITE)
        tool_style = {"tall": ("TALL", PAL.NAVY3, PAL.WHITE), "low": ("LOW", PAL.PINK, PAL.INK),
                      "nofly": ("NO-FLY", PAL.RED, PAL.WHITE), "erase": ("ERASE", PAL.CREAM, PAL.INK),
                      "pad": ("PAD", PAL.TURQUOISE, PAL.INK), "drop": ("DROP", PAL.CORAL, PAL.INK)}
        self.tool_btns = {}
        for i, name in enumerate(TOOL_ORDER):
            label, col, tcol = tool_style[name]
            self.tool_btns[name] = Button(game, (x0 + (i % 2) * (bw + 8), 386 + (i // 2) * 32, bw, 26),
                                          f"{i + 1} {label}", lambda n=name: s.set_tool(n), None, col, tcol, sound="select")
        self.buttons = [
            self.find_btn, self.algo_btn, self.battle_btn, self.music_btn, self.dyn_btn, self.pause_btn,
            Button(game, (x1, 212, bw, 38), "RESET", s.reset, "reset", PAL.CORAL),
            self.edit_btn, self.ai_btn,
            Button(game, (x0, 304, bw, 38), "HELP", s.show_welcome, "help", PAL.SKY_LIGHT),
            Button(game, (x1, 304, bw, 38), "MENU", lambda: game.change_scene("menu"), "menu", PAL.PINK),
            Button(game, (x1, 640, bw, 36), "SETTINGS", lambda: game.change_scene("settings", return_to="game"), None, PAL.TURQUOISE),
        ]

    def _active(self):
        return self.buttons + (list(self.tool_btns.values()) if self.scene.editing else [])

    def handle(self, e):
        return any(b.handle(e) for b in self._active())

    def update(self, dt):
        sc = self.scene
        self.pause_btn.text, self.pause_btn.icon = ("RESUME", "play") if sc.sim.paused else ("PAUSE", "pause")
        self.pause_btn.enabled = not sc.editing
        self.edit_btn.text, self.edit_btn.icon = ("DONE", "check") if sc.editing else ("EDIT", "grid")
        self.ai_btn.text = "AI ON" if sc.ai_vision else "AI OFF"
        self.find_btn.text, self.find_btn.enabled = sc.primary_state()
        self.algo_btn.text = sc.algo
        self.algo_btn.color = ALGO_COLORS[sc.algo]
        self.algo_btn.enabled = sc.battle is None
        self.battle_btn.enabled = sc.can_battle()
        on = sc.sim.dynamic
        self.dyn_btn.text = "BIRDS ON" if on else "BIRDS OFF"
        self.dyn_btn.color, self.dyn_btn.text_color = (PAL.ORANGE, PAL.INK) if on else (PAL.NAVY3, PAL.CREAM)
        music = self.game.settings["music_on"] and not self.game.settings["muted"]
        self.music_btn.icon, self.music_btn.color = ("music", PAL.MINT) if music else ("mute", PAL.NAVY3)
        self.ai_btn.color = PAL.PURPLE if sc.ai_vision else PAL.NAVY3
        for name, b in self.tool_btns.items():
            b.focus = name == sc.tool
        for b in self._active():
            b.update(dt)

    # ------------------------------------------------------------------
    def draw(self, surf, t):
        x0, w = C.PANEL_X, C.PANEL_W
        surf.fill(PAL.NAVY, (x0, C.HUD_H, w, C.SCREEN_H - C.HUD_H))
        for i in range(C.HUD_H, C.SCREEN_H, 8):
            surf.fill(PAL.INK, (x0, i, 2, 4))
        sc, sim = self.scene, self.scene.sim
        self._mission(surf, pygame.Rect(x0 + 8, C.HUD_H + 8, w - 16, 96), t)
        font.draw(surf, "CONTROLS", (x0 + 12, 150), 2, PAL.SKY_LIGHT)
        for b in self.buttons:
            b.draw(surf)
        if sc.editing:
            tr = pygame.Rect(x0 + 8, 352, w - 16, 132)
            draw_panel(surf, tr, title="TOOLS")
            for name, b in self.tool_btns.items():
                if name == sc.tool:
                    pygame.draw.rect(surf, PAL.WHITE, b.rect.inflate(6, 8).move(0, int(b.lift)), 2, border_radius=9)
                b.draw(surf)
            self._legend(surf, pygame.Rect(x0 + 8, 492, w - 16, 140))
        elif sc.ai_vision:
            self._ai(surf, pygame.Rect(x0 + 8, 352, w - 16, 280), t)
        else:
            self._inspector(surf, pygame.Rect(x0 + 8, 352, w - 16, 126))
            self._legend(surf, pygame.Rect(x0 + 8, 486, w - 16, 146))
        hint = "1-6 TOOLS  CTRL+Z" if sc.editing else "1-3 ALGO  C BATTLE"
        font.draw(surf, hint, (x0 + 12, 690), 2, PAL.SKY_LIGHT)

    def _mission(self, surf, mr, t):
        sc, d = self.scene, self.scene.sim.drone
        draw_panel(surf, mr, title="MAP EDITOR" if sc.editing else "MISSION")
        if sc.editing:
            lines, col = ["L-CLICK/DRAG: PAINT", "R-CLICK: ERASE", "ROUTE OK" if sc.route_ok else "NO ROUTE TO DROP!"], PAL.CREAM
        elif d.state == DroneState.DEPLETED:
            lines, col = ["BATTERY EMPTY!", "PRESS RESET TO", "TRY AGAIN."], PAL.RED
        elif d.carrying:
            lines, col = ["FLY TO THE RED", "DROP ZONE (ARROWS)", "F: AI FINDS A PATH"], PAL.CREAM
        else:
            lines, col = ["DELIVERED! FLY", "BACK TO THE PAD", "F: AI FINDS A PATH"], PAL.MINT
        for i, ln in enumerate(lines):
            c = col
            if sc.editing and i == 2:
                c = PAL.GREEN_OK if sc.route_ok else (PAL.RED if int(t * 3) % 2 else PAL.ORANGE)
            font.draw(surf, ln, (mr.x + 12, mr.y + 30 + i * 20), 2, c)

    def _inspector(self, surf, ir):
        sim = self.scene.sim
        draw_panel(surf, ir, title="INSPECTOR")
        cell = self.scene.selected or self.scene.hover
        if cell is None:
            font.draw(surf, "HOVER OR CLICK", (ir.x + 12, ir.y + 40), 2, PAL.CREAM)
            font.draw(surf, "A MAP CELL", (ir.x + 12, ir.y + 62), 2, PAL.CREAM)
            return
        ctype = sim.grid.get(cell)
        rule = RULES[ctype]
        font.draw(surf, f"ROW {cell[0]}  COL {cell[1]}", (ir.x + 12, ir.y + 34), 2, PAL.SKY_LIGHT)
        font.draw(surf, rule.label, (ir.x + 12, ir.y + 56), 2, PAL.YELLOW)
        detail = (sprites.STYLE_NAMES.get(self.scene.renderer.styles.get(cell), "")
                  if ctype in (CellType.BUILDING, CellType.LOW_BUILDING) else TERRAIN_NAMES[sim.layout.terrain[cell[0]][cell[1]]])
        if ctype in (CellType.NO_FLY_ZONE, CellType.START, CellType.DESTINATION):
            detail = rule.description
        font.draw(surf, detail, (ir.x + 12, ir.y + 78), 2, PAL.CREAM)
        if rule.blocks_flight:
            txt, col = "FLYABLE: NO", PAL.RED
        elif rule.move_cost > 1:
            txt, col = f"FLYABLE: {rule.move_cost:g}X COST", PAL.ORANGE
        else:
            txt, col = "FLYABLE: YES", PAL.GREEN_OK
        font.draw(surf, txt, (ir.x + 12, ir.y + 100), 2, col)

    def _legend(self, surf, lr):
        sim, rend = self.scene.sim, self.scene.renderer
        draw_panel(surf, lr, title="LEGEND")
        samples = [(sim.grid.start, "DRONE PAD"), (sim.grid.destination, "DROP ZONE")]
        for ctype, name in ((CellType.LOW_BUILDING, "LOW: FLY OVER"), (CellType.BUILDING, "TALL: BLOCKED"), (CellType.NO_FLY_ZONE, "NO-FLY ZONE")):
            cells = sim.grid.cells_of_type(ctype)
            if cells:
                samples.append((cells[len(cells) // 2], name))
        step = (lr.h - 36) // max(1, len(samples))
        for i, (cell, name) in enumerate(samples):
            yy = lr.y + 32 + i * step
            tile = pygame.transform.scale(rend.static.subsurface((cell[1] * rend.c, cell[0] * rend.c, rend.c, rend.c)), (18, 18))
            pygame.draw.rect(surf, PAL.INK, (lr.x + 12, yy - 2, 22, 22), border_radius=3)
            surf.blit(tile, (lr.x + 14, yy))
            font.draw(surf, name, (lr.x + 44, yy + 2), 2, PAL.CREAM)

    def _ai(self, surf, r, t):
        """AI BRAIN card: live statistics of the running planner + colour key."""
        search = self.scene.search
        draw_panel(surf, r, title="AI BRAIN")
        key = search.short if search else self.scene.algo
        font.draw(surf, key, (r.right - 12, r.y + 10), 2, ALGO_COLORS[key], "topright")
        if search is None:
            status, col = "PRESS F OR N", PAL.CREAM
        elif not search.done:
            status, col = "SEARCHING" + "." * (int(t * 4) % 4), PAL.YELLOW
        elif search.result.found:
            status, col = "PATH FOUND!", PAL.GREEN_OK
        else:
            status, col = "NO PATH EXISTS!", PAL.RED
        font.draw(surf, status, (r.x + 12, r.y + 34), 2, col)
        rows = search.stats() if search else [("ALGO", ALGO_NAMES[self.scene.algo])] + \
            [(k, "-") for k in ("PATH LENGTH", "PATH COST", "CPU TIME")]
        for i, (label, value) in enumerate(rows):
            y = r.y + 58 + i * 20
            font.draw(surf, label, (r.x + 12, y), 2, PAL.SKY_LIGHT)
            font.draw(surf, str(value), (r.right - 12, y), 2, PAL.YELLOW, "topright")
        if search:                                    # live explanation of the last step
            head, formula = search.explain()
            pygame.draw.rect(surf, PAL.INK, (r.x + 10, r.y + 182, r.w - 20, 46), border_radius=6)
            font.draw(surf, head, (r.x + 18, r.y + 188), 2, PAL.WHITE)
            font.draw(surf, formula, (r.x + 18, r.y + 208), 2, PAL.PINK)
        key_y = r.y + 238
        surf.fill(PAL.NAVY3, (r.x + 10, key_y - 8, r.w - 20, 2))
        for i, (label, col) in enumerate(SEARCH_KEYS[key]):
            x, y = r.x + 12 + (i % 2) * 116, key_y + (i // 2) * 20
            pygame.draw.rect(surf, PAL.INK, (x, y, 18, 18), border_radius=3)
            pygame.draw.rect(surf, col, (x + 2, y + 2, 14, 14), border_radius=2)
            font.draw(surf, label, (x + 26, y + 3), 2, PAL.CREAM)
