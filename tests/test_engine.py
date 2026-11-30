"""Automated tests for Dragon Snake game engine and headless Pygame rendering."""

from __future__ import annotations

import os
from pathlib import Path
import random
import tempfile
import unittest

import pygame

from snake_game.config import (
    BONUS_DURATION_SECONDS,
    BONUS_FOOD_POINTS,
    BONUS_SPAWN_INTERVAL,
    DIFFICULTIES,
    NORMAL_FOOD_POINTS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake_game.engine import BonusFood, Direction, GameState, SnakeEngine
from snake_game.renderer import GameRenderer


class SnakeEngineTests(unittest.TestCase):
    """Unit tests for pure game rules, bonus food, modes, and persistence."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.highscore_path = Path(self._tmp.name) / "highscore.json"
        self.engine = SnakeEngine(
            grid_width=10,
            grid_height=10,
            difficulty="Normal",
            wrap_around=False,
            highscore_path=self.highscore_path,
            rng=random.Random(42),
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_initial_menu_and_start_game(self) -> None:
        self.assertEqual(self.engine.state, GameState.MENU)
        self.engine.start_game()
        self.assertEqual(self.engine.state, GameState.PLAYING)
        self.assertEqual(len(self.engine.snake), 3)
        self.assertEqual(self.engine.direction, Direction.RIGHT)
        self.assertNotIn(self.engine.food, self.engine.snake)

    def test_turn_buffering_rejects_reversal_allows_double_90(self) -> None:
        self.engine.start_game()
        # Immediate 180-degree reversal is blocked
        self.assertFalse(self.engine.queue_direction(Direction.LEFT))
        # Rapid UP then LEFT across two consecutive ticks is allowed
        self.assertTrue(self.engine.queue_direction(Direction.UP))
        self.assertTrue(self.engine.queue_direction(Direction.LEFT))

        self.engine.step()
        self.assertEqual(self.engine.direction, Direction.UP)
        self.engine.step()
        self.assertEqual(self.engine.direction, Direction.LEFT)

    def test_solid_wall_collision_triggers_game_over(self) -> None:
        self.engine.start_game()
        self.engine.snake = [(9, 5), (8, 5), (7, 5)]
        self.engine.direction = Direction.RIGHT
        self.engine.food = (0, 0)

        events = self.engine.step()
        self.assertTrue(events.game_over)
        self.assertEqual(self.engine.state, GameState.GAME_OVER)

    def test_wrap_around_crosses_all_edges(self) -> None:
        self.engine.toggle_wrap_around()
        self.assertTrue(self.engine.wrap_around)
        self.engine.start_game()
        self.engine.food = (5, 5)

        # Right -> Left wrap
        self.engine.snake = [(9, 2), (8, 2), (7, 2)]
        self.engine.direction = Direction.RIGHT
        self.engine.step()
        self.assertEqual(self.engine.snake[0], (0, 2))
        self.assertEqual(self.engine.state, GameState.PLAYING)

        # Up -> Down wrap
        self.engine.snake = [(3, 0), (3, 1), (3, 2)]
        self.engine.direction = Direction.UP
        self.engine.step()
        self.assertEqual(self.engine.snake[0], (3, 9))

    def test_self_collision_and_vacating_tail_behavior(self) -> None:
        self.engine.start_game()
        # Moving into vacating tail tip (not growing) is legal
        self.engine.snake = [(2, 2), (2, 3), (3, 3), (3, 2)]
        self.engine.direction = Direction.RIGHT
        self.engine.food = (9, 9)
        events = self.engine.step()
        self.assertFalse(events.game_over)
        self.assertEqual(self.engine.snake[0], (3, 2))

        # Moving into mid-body triggers GAME_OVER
        self.engine.snake = [(2, 2), (2, 3), (3, 3), (3, 2), (3, 1)]
        self.engine.direction = Direction.RIGHT
        events = self.engine.step()
        self.assertTrue(events.game_over)
        self.assertEqual(self.engine.state, GameState.GAME_OVER)

    def test_normal_food_growth_and_bonus_spawn_expiry_and_collect(self) -> None:
        self.engine.start_game()
        # Eat BONUS_SPAWN_INTERVAL normal foods consecutively
        for i in range(BONUS_SPAWN_INTERVAL):
            self.engine.snake = [(1, 5), (0, 5)]
            self.engine.direction = Direction.RIGHT
            self.engine.food = (2, 5)
            events = self.engine.step()
            self.assertTrue(events.ate_normal)
            if i < BONUS_SPAWN_INTERVAL - 1:
                self.assertIsNone(self.engine.bonus_food)

        self.assertIsNotNone(self.engine.bonus_food)
        self.assertEqual(self.engine.score, BONUS_SPAWN_INTERVAL * NORMAL_FOOD_POINTS)

        # Pausing must freeze the bonus timer
        self.engine.toggle_pause()
        self.assertEqual(self.engine.state, GameState.PAUSED)
        paused_remaining = self.engine.bonus_food.remaining_seconds
        self.engine.update(5.0)
        self.assertEqual(self.engine.bonus_food.remaining_seconds, paused_remaining)

        # Resuming and advancing past BONUS_DURATION_SECONDS expires bonus food
        self.engine.wrap_around = True
        self.engine.snake = [(2, 4), (1, 4), (0, 4)]
        self.engine.direction = Direction.RIGHT
        self.engine.toggle_pause()
        events = self.engine.update(BONUS_DURATION_SECONDS + 0.5)
        self.assertTrue(events.bonus_expired)
        self.assertIsNone(self.engine.bonus_food)
        self.assertEqual(self.engine.state, GameState.PLAYING)

        # Collecting an active bonus food awards +50 points
        self.engine.snake = [(2, 4), (1, 4), (0, 4)]
        self.engine.direction = Direction.RIGHT
        self.engine.food = (9, 9)
        self.engine.bonus_food = BonusFood(position=(3, 4), remaining_seconds=5.0)
        prev_score = self.engine.score
        events = self.engine.step()
        self.assertTrue(events.ate_bonus)
        self.assertEqual(self.engine.score, prev_score + BONUS_FOOD_POINTS)
        self.assertIsNone(self.engine.bonus_food)

    def test_difficulty_speeds_and_high_score_persistence(self) -> None:
        self.engine.set_difficulty("Easy")
        easy_tps = self.engine.current_tps
        self.engine.set_difficulty("Hard")
        hard_tps = self.engine.current_tps
        self.assertEqual(easy_tps, DIFFICULTIES["Easy"].base_tps)
        self.assertGreater(hard_tps, easy_tps)

        self.engine.start_game()
        self.engine.snake = [(2, 2), (1, 2), (0, 2)]
        self.engine.food = (3, 2)
        events = self.engine.step()
        self.assertTrue(events.new_high_score)
        self.assertEqual(self.engine.high_score, NORMAL_FOOD_POINTS)

        # Reload from disk into a fresh instance
        reloaded = SnakeEngine(
            difficulty="Hard",
            wrap_around=False,
            highscore_path=self.highscore_path,
        )
        self.assertEqual(reloaded.high_score, NORMAL_FOOD_POINTS)
        self.assertEqual(reloaded.overall_high_score, NORMAL_FOOD_POINTS)


class HeadlessRendererTests(unittest.TestCase):
    """Smoke tests for Pygame renderer including Dragon Head with Big Ears."""

    def test_render_all_states_headless(self) -> None:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        pygame.init()
        try:
            screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
            renderer = GameRenderer(screen)
            with tempfile.TemporaryDirectory() as tmpdir:
                engine = SnakeEngine(highscore_path=Path(tmpdir) / "hs.json")

                # Menu state
                renderer.render(engine, 0.25, True)
                self.assertIn("menu_start", renderer.interactive_rects)

                # Playing state in every direction + bonus food
                engine.start_game()
                engine.bonus_food = BonusFood(position=(5, 5), remaining_seconds=4.0)
                for direction in Direction:
                    engine.direction = direction
                    renderer.render(engine, 1.0, False)

                # Paused and Game Over states
                engine.toggle_pause()
                renderer.render(engine, 1.5, True)
                engine.state = GameState.GAME_OVER
                engine.beat_high_score_this_run = True
                engine.score = 100
                renderer.render(engine, 2.0, True)
                self.assertIn("gameover_retry", renderer.interactive_rects)
        finally:
            pygame.quit()


if __name__ == "__main__":
    unittest.main()
