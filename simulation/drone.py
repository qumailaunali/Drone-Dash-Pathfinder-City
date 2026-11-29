"""Drone model: logical cell + smooth continuous position for animation. No pygame."""
from enum import Enum, auto
import config as C


class DroneState(Enum):
    LANDED = auto()
    TAKING_OFF = auto()
    HOVERING = auto()
    MOVING = auto()
    LANDING = auto()
    DEPLETED = auto()


class Drone:
    def __init__(self, cell):
        self.cell = cell
        self.pos = [float(cell[0]), float(cell[1])]   # (row, col) as floats
        self.altitude = 0.0                            # 0 = ground, 1 = cruise
        self.state = DroneState.LANDED
        self.battery = C.BATTERY_CAPACITY
        self.carrying = True
        self.heading = (0, 1)
        self.bump = 0.0                                # bump animation timer
        self.battery_at_landing = self.battery         # used for the win stars
        self._from = self._to = cell
        self._progress = 0.0

    @property
    def ready(self):
        return self.state == DroneState.HOVERING

    def take_off(self):
        self.state = DroneState.TAKING_OFF

    def land(self):
        self.state = DroneState.LANDING

    def move_to(self, cell):
        self._from, self._to, self._progress = self.cell, cell, 0.0
        self.heading = (cell[0] - self.cell[0], cell[1] - self.cell[1])
        self.state = DroneState.MOVING

    def hit(self, direction):
        self.heading, self.bump = direction, 0.25

    def update(self, dt):
        """Advance animation. Returns 'airborne' / 'arrived' / 'landed' or None."""
        self.bump = max(0.0, self.bump - dt)
        s = self.state
        if s == DroneState.TAKING_OFF:
            self.altitude = min(1.0, self.altitude + dt / C.TAKEOFF_TIME)
            if self.altitude >= 1.0:
                self.state = DroneState.HOVERING
                return "airborne"
        elif s in (DroneState.LANDING, DroneState.DEPLETED):
            self.altitude = max(0.0, self.altitude - dt / C.LANDING_TIME)
            if self.altitude <= 0 and s == DroneState.LANDING:
                self.state = DroneState.LANDED
                return "landed"
        elif s == DroneState.MOVING:
            self._progress = min(1.0, self._progress + dt * C.DRONE_SPEED)
            p = self._progress
            self.pos = [self._from[0] + (self._to[0] - self._from[0]) * p,
                        self._from[1] + (self._to[1] - self._from[1]) * p]
            if p >= 1.0:
                self.cell = self._to
                self.state = DroneState.HOVERING
                return "arrived"
        return None
