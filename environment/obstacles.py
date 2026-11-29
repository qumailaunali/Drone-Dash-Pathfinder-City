"""Rules for each cell type. The AI asks these rules instead of hard-coding obstacles."""
from dataclasses import dataclass
from environment.grid import CellType


@dataclass(frozen=True)
class CellRule:
    label: str
    blocks_flight: bool
    move_cost: float      # used by A* / SA later
    description: str


RULES = {
    CellType.EMPTY: CellRule("OPEN SKY", False, 1.0, "SAFE TO FLY"),
    CellType.BUILDING: CellRule("TALL BUILDING", True, 0.0, "TOO TALL - GO AROUND"),
    CellType.NO_FLY_ZONE: CellRule("NO-FLY ZONE", True, 0.0, "RESTRICTED AIRSPACE"),
    CellType.START: CellRule("DRONE PAD", False, 1.0, "CHARGE AND LOAD"),
    CellType.DESTINATION: CellRule("DROP ZONE", False, 1.0, "DELIVER HERE"),
    CellType.LOW_BUILDING: CellRule("LOW BUILDING", False, 2.5, "ROOFTOP - EXTRA CLIMB"),
    CellType.DYNAMIC_OBSTACLE: CellRule("MOVING HAZARD", True, 0.0, "BIRDS OR DRONES"),
}


def is_blocking(t):
    return RULES[t].blocks_flight


def move_cost(t):
    return RULES[t].move_cost
