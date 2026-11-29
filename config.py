"""
Global configuration for Smart Drone Delivery Planner.

Everything that you might want to tweak (screen size, grid size, colours,
drone tuning) lives here so the rest of the code never hard-codes numbers.
"""
import os

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
MUSIC_DIR = os.path.join(ASSETS_DIR, "music")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
DATA_DIR = os.path.join(BASE_DIR, "data")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
MUSIC_FILE = os.path.join(MUSIC_DIR, "cloud_drift.wav")   # generated on first run

# --------------------------------------------------------------------------
# Window
# --------------------------------------------------------------------------
TITLE = "Smart Drone Delivery Planner"
VERSION = "v0.4  A* EDITION"
SCREEN_W, SCREEN_H = 1280, 720
FPS = 60
MAX_DT = 1 / 20          # clamp huge frame gaps (e.g. window drag) to keep physics stable

# --------------------------------------------------------------------------
# Grid / layout
# The grid is the LOGICAL world used by the AI. The renderer draws art on top.
# --------------------------------------------------------------------------
GRID_COLS = 30
GRID_ROWS = 20
HUD_H = 40               # top status bar height
PANEL_MIN_W = 250        # right-hand control panel minimum width

# Cell size is derived so the map always fills as much of the screen as possible.
CELL = max(16, min((SCREEN_W - PANEL_MIN_W) // GRID_COLS, (SCREEN_H - HUD_H) // GRID_ROWS))
MAP_W = GRID_COLS * CELL
MAP_H = GRID_ROWS * CELL
MAP_X = 0
MAP_Y = HUD_H + (SCREEN_H - HUD_H - MAP_H) // 2
PANEL_X = MAP_X + MAP_W
PANEL_W = SCREEN_W - PANEL_X

# --------------------------------------------------------------------------
# Drone / simulation tuning
# --------------------------------------------------------------------------
DRONE_SPEED = 4.5            # cells per second (before the sim-speed multiplier)
TAKEOFF_TIME = 0.55          # seconds
LANDING_TIME = 0.55
BATTERY_CAPACITY = 100.0
BATTERY_PER_MOVE = 0.8       # % used per cell flown
PACKAGE_EXTRA_COST = 0.4     # extra % per cell while carrying a package
BATTERY_LOW = 25.0           # warning threshold
RECHARGE_RATE = 45.0         # % per second while parked on the pad
DELIVERY_POINTS = 100

SIM_SPEEDS = [0.5, 1.0, 2.0, 4.0]


# --------------------------------------------------------------------------
# Colour palette
# --------------------------------------------------------------------------
def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class PAL:
    NAVY = _hex("#1b1f3b")
    NAVY2 = _hex("#2b2f5a")
    NAVY3 = _hex("#3d4275")
    INK = _hex("#14172e")
    SKY = _hex("#6ec6ff")
    SKY_LIGHT = _hex("#c4ecff")
    TURQUOISE = _hex("#2ec4b6")
    TEAL = _hex("#1a9c93")
    MINT = _hex("#9be7a8")
    GRASS = _hex("#86d070")
    GRASS_DARK = _hex("#66b85a")
    TREE = _hex("#3f9e5a")
    TREE_LIGHT = _hex("#6fcf7f")
    YELLOW = _hex("#ffd23f")
    GOLD = _hex("#f4a52a")
    CORAL = _hex("#ff7a59")
    ORANGE = _hex("#ff9f1c")
    PURPLE = _hex("#9d7bd8")
    PINK = _hex("#ff8fb1")
    RED = _hex("#ff4d5e")
    CREAM = _hex("#fff4dc")
    OFFWHITE = _hex("#fdf8ef")
    PLAZA = _hex("#efe2c4")
    PLAZA_LINE = _hex("#e2d1ac")
    ROAD = _hex("#545a7e")
    ROAD_EDGE = _hex("#43486a")
    ROAD_LINE = _hex("#f6e7b4")
    WATER = _hex("#4fc3f7")
    WATER_LIGHT = _hex("#a6e4ff")
    KRAFT = _hex("#d9a066")
    KRAFT_DARK = _hex("#8a5a2b")
    GREEN_OK = _hex("#4ade80")
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)


# Cosmetic drone skins (name, body colour)
DRONE_SKINS = [
    ("SUNNY", PAL.YELLOW),
    ("CORAL", PAL.CORAL),
    ("MINTY", _hex("#5ee6b0")),
    ("SKY", _hex("#5bb8ff")),
    ("GRAPE", PAL.PURPLE),
]

DEFAULT_SETTINGS = {
    "music_on": True,
    "sfx_on": True,
    "muted": False,
    "music_volume": 0.5,
    "sfx_volume": 0.5,
    "animations": "full",      # "full" or "lite"
    "sim_speed": 1.0,
    "grid_lines": True,
    "crt": False,
    "drone_skin": 0,
}
