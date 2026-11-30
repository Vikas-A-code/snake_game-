"""Configuration constants, color palette, and difficulty presets."""

from dataclasses import dataclass
from pathlib import Path

# Grid and window layout
GRID_WIDTH = 24
GRID_HEIGHT = 20
CELL_SIZE = 28
HUD_HEIGHT = 68

PLAYFIELD_WIDTH = GRID_WIDTH * CELL_SIZE
PLAYFIELD_HEIGHT = GRID_HEIGHT * CELL_SIZE
WINDOW_WIDTH = PLAYFIELD_WIDTH
WINDOW_HEIGHT = PLAYFIELD_HEIGHT + HUD_HEIGHT
FPS = 60

# Scoring and bonus food settings
NORMAL_FOOD_POINTS = 10
BONUS_FOOD_POINTS = 50
BONUS_SPAWN_INTERVAL = 5
BONUS_DURATION_SECONDS = 7.0

# Persistence path
HIGHSCORE_FILE = Path(__file__).resolve().parent.parent / "highscore.json"


@dataclass(frozen=True)
class DifficultyPreset:
    """Tick-rate parameters for a difficulty level."""

    name: str
    base_tps: float
    max_tps: float
    speed_step: float
    accent_color: tuple[int, int, int]


DIFFICULTIES: dict[str, DifficultyPreset] = {
    "Easy": DifficultyPreset("Easy", base_tps=7.0, max_tps=10.5, speed_step=0.20, accent_color=(82, 214, 138)),
    "Normal": DifficultyPreset("Normal", base_tps=10.0, max_tps=15.5, speed_step=0.25, accent_color=(247, 198, 72)),
    "Hard": DifficultyPreset("Hard", base_tps=14.0, max_tps=22.0, speed_step=0.35, accent_color=(244, 96, 96)),
}
DIFFICULTY_ORDER = ("Easy", "Normal", "Hard")

# Color palette
COLOR_BG = (13, 18, 28)
COLOR_HUD_BG = (20, 27, 42)
COLOR_HUD_BORDER = (44, 58, 86)
COLOR_GRID_A = (18, 25, 39)
COLOR_GRID_B = (22, 30, 46)
COLOR_WALL_BORDER = (68, 92, 132)
COLOR_WRAP_BORDER = (72, 196, 178)

COLOR_TEXT_PRIMARY = (238, 244, 255)
COLOR_TEXT_MUTED = (148, 165, 196)
COLOR_GOLD = (255, 206, 68)
COLOR_GOLD_DARK = (186, 128, 18)

# Dragon colors
COLOR_DRAGON_HEAD = (38, 178, 112)
COLOR_DRAGON_HEAD_DARK = (21, 118, 74)
COLOR_DRAGON_SNOUT = (58, 204, 132)
COLOR_DRAGON_EAR_OUTER = (28, 146, 92)
COLOR_DRAGON_EAR_INNER = (242, 126, 112)
COLOR_DRAGON_HORN = (236, 214, 152)
COLOR_DRAGON_EYE = (255, 224, 72)
COLOR_DRAGON_PUPIL = (18, 22, 28)
COLOR_DRAGON_TONGUE = (245, 72, 88)

COLOR_BODY_PRIMARY = (34, 164, 102)
COLOR_BODY_ALT = (28, 140, 88)
COLOR_BODY_RIDGE = (118, 232, 166)

# Food colors
COLOR_FOOD_RED = (238, 66, 82)
COLOR_FOOD_HIGHLIGHT = (255, 168, 176)
COLOR_FOOD_LEAF = (96, 218, 112)
