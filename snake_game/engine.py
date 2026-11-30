"""Pure-Python game engine and persistent high-score management for Dragon Snake."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path
import random
from typing import Optional

from snake_game.config import (
    BONUS_DURATION_SECONDS,
    BONUS_FOOD_POINTS,
    BONUS_SPAWN_INTERVAL,
    DIFFICULTIES,
    GRID_HEIGHT,
    GRID_WIDTH,
    HIGHSCORE_FILE,
    NORMAL_FOOD_POINTS,
)


class Direction(Enum):
    """Cardinal movement directions on the grid."""

    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    @property
    def opposite(self) -> Direction:
        """Return the opposite cardinal direction."""
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites[self]


class GameState(Enum):
    """High-level game lifecycle states."""

    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"


@dataclass
class BonusFood:
    """Timed golden bonus food item."""

    position: tuple[int, int]
    remaining_seconds: float
    max_seconds: float = BONUS_DURATION_SECONDS
    points: int = BONUS_FOOD_POINTS

    @property
    def progress(self) -> float:
        """Return remaining fraction in [0.0, 1.0]."""
        if self.max_seconds <= 0:
            return 0.0
        return max(0.0, min(1.0, self.remaining_seconds / self.max_seconds))


@dataclass
class StepEvents:
    """Events emitted during a simulation update or tick."""

    moved: bool = False
    ate_normal: bool = False
    ate_bonus: bool = False
    bonus_spawned: bool = False
    bonus_expired: bool = False
    game_over: bool = False
    new_high_score: bool = False

    def merge(self, other: StepEvents) -> None:
        """Combine events from another step into this instance."""
        self.moved = self.moved or other.moved
        self.ate_normal = self.ate_normal or other.ate_normal
        self.ate_bonus = self.ate_bonus or other.ate_bonus
        self.bonus_spawned = self.bonus_spawned or other.bonus_spawned
        self.bonus_expired = self.bonus_expired or other.bonus_expired
        self.game_over = self.game_over or other.game_over
        self.new_high_score = self.new_high_score or other.new_high_score


class SnakeEngine:
    """Core Dragon Snake state machine, rules, and score persistence."""

    def __init__(
        self,
        grid_width: int = GRID_WIDTH,
        grid_height: int = GRID_HEIGHT,
        difficulty: str = "Normal",
        wrap_around: bool = False,
        highscore_path: Optional[Path] = None,
        rng: Optional[random.Random] = None,
    ) -> None:
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty}")

        self.grid_width = grid_width
        self.grid_height = grid_height
        self.difficulty = difficulty
        self.wrap_around = wrap_around
        self.highscore_path = Path(highscore_path) if highscore_path is not None else HIGHSCORE_FILE
        self._rng = rng if rng is not None else random.Random()

        self.state = GameState.MENU
        self.snake: list[tuple[int, int]] = []
        self.direction = Direction.RIGHT
        self._turn_queue: deque[Direction] = deque(maxlen=2)
        self.food: tuple[int, int] = (0, 0)
        self.bonus_food: Optional[BonusFood] = None
        self.score = 0
        self.fruits_eaten = 0
        self.tick_count = 0
        self.beat_high_score_this_run = False
        self._tick_accumulator = 0.0

        self._scores_data = self._load_scores()
        self._reset_board()

    @property
    def mode_key(self) -> str:
        """Return persistence key for the current difficulty and wall mode."""
        wall_label = "wrap" if self.wrap_around else "solid"
        return f"{self.difficulty}|{wall_label}"

    @property
    def high_score(self) -> int:
        """Return persisted best score for the current mode."""
        return int(self._scores_data["modes"].get(self.mode_key, 0))

    @property
    def overall_high_score(self) -> int:
        """Return highest score across all modes."""
        return int(self._scores_data.get("overall", 0))

    @property
    def current_tps(self) -> float:
        """Return active movement ticks per second based on difficulty and growth."""
        preset = DIFFICULTIES[self.difficulty]
        return min(preset.max_tps, preset.base_tps + self.fruits_eaten * preset.speed_step)

    def _reset_board(self) -> None:
        """Initialize snake, direction, food, and run counters."""
        cy = self.grid_height // 2
        cx = self.grid_width // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = Direction.RIGHT
        self._turn_queue.clear()
        self.bonus_food = None
        self.score = 0
        self.fruits_eaten = 0
        self.tick_count = 0
        self.beat_high_score_this_run = False
        self._tick_accumulator = 0.0
        self.food = self._spawn_free_cell() or (0, 0)

    def start_game(self) -> None:
        """Reset board and start a new active run."""
        self._reset_board()
        self.state = GameState.PLAYING

    def return_to_menu(self) -> None:
        """Return to the start menu and reset the preview board."""
        self._reset_board()
        self.state = GameState.MENU

    def set_difficulty(self, difficulty: str) -> None:
        """Change active difficulty preset."""
        if difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {difficulty}")
        self.difficulty = difficulty

    def toggle_wrap_around(self) -> bool:
        """Toggle between solid walls and wrap-around edges."""
        self.wrap_around = not self.wrap_around
        return self.wrap_around

    def toggle_pause(self) -> None:
        """Pause or resume active gameplay."""
        if self.state == GameState.PLAYING:
            self.state = GameState.PAUSED
        elif self.state == GameState.PAUSED:
            self.state = GameState.PLAYING

    def queue_direction(self, new_direction: Direction) -> bool:
        """Buffer a directional turn while preventing illegal 180-degree reversals."""
        reference = self._turn_queue[-1] if self._turn_queue else self.direction
        if new_direction == reference or new_direction == reference.opposite:
            return False
        if len(self._turn_queue) >= 2:
            return False
        self._turn_queue.append(new_direction)
        return True

    def update(self, dt: float) -> StepEvents:
        """Advance timers and movement ticks by elapsed seconds dt."""
        events = StepEvents()
        if self.state != GameState.PLAYING or dt <= 0:
            return events

        if self.bonus_food is not None:
            self.bonus_food.remaining_seconds -= dt
            if self.bonus_food.remaining_seconds <= 0:
                self.bonus_food = None
                events.bonus_expired = True

        self._tick_accumulator += dt
        step_interval = 1.0 / self.current_tps
        while self._tick_accumulator >= step_interval and self.state == GameState.PLAYING:
            self._tick_accumulator -= step_interval
            events.merge(self.step())

        return events

    def step(self) -> StepEvents:
        """Execute a single fixed grid movement tick."""
        events = StepEvents()
        if self.state != GameState.PLAYING:
            return events

        if self._turn_queue:
            self.direction = self._turn_queue.popleft()

        dx, dy = self.direction.value
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        if self.wrap_around:
            nx %= self.grid_width
            ny %= self.grid_height
        elif nx < 0 or nx >= self.grid_width or ny < 0 or ny >= self.grid_height:
            self._finish_game()
            events.game_over = True
            return events

        next_head = (nx, ny)
        ate_normal = next_head == self.food
        ate_bonus = self.bonus_food is not None and next_head == self.bonus_food.position

        # Tail vacates its cell unless the snake grows this tick.
        collision_body = self.snake if ate_normal else self.snake[:-1]
        if next_head in collision_body:
            self._finish_game()
            events.game_over = True
            return events

        self.snake.insert(0, next_head)
        if not ate_normal:
            self.snake.pop()

        self.tick_count += 1
        events.moved = True

        if ate_normal:
            self.score += NORMAL_FOOD_POINTS
            self.fruits_eaten += 1
            events.ate_normal = True
            next_food = self._spawn_free_cell()
            if next_food is not None:
                self.food = next_food
            if (
                self.fruits_eaten % BONUS_SPAWN_INTERVAL == 0
                and self.bonus_food is None
            ):
                bonus_cell = self._spawn_free_cell()
                if bonus_cell is not None:
                    self.bonus_food = BonusFood(
                        position=bonus_cell,
                        remaining_seconds=BONUS_DURATION_SECONDS,
                        max_seconds=BONUS_DURATION_SECONDS,
                        points=BONUS_FOOD_POINTS,
                    )
                    events.bonus_spawned = True

        if ate_bonus and self.bonus_food is not None:
            self.score += self.bonus_food.points
            self.bonus_food = None
            events.ate_bonus = True

        if ate_normal or ate_bonus:
            if self._record_high_score_if_beaten():
                events.new_high_score = True

        return events

    def _spawn_free_cell(self) -> Optional[tuple[int, int]]:
        """Pick a random unoccupied cell on the grid, or None if board is full."""
        occupied = set(self.snake)
        occupied.add(self.food)
        if self.bonus_food is not None:
            occupied.add(self.bonus_food.position)

        free_cells = [
            (x, y)
            for x in range(self.grid_width)
            for y in range(self.grid_height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            return None
        return self._rng.choice(free_cells)

    def _finish_game(self) -> None:
        """Transition to GAME_OVER and ensure high score is persisted."""
        self.state = GameState.GAME_OVER
        self._record_high_score_if_beaten()
        self._save_scores()

    def _record_high_score_if_beaten(self) -> bool:
        """Update and persist high scores when current score exceeds saved best."""
        beat_mode = self.score > self.high_score
        beat_overall = self.score > self.overall_high_score
        if not beat_mode and not beat_overall:
            return False

        if beat_mode:
            self._scores_data["modes"][self.mode_key] = self.score
            self.beat_high_score_this_run = True
        if beat_overall:
            self._scores_data["overall"] = self.score
        self._save_scores()
        return beat_mode

    def _load_scores(self) -> dict:
        """Load persisted high scores from disk with safe defaults."""
        default_data = {"overall": 0, "modes": {}}
        if not self.highscore_path.exists():
            return default_data
        try:
            raw = json.loads(self.highscore_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return default_data
            overall = int(raw.get("overall", 0))
            modes_raw = raw.get("modes", {})
            modes = {
                str(k): int(v)
                for k, v in modes_raw.items()
                if isinstance(k, str) and isinstance(v, (int, float))
            }
            return {"overall": max(0, overall), "modes": modes}
        except (OSError, ValueError, TypeError):
            return default_data

    def _save_scores(self) -> None:
        """Persist high score dictionary cleanly to disk."""
        try:
            self.highscore_path.parent.mkdir(parents=True, exist_ok=True)
            self.highscore_path.write_text(
                json.dumps(self._scores_data, indent=2, sort_keys=True),
                encoding="utf-8",
            )
        except OSError:
            pass
