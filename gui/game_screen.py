"""Main game screen: map + HUD + control panel. Glues the Simulation and the AI to the GUI.

Game loop for the player:
  1. F  -> A* searches for the cheapest route (animated in AI vision mode)
  2. F  -> the drone flies that route by itself (or fly by hand with the arrows)
  3. deliver at the drop zone, then come back to the pad  -> YOU WIN
     battery hits 0 on the way                           -> YOU LOSE
"""
import math
import pygame
import config as C
from config import PAL
from core.scene import Scene
from algorithms.astar import AStar
from algorithms import registry
from gui.battle import BattleDialog, ALGO_NAMES, ALGO_COLORS
from environment.obstacles import RULES
from environment.map_editor import MapEditor, TOOL_ORDER, TOOLS
from simulation.simulation import Simulation
from gui import font, sprites
from gui.dialogs import Dialog
from gui.slides import SlideDialog
from gui.effects import Particles, Popups
from gui.hud import HUD, ControlPanel, TERRAIN_NAMES
from environment.grid import CellType
from gui.map_renderer import MapRenderer, Ambient

KEYS = {pygame.K_UP: (-1, 0), pygame.K_w: (-1, 0), pygame.K_DOWN: (1, 0), pygame.K_s: (1, 0),
        pygame.K_LEFT: (0, -1), pygame.K_a: (0, -1), pygame.K_RIGHT: (0, 1), pygame.K_d: (0, 1)}
PATH_DRAW_SPEED = 10       # route cells drawn per second


