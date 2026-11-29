"""Simulation rules. The GUI sends commands and reads events each frame.
Phase 1: manual Test Flight. Later phases plug AI-planned paths in here."""
import config as C
from environment.map_manager import build_default_city
from environment.obstacles import move_cost
from environment.grid import CellType
from simulation.drone import Drone, DroneState
from simulation.hazards import HazardField

HIT_DAMAGE = 4.0   # battery lost when a bird/drone flies into us


class Simulation:
    def __init__(self, cols=C.GRID_COLS, rows=C.GRID_ROWS):
        self.cols, self.rows = cols, rows
        self.dynamic = False          # moving obstacles on/off
        self.seed = 7                 # which city (same seed = same city)
        self.reset()

    def reset(self, new_city=False):
        """Restart. new_city=True generates a different random city."""
        if new_city:
            import random
            self.seed = random.randrange(1, 10 ** 6)
        self.layout = build_default_city(self.cols, self.rows, self.seed)
        self.grid = self.layout.grid
        self.drone = Drone(self.grid.start)
        self.hazards = HazardField(self.rows, self.cols)
        self._hit_cool = 0.0
        self.paused = False
        self.deliveries = 0
        self.score = 0
        self.events = []
        self._queued = None
        self._low_warned = False
        self.autopilot = []            # directions still to fly (from an AI route)
        self._delivered = False         # delivered this round -> win when back on the pad

    def respawn_drone(self):
        """Park a fresh drone on the (possibly moved) pad. Score is kept."""
        self.drone = Drone(self.grid.start)
        self._queued = None
        self._low_warned = False
        self.autopilot = []
        self._delivered = False
        self.events.clear()

    def follow_path(self, path):
        """Autopilot: fly a planned route (list of cells starting at the drone)."""
        if not path or path[0] != self.drone.cell:
            return False
        self.autopilot = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
        return True

    def set_dynamic(self, on):
        """Turn moving obstacles on/off."""
        self.dynamic = on
        self.hazards.clear()
        self.grid.dynamic = set()

    def emit(self, name, **data):
        self.events.append((name, data))

    def pop_events(self):
        ev, self.events = self.events, []
        return ev

    def toggle_pause(self):
        self.paused = not self.paused

    # ---------------- commands ----------------
    def request_move(self, d):
        dr = self.drone
        if self.paused or dr.state == DroneState.DEPLETED:
            return
        if dr.state in (DroneState.MOVING, DroneState.TAKING_OFF, DroneState.LANDING):
            self._queued = d
            return
        if dr.state == DroneState.LANDED:
            dr.take_off()
            self._queued = d
            self.emit("takeoff")
            return
        target = (dr.cell[0] + d[0], dr.cell[1] + d[1])
        if not self.grid.is_passable(target):
            dr.hit(d)
            kind = self.grid.get(target) if self.grid.in_bounds(target) else None
            if target in self.grid.dynamic:
                kind = CellType.DYNAMIC_OBSTACLE
            self.emit("blocked", cell=target, kind=kind)
            return
        dr.move_to(target)
        self.emit("move")

    # ---------------- update ----------------
    def update(self, dt):
        if self.paused:
            return
        dr = self.drone
        if self.dynamic:
            self.hazards.update(dt)
            occ = self.hazards.occupied()
            self._hit_cool = max(0.0, self._hit_cool - dt)
            if dr.cell in occ and dr.altitude > 0.5 and self._hit_cool == 0 and dr.state != DroneState.DEPLETED:
                self._hit_cool = 1.0                      # collision!
                dr.battery = max(0.0, dr.battery - HIT_DAMAGE)
                self.emit("hit")
            occ.discard(dr.cell)                       # the drone's own cell is never a wall for planning
            self.grid.dynamic = occ
        result = dr.update(dt)
        if result == "arrived":
            self._on_arrive()
        elif result == "landed":
            if dr.cell == self.grid.start and not dr.carrying:
                dr.carrying = True
                self.emit("pickup")
            dr.battery_at_landing = dr.battery
            self.emit("landed")
            if dr.cell == self.grid.start and self._delivered:
                self._delivered = False
                self.emit("round_complete")          # delivered and back home -> WIN
        if dr.state == DroneState.LANDED and dr.cell == self.grid.start and dr.battery < C.BATTERY_CAPACITY:
            dr.battery = min(C.BATTERY_CAPACITY, dr.battery + C.RECHARGE_RATE * dt)
            if dr.battery >= C.BATTERY_CAPACITY:
                self.emit("charged")
        if dr.battery > C.BATTERY_LOW:
            self._low_warned = False
        if result in ("airborne", "landed", "arrived") and self._queued and dr.state in (DroneState.HOVERING, DroneState.LANDED):
            d, self._queued = self._queued, None
            self.request_move(d)
        if self.autopilot and not self._queued and dr.state in (DroneState.HOVERING, DroneState.LANDED):
            if self._route_blocked():
                self.autopilot = []
                self.emit("path_blocked")                # the GUI asks A* for a new route
            else:
                self.request_move(self.autopilot.pop(0))

    def _route_blocked(self, lookahead=2):
        """Is one of the next cells of the planned route occupied by a moving obstacle?"""
        r, c = self.drone.cell
        for d in self.autopilot[:lookahead]:
            r, c = r + d[0], c + d[1]
            if (r, c) in self.grid.dynamic:
                return True
        return False

    def _on_arrive(self):
        dr = self.drone
        # entering a cell costs its move_cost (rooftops cost more: the drone must climb)
        cost = (C.BATTERY_PER_MOVE + (C.PACKAGE_EXTRA_COST if dr.carrying else 0)) * move_cost(self.grid.get(dr.cell))
        dr.battery = max(0.0, dr.battery - cost)
        if dr.cell == self.grid.destination and dr.carrying:
            dr.carrying = False
            pts = C.DELIVERY_POINTS + int(dr.battery)
            self.deliveries += 1
            self.score += pts
            self._delivered = True
            self.emit("delivered", points=pts, cell=dr.cell)
        if dr.battery <= 0:
            dr.state = DroneState.DEPLETED
            self._queued = None
            self.autopilot = []
            self.emit("battery_empty")
            return
        if dr.battery <= C.BATTERY_LOW and not self._low_warned:
            self._low_warned = True
            self.emit("battery_low")
        if dr.cell == self.grid.start and (not dr.carrying or dr.battery < C.BATTERY_CAPACITY):
            self._queued = None
            dr.land()