class GameScene(Scene):
    def __init__(self, game):
        super().__init__(game)
        self.sim = Simulation()
        self.renderer = MapRenderer()
        self.ai_vision = True           # animate the search on the map
        self.algo = "A*"                # selected path-finding algorithm
        self.hud = HUD(game)
        self.panel = ControlPanel(game, self)
        self.reset(sound=False)

    # ---------------- commands (also used by panel buttons) ----------------
    def reset(self, sound=True, new_city=False):
        self.sim.reset(new_city)
        self.renderer.build(self.sim.layout)
        self.ambient = Ambient(self.renderer)
        self.fx, self.popups = Particles(), Popups()
        self.hover = self.selected = None
        self.editor = MapEditor(self.sim.layout)
        self.editing, self.tool, self.paint = False, "tall", None
        self.route_ok = self.editor.route_exists()
        self.search, self.path_anim, self._step_acc, self.manual_steps = None, 0.0, 0.0, False
        self.dialog = None
        self.battle = None
        self._card_close = None
        self.replans, self._retry = 0, 0.0
        self.world_t = 0.0
        self.happy = 0.0
        if sound:
            self.popups.add("A NEW CITY!" if new_city else "CITY RESET!", self.renderer.rect.center, PAL.MINT, 3)

    def toggle_pause(self):
        if not self.editing:
            self.sim.toggle_pause()

    def on_enter(self, new_game=False, **_):
        if new_game:
            self.reset(sound=False, new_city=True)
            self.show_welcome()

    # ---------------- guidance ----------------
    def show_welcome(self):
        """Intro slides: project, map rules, A*, editor, how to win."""
        self.dialog = SlideDialog(self.game, self, self.close_dialog)

    def close_dialog(self):
        self.dialog = None

    def hint(self):
        """One short sentence telling the player what to do next."""
        d, s = self.sim.drone, self.search
        if self.battle:
            b = self.battle
            return f"ALGORITHM BATTLE {3 - len(b['queue'])}/3: {ALGO_NAMES[b['current']]} IS SEARCHING..."
        if self.editing:
            return "PAINT WITH THE MOUSE.  PRESS E (DONE) WHEN FINISHED."
        if d.state.name == "DEPLETED":
            return "OUT OF BATTERY!  PRESS R TO TRY AGAIN."
        if s and not s.done:
            if self.manual_steps:
                return "STEP MODE: PRESS N FOR THE NEXT NODE, F TO RUN AUTOMATICALLY."
            return {"A*": "A* IS SEARCHING... YELLOW = WAITING TO CHECK, PURPLE = CHECKED.  (N = STEP)",
                    "SA": "ANNEALING: ORANGE = ROUTE BEING TRIED, TEAL = BEST SO FAR.  (N = STEP)",
                    "GA": "EVOLVING: PINK = POPULATION OF ROUTES, TEAL = FITTEST.  (N = STEP)"}[s.short]
        if s and s.done and not s.result.found:
            return "NO ROUTE EXISTS!  PRESS E TO EDIT THE MAP."
        if self._retry > 0:
            return "BIRDS ARE BLOCKING EVERY WAY - THE DRONE WAITS FOR A GAP..."
        if self.sim.autopilot:
            if self.sim.dynamic and self.replans:
                return f"FOLLOWING THE A* ROUTE - RE-PLANNED {self.replans} TIMES AROUND BIRDS."
            return "THE DRONE IS FOLLOWING THE A* ROUTE..."
        if s and s.done and s.result.found:
            return "ROUTE FOUND!  PRESS F AGAIN TO SEND THE DRONE."
        if not d.carrying:
            return "DELIVERED!  PRESS F TO FIND THE WAY BACK TO THE PAD."
        return "PRESS F TO LET THE AI FIND THE CHEAPEST ROUTE TO THE DROP ZONE."

    # ---------------- AI (A*) ----------------
    def primary_state(self):
        """Label + enabled flag for the big FIND PATH / FLY button."""
        s = self.search
        if self.battle:
            return "BATTLE...", False
        if self.editing or self.sim.drone.state.name == "DEPLETED":
            return "FIND PATH", False
        if self.sim.autopilot:
            return "FLYING...", False
        if s and not s.done:
            return ("RUN AUTO", True) if self.manual_steps else ("SEARCHING...", False)
        if s and s.result.found and s.result.path[0] == self.sim.drone.cell:
            return "FLY ROUTE", True
        return "FIND PATH", True

    def primary_action(self):
        label, ok = self.primary_state()
        if not ok:
            return
        self.game.audio.play("start")
        if label == "RUN AUTO":
            self.manual_steps = False
        elif label == "FLY ROUTE":
            self.replans = 0
            self.sim.follow_path(self.search.result.path)
        else:
            self.find_path()

    def find_path(self):
        """Ask A* for the cheapest route from the drone to its current target."""
        g = self.sim.grid
        target = g.destination if self.sim.drone.carrying else g.start
        self.search = registry.make(self.algo, g, self.sim.drone.cell, target)
        self.path_anim, self._step_acc, self.manual_steps = 0.0, 0.0, False
        if not self.ai_vision:
            self.search.run()          # instant, no animation
            self._search_done()

    def step_search(self):
        """N key: expand exactly one node (great for explaining A* step by step)."""
        if self.search is None or self.search.done:
            if self.editing:
                return
            self.find_path()
        self.manual_steps = True
        self.search.step()
        self.game.audio.play("move")
        if self.search.done:
            self._search_done()

    # ---------------- moving obstacles ----------------
    def toggle_dynamic(self):
        on = not self.sim.dynamic
        self.sim.set_dynamic(on)
        self.game.audio.play("select" if on else "click")
        self.popups.add("MOVING OBSTACLES ON!" if on else "MOVING OBSTACLES OFF",
                        self.renderer.rect.center, PAL.ORANGE if on else PAL.SKY_LIGHT, 3)

    def _replan(self):
        """A moving obstacle blocks the route: run A* again from where the drone is now."""
        g = self.sim.grid
        target = g.destination if self.sim.drone.carrying else g.start
        search = registry.make(self.algo, g, self.sim.drone.cell, target)
        search.run()                                   # instant - the drone is waiting in the air
        self.search, self.path_anim = search, float(len(search.result.path))
        self.replans += 1
        pos = self._drone_px()
        if search.result.found and self.sim.follow_path(search.result.path):
            self._retry = 0.0
            self.game.audio.play("select")
            self.popups.add(f"BLOCKED! {self.algo} RE-PLANNED (#{self.replans})", pos, PAL.ORANGE)
        else:
            self._retry = 0.6                          # no gap right now - wait and try again
            self.popups.add("WAITING FOR A GAP...", pos, PAL.ORANGE)

    # ---------------- algorithm choice + battle ----------------
    def set_algo(self, key):
        if self.battle is None:
            self.algo = key
            self.search = None

    def cycle_algo(self):
        self.set_algo(registry.ORDER[(registry.ORDER.index(self.algo) + 1) % 3])
        self.popups.add(ALGO_NAMES[self.algo], self.renderer.rect.center, ALGO_COLORS[self.algo], 3)

    def can_battle(self):
        return (not self.editing and self.battle is None and self.dialog is None and not self.sim.autopilot
                and self.sim.drone.state.name in ("LANDED", "HOVERING"))

    def start_battle(self):
        """Run A*, SA and GA one after another on the SAME start and goal, then compare."""
        if not self.can_battle():
            return
        g = self.sim.grid
        goal = g.destination if self.sim.drone.carrying else g.start
        self.battle = {"queue": list(registry.ORDER), "results": [], "start": self.sim.drone.cell, "goal": goal}
        self._next_battler()

    def _next_battler(self):
        b = self.battle
        if not b["queue"]:
            self._battle_done()
            return
        key = b["queue"].pop(0)
        b["current"], b["hold"] = key, 0.0
        self.search = registry.make(key, self.sim.grid, b["start"], b["goal"])
        self.path_anim, self._step_acc, self.manual_steps = 0.0, 0.0, False
        self.game.audio.play("start")

    def _update_battle(self, dt):
        b, s = self.battle, self.search
        if not s.done:
            self._step_acc += dt * s.battle_rate * self.game.settings["sim_speed"]
            n, self._step_acc = int(self._step_acc), self._step_acc % 1
            for _ in range(n):
                s.step()
                if s.done:
                    break
            return
        if b["hold"] == 0.0:                           # just finished: record the result
            b["results"].append({"short": s.short, "result": s.result, "history": list(s.history)})
            pos = self.renderer.cell_center(b["goal"])
            if s.result.found:
                self.game.audio.play("bonus")
                self.popups.add(f"{s.short}: COST {s.result.cost:g}", (pos[0], pos[1] - 30), ALGO_COLORS[s.short], 3)
            else:
                self.game.audio.play("fail")
                self.popups.add(f"{s.short}: NO ROUTE", (pos[0], pos[1] - 30), PAL.RED, 3)
        b["hold"] += dt
        if s.result.found:
            self.path_anim = min(len(s.result.path), self.path_anim + dt * 40)
        if b["hold"] > 1.6:
            self._next_battler()

    def _battle_done(self):
        results = self.battle["results"]
        self.battle = None
        self.search = None
        self.game.audio.play("success")

        def fly():
            from gui.battle import pick_winner
            w = pick_winner(results)
            self.close_dialog()
            if w:
                self.algo = w["short"]
                self.replans = 0
                self.sim.follow_path(w["result"].path)

        def again():
            self.close_dialog()
            self.start_battle()
        def bench():
            from gui.battle import BenchmarkDialog
            self.dialog = BenchmarkDialog(self.game, self.close_dialog)
        self.dialog = BattleDialog(self.game, results, fly, again, self.close_dialog, bench)

    def toggle_ai(self):
        self.ai_vision = not self.ai_vision

    def _search_done(self):
        r = self.search.result
        pos = self.renderer.cell_center(self.search.goal)
        self.manual_steps = False
        if r.found:
            self.game.audio.play("bonus")
            self.popups.add(f"ROUTE COST {r.cost:g}", (pos[0], pos[1] - 30), PAL.TURQUOISE)
        else:
            self.game.audio.play("fail")
            msg = "NO PATH EXISTS!" if self.search.short == "A*" else f"{self.search.short} FOUND NO ROUTE!"
            self.popups.add(msg, self.renderer.rect.center, PAL.RED, 3, 2.0)

    def _update_search(self, dt):
        s = self.search
        if s is None:
            return
        if not s.done:
            if self.manual_steps:
                return
            self._step_acc += dt * s.anim_rate * self.game.settings["sim_speed"]
            n, self._step_acc = int(self._step_acc), self._step_acc % 1
            for _ in range(n):
                s.step()
                self.game.audio.play("move", 0.5)
                if s.done:
                    self._search_done()
                    break
        elif s.result.found:
            self.path_anim = min(len(s.result.path), self.path_anim + dt * PATH_DRAW_SPEED)

    # ---------------- map editor ----------------
    def toggle_edit(self):
        self.editing = not self.editing
        self.paint, self.selected, self.search, self.battle = None, None, None, None
        self.sim.paused = False
        self.sim.respawn_drone()          # drone waits on the pad while the city changes
        self.sim.set_dynamic(self.sim.dynamic)   # clear moving obstacles while editing
        self._retry = 0.0
        if self.editing:
            self.popups.add("EDIT MODE", self.renderer.rect.center, PAL.SKY_LIGHT, 3)
        elif not self.route_ok:
            self.popups.add("WARNING: NO ROUTE TO DROP ZONE", self.renderer.rect.center, PAL.ORANGE, 2, 2.5)

    def set_tool(self, name):
        self.tool = name

    def _map_changed(self, cells=None):
        if cells is None:
            self.renderer.build(self.sim.layout)
        else:
            self.renderer.update_cells(cells)
        self.route_ok = self.editor.route_exists()
        self.search = None              # the map changed, old search is invalid

    def _paint(self, cell):
        tool, step, last = self.paint
        if cell is None or cell == last:
            return
        self.paint = (tool, step, cell)
        ok, reason = self.editor.apply(cell, tool, step)
        if ok:
            self._map_changed([ch[0] for ch in step[-2:]])   # this cell (+ old pad/drop if moved)
            self.game.audio.play("click" if tool == "erase" else "place")
            self.fx.burst(self.renderer.cell_center(cell), 8, [PAL.PLAZA, PAL.WHITE, PAL.YELLOW], 70, 200, 0.4, 3)
            if tool in ("pad", "drop"):
                self.sim.respawn_drone()
        elif reason:
            self.game.audio.play("blocked")
            self.popups.add(reason, self.renderer.cell_center(cell), PAL.RED)

    def undo(self):
        if self.editor.undo():
            self._map_changed()
            self.sim.respawn_drone()
            self.game.audio.play("land")
            self.popups.add("UNDO", self.renderer.rect.center, PAL.SKY_LIGHT, 3)

    # ---------------- settings shortcuts ----------------
    def toggle_grid(self):
        s = self.game.settings
        s["grid_lines"] = not s["grid_lines"]
        s.save()

    def toggle_mute(self):
        s = self.game.settings
        s["muted"] = not s["muted"]
        s.save()
        self.game.audio.apply()

    def toggle_music(self):
        s = self.game.settings
        s["music_on"] = not s["music_on"]
        if s["music_on"]:
            s["muted"] = False
        s.save()
        self.game.audio.apply()

    # ---------------- input ----------------
    def handle_event(self, e):
        if self.dialog:
            self.dialog.handle(e)
            return
        if self.panel.handle(e):
            return
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.selected
                and self._card_close and self._card_close.collidepoint(e.pos)):
            self.game.audio.play("click")              # X button on the info card
            self.selected = None
            return
        if self.editing and self._edit_event(e):
            return
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.renderer.pixel_to_cell(e.pos)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            cell = self.renderer.pixel_to_cell(e.pos)
            if e.button == 1 and cell:
                self.selected = None if cell == self.selected else cell
                if self.selected:
                    self.game.audio.play("select")
                    self.renderer.bounce[cell] = 0.35
            elif e.button == 3:
                self.selected = None
        elif e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_e:
                self.game.audio.play("click")
                self.toggle_edit()
            elif k == pygame.K_f:
                self.primary_action()
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3) and not self.editing:
                self.game.audio.play("select")
                self.set_algo(registry.ORDER[k - pygame.K_1])
                self.popups.add(ALGO_NAMES[self.algo], self.renderer.rect.center, ALGO_COLORS[self.algo], 3)
            elif k == pygame.K_c:
                self.game.audio.play("start")
                self.start_battle()
            elif k == pygame.K_n:
                self.step_search()
            elif k == pygame.K_b:
                self.toggle_dynamic()
            elif k == pygame.K_v:
                self.game.audio.play("click")
                self.toggle_ai()
            elif k in KEYS and not self.editing:
                self.sim.autopilot.clear()           # manual control overrides the autopilot
                self.sim.request_move(KEYS[k])
            elif k in (pygame.K_p, pygame.K_SPACE):
                self.game.audio.play("click")
                self.toggle_pause()
            elif k == pygame.K_r:
                self.game.audio.play("click")
                self.reset()
            elif k == pygame.K_g:
                self.toggle_grid()
            elif k == pygame.K_m:
                self.toggle_mute()
            elif k == pygame.K_l:
                self.game.change_scene("classroom", return_to="game")
            elif k == pygame.K_h:
                self.game.change_scene("tutorial", return_to="game")
            elif k == pygame.K_ESCAPE:
                if self.selected:
                    self.selected = None          # first Esc just closes the info card
                else:
                    self.game.change_scene("menu")

    def _edit_event(self, e):
        """Mouse/keys while editing. Returns True if the event was used."""
        if e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 3):
            cell = self.renderer.pixel_to_cell(e.pos)
            if cell is None:
                return False
            self.paint = (self.tool if e.button == 1 else "erase", self.editor.begin_step(), None)
            self._paint(cell)
            return True
        if e.type == pygame.MOUSEMOTION:
            self.hover = self.renderer.pixel_to_cell(e.pos)
            if self.paint:
                self._paint(self.hover)
            return True
        if e.type == pygame.MOUSEBUTTONUP and self.paint:
            self.editor.end_step(self.paint[1])
            self.paint = None
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_z and e.mod & pygame.KMOD_CTRL:
                self.undo()
                return True
            if pygame.K_1 <= e.key <= pygame.K_6:
                self.game.audio.play("select")
                self.tool = TOOL_ORDER[e.key - pygame.K_1]
                return True
        return False

    # ---------------- update ----------------
    def update(self, dt):
        self.popups.update(dt)
        self.panel.update(dt)
        self.hud.update(dt, self.sim)
        if self.dialog:
            self.dialog.update(dt)
            return                                   # the world waits while a card is open
        speed = self.game.settings["sim_speed"]
        world_dt = 0.0 if self.sim.paused else dt * speed
        if not self.sim.paused and not self.editing and self.sim.drone.ready:
            pressed = pygame.key.get_pressed()
            for k, d in KEYS.items():
                if pressed[k]:
                    self.sim.autopilot.clear()
                    self.sim.request_move(d)
                    break
        if not self.editing and self.battle is None:      # the world waits during a battle
            self.sim.update(world_dt)
            if self._retry > 0 and not self.sim.paused:
                self._retry -= world_dt
                if self._retry <= 0:
                    self._replan()
        self.ambient.wildlife = not self.sim.dynamic
        self._handle_sim_events()
        self.world_t += world_dt
        if self.game.settings["animations"] == "full":
            self.ambient.update(world_dt)
        if self.battle:
            self._update_battle(dt)
        elif not self.sim.paused:
            self._update_search(dt)
        self.fx.update(world_dt)
        self.happy = max(0.0, self.happy - dt)

    def _drone_px(self):
        d = self.sim.drone
        return (self.renderer.ox + (d.pos[1] + 0.5) * self.renderer.c,
                self.renderer.oy + (d.pos[0] + 0.5) * self.renderer.c - 20)

    def _handle_sim_events(self):
        play = self.game.audio.play
        for name, data in self.sim.pop_events():
            pos = self._drone_px()
            if name in ("delivered", "pickup"):
                self.search = None             # target changed: old route no longer useful
            if name == "takeoff":
                play("takeoff")
                self.fx.burst((pos[0], pos[1] + 26), 12, [PAL.PLAZA, PAL.WHITE], 90, 0, 0.5, 3)
            elif name == "move":
                play("move", 0.6)
            elif name == "blocked":
                play("blocked")
                label = RULES[data["kind"]].label if data["kind"] is not None else "MAP EDGE"
                self.popups.add(label + "!", pos, PAL.RED)
            elif name == "delivered":
                play("success")
                self.happy = 1.6
                self.fx.burst(pos, 40)
                self.popups.add(f"+{data['points']}", pos, PAL.YELLOW, 3)
                self.popups.add("NOW FLY BACK TO THE PAD!", (pos[0], pos[1] + 40), PAL.MINT, 2, 2.5)
            elif name == "pickup":
                play("pickup")
            elif name == "landed":
                play("land")
            elif name == "charged":
                play("bonus")
            elif name == "battery_low":
                play("battery")
                self.popups.add("LOW BATTERY!", pos, PAL.ORANGE)
            elif name == "path_blocked":
                self._replan()
            elif name == "hit":
                play("blocked")
                self.fx.burst(pos, 14, [PAL.WHITE, PAL.RED, PAL.CREAM], 120, 200, 0.5, 3)
                self.popups.add("OUCH! -4% BATTERY", pos, PAL.RED)
            elif name == "round_complete":
                self._win()
            elif name == "battery_empty":
                play("fail")
                self._lose()

    def _win(self):
        b = self.sim.drone.battery_at_landing
        stars = 3 if b >= 40 else 2 if b >= 20 else 1
        bonus = stars * 100
        self.sim.score += bonus
        self.game.audio.play("success")
        self.fx.burst(self._drone_px(), 60)
        self.dialog = Dialog(self.game, "YOU WIN!", [
            "PACKAGE DELIVERED AND THE DRONE IS HOME SAFE!",
            f"BATTERY LEFT {int(b)}%      STAR BONUS +{bonus}",
            f"TOTAL SCORE {self.sim.score}",
        ], [("NEXT DELIVERY", self.close_dialog, PAL.YELLOW), ("NEW CITY", self._new_city, PAL.CORAL)],
            PAL.GREEN_OK, stars=stars, mood="happy")

    def _lose(self):
        self.dialog = Dialog(self.game, "YOU LOSE!", [
            "THE BATTERY RAN OUT BEFORE THE DRONE GOT HOME.",
            "TIP: THE A* ROUTE (KEY F) IS THE CHEAPEST WAY.",
        ], [("TRY AGAIN", self._restart, PAL.YELLOW), ("MENU", lambda: self.game.change_scene("menu"), PAL.PINK)],
            PAL.RED, mood="sad")

    def _restart(self):
        self.reset(sound=True)

    def _new_city(self):
        self.reset(sound=True, new_city=True)

    # ---------------- draw ----------------
    def _fgh_tooltip(self, surf):
        """Show g, h and f of the hovered cell - great for explaining A*."""
        s, cell = self.search, self.hover
        g, h = s.g[cell], s.h(cell, s.goal)
        lines = [f"G {g:g}", f"H {h:g}", f"F {g + h:g}"]
        cr = self.renderer.cell_rect(cell)
        box = pygame.Rect(cr.right + 6, cr.y - 10, 78, 70)
        box.clamp_ip(self.renderer.rect)
        if box.colliderect(cr):
            box.right = cr.x - 6
        pygame.draw.rect(surf, PAL.INK, box.inflate(4, 4), border_radius=6)
        pygame.draw.rect(surf, PAL.NAVY2, box, border_radius=5)
        for i, (ln, col) in enumerate(zip(lines, (PAL.SKY_LIGHT, PAL.PINK, PAL.YELLOW))):
            font.draw(surf, ln, (box.x + 10, box.y + 8 + i * 20), 2, col)

    AI_NOTES = {
        CellType.EMPTY: ("A* COST: 1 PER MOVE", PAL.GREEN_OK),
        CellType.START: ("RECHARGE + RELOAD HERE", PAL.GREEN_OK),
        CellType.DESTINATION: ("THE AI ROUTE ENDS HERE", PAL.GREEN_OK),
        CellType.LOW_BUILDING: ("A* COST: 2.5 PER MOVE", PAL.ORANGE),
        CellType.BUILDING: ("A* MUST GO AROUND IT", PAL.RED),
        CellType.NO_FLY_ZONE: ("A* MUST GO AROUND IT", PAL.RED),
        CellType.DYNAMIC_OBSTACLE: ("A* MUST GO AROUND IT", PAL.RED),
    }

    def _cell_card(self, surf):
        """Info card next to the clicked cell: what it is and how the AI treats it."""
        cell = self.selected
        ctype = self.sim.grid.get(cell)
        rule = RULES[ctype]
        if ctype in (CellType.BUILDING, CellType.LOW_BUILDING):
            kind = sprites.STYLE_NAMES.get(self.renderer.styles.get(cell), "")
        else:
            kind = TERRAIN_NAMES[self.sim.layout.terrain[cell[0]][cell[1]]]
        if rule.blocks_flight:
            fly, fcol = "FLYABLE: NO", PAL.RED
        elif rule.move_cost > 1:
            fly, fcol = "FLYABLE: YES (CLIMB)", PAL.ORANGE
        else:
            fly, fcol = "FLYABLE: YES", PAL.GREEN_OK
        note, ncol = self.AI_NOTES[ctype]
        lines = [(f"ROW {cell[0]}  COL {cell[1]}  -  {kind}", PAL.SKY_LIGHT),
                 (rule.description, PAL.CREAM), (fly, fcol), (note, ncol)]
        w = max(font.text_size(t, 2)[0] for t, _ in lines) + 100
        w = max(w, font.text_size(rule.label, 3)[0] + 140)        # room for the title + X button
        cr = self.renderer.cell_rect(cell)
        box = pygame.Rect(cr.right + 12, cr.centery - 62, max(w, 260), 124)
        if box.right > self.renderer.rect.right - 6:
            box.right = cr.x - 12
        box.clamp_ip(self.renderer.rect.inflate(-12, -12))
        pygame.draw.rect(surf, PAL.INK, box.inflate(6, 6), border_radius=10)
        pygame.draw.rect(surf, PAL.NAVY2, box, border_radius=8)
        tile = self.renderer.static.subsurface((cell[1] * self.renderer.c, cell[0] * self.renderer.c,
                                                self.renderer.c, self.renderer.c))
        big = pygame.transform.scale(tile, (60, 60))
        pygame.draw.rect(surf, PAL.INK, (box.x + 10, box.y + 12, 64, 64), border_radius=6)
        surf.blit(big, (box.x + 12, box.y + 14))
        font.draw(surf, rule.label, (box.x + 86, box.y + 12), 3, PAL.YELLOW, shadow=PAL.INK)
        for i, (text, col) in enumerate(lines):
            x = box.x + 86 if i < 2 else box.x + 12
            font.draw(surf, text, (x, box.y + 40 + i * 20 + (8 if i >= 2 else 0)), 2, col)
        # close (X) button in the top-right corner
        xr = pygame.Rect(box.right - 36, box.y + 8, 28, 26)
        hot = xr.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surf, PAL.INK, xr.move(0, 3), border_radius=6)
        pygame.draw.rect(surf, sprites.shade(PAL.CORAL, 0.2) if hot else PAL.CORAL, xr, border_radius=6)
        ic = font.icon("exit", 2, PAL.INK)
        surf.blit(ic, ic.get_rect(center=xr.center))
        self._card_close = xr

    def _battle_banner(self, surf):
        b = self.battle
        key = b["current"]
        text = f"BATTLE {3 - len(b['queue'])}/3:  {ALGO_NAMES[key]}"
        img = font.render(text, 3, PAL.INK)
        bar = pygame.Rect(0, 0, img.get_width() + 40, 44)
        bar.midtop = (self.renderer.rect.centerx, self.renderer.rect.y + 10)
        pygame.draw.rect(surf, PAL.INK, bar.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surf, ALGO_COLORS[key], bar, border_radius=10)
        surf.blit(img, img.get_rect(center=bar.center))

    def _guide_bar(self, surf):
        text = self.hint()
        img = font.render(text, 2, PAL.CREAM)
        bar = pygame.Rect(0, 0, img.get_width() + 70, 40)
        bar.midbottom = (self.renderer.rect.centerx, self.renderer.rect.bottom - 8)
        pygame.draw.rect(surf, PAL.INK, bar.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surf, PAL.NAVY2, bar, border_radius=10)
        skin = C.DRONE_SKINS[self.game.settings["drone_skin"]][1]
        surf.blit(sprites.drone(skin, 1, int(self.game.time * 30), happy=True), (bar.x + 8, bar.y + 8))
        surf.blit(img, (bar.x + 50, bar.centery - img.get_height() // 2))

    def draw(self, surf):
        s, r, t = self.game.settings, self.renderer, self.world_t
        full = s["animations"] == "full"
        surf.set_clip(r.rect)
        r.draw_world(surf, t, s["grid_lines"])
        if full:
            self.ambient.draw_ground(surf)
            self.ambient.draw_shadows(surf)
        if self.search:
            r.draw_search(surf, self.search, self.game.time, self.path_anim,
                          show_sets=self.ai_vision or self.battle is not None)
        if self.sim.dynamic and not self.editing:
            r.draw_hazard_cells(surf, self.sim.grid.dynamic, self.game.time)
        r.draw_markers(surf, t, self.sim.drone.carrying)
        if self.editing and self.hover:
            ok, _ = self.editor.check(self.hover, self.tool)
            same = self.sim.grid.get(self.hover) == TOOLS[self.tool]
            r.draw_tool_preview(surf, self.hover, self.tool, ok or same, self.game.time)
        elif self.hover and self.hover != self.selected:
            r.draw_cursor(surf, self.hover, self.game.time)
        if self.selected:
            r.draw_selection(surf, self.selected, self.game.time)
        skin = C.DRONE_SKINS[s["drone_skin"]][1]
        r.draw_drone(surf, self.sim.drone, t, skin, happy=self.happy > 0)
        if self.sim.dynamic and not self.editing:
            r.draw_hazards(surf, self.sim.hazards, self.game.time)
        if full:
            self.ambient.draw_sky(surf, t)
        self.fx.draw(surf)
        self.popups.draw(surf)
        if (self.ai_vision and isinstance(self.search, AStar) and self.hover in self.search.g
                and not self.editing):
            self._fgh_tooltip(surf)
        if self.selected and not self.editing and not self.dialog:
            self._cell_card(surf)
        if self.sim.paused:
            shade = pygame.Surface(r.rect.size, pygame.SRCALPHA)
            shade.fill((20, 23, 46, 120))
            surf.blit(shade, r.rect)
            y = r.rect.centery + math.sin(self.game.time * 3) * 6
            font.draw(surf, "PAUSED", (r.rect.centerx, y), 8, PAL.YELLOW, "center", outline=PAL.INK, shadow=PAL.INK)
            font.draw(surf, "PRESS P TO RESUME", (r.rect.centerx, y + 60), 2, PAL.CREAM, "center", outline=PAL.INK)
        elif self.dialog:
            self.dialog.draw(surf)
        else:
            self._guide_bar(surf)
            if self.battle:
                self._battle_banner(surf)
        surf.set_clip(None)
        self.hud.draw(surf, self.sim, self.game.time)
        self.panel.draw(surf, self.game.time)
