"""Entry point and Pygame event/render loop for Dragon Snake."""

from __future__ import annotations

import pygame

from snake_game.config import DIFFICULTY_ORDER, FPS, WINDOW_HEIGHT, WINDOW_WIDTH
from snake_game.engine import Direction, GameState, SnakeEngine, StepEvents
from snake_game.renderer import GameRenderer
from snake_game.sound import SoundManager

_MOVEMENT_KEYS = {
    pygame.K_UP: Direction.UP,
    pygame.K_w: Direction.UP,
    pygame.K_DOWN: Direction.DOWN,
    pygame.K_s: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT,
    pygame.K_a: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT,
    pygame.K_d: Direction.RIGHT,
}

_DIFFICULTY_KEYS = {
    pygame.K_1: DIFFICULTY_ORDER[0],
    pygame.K_2: DIFFICULTY_ORDER[1],
    pygame.K_3: DIFFICULTY_ORDER[2],
}


def _handle_click(
    pos: tuple[int, int],
    engine: SnakeEngine,
    renderer: GameRenderer,
    sound: SoundManager,
) -> None:
    """Dispatch mouse clicks on HUD badges and overlay buttons."""
    rects = renderer.interactive_rects
    if "hud_wall" in rects and rects["hud_wall"].collidepoint(pos):
        engine.toggle_wrap_around()
        sound.play("click")
        return
    if "hud_sound" in rects and rects["hud_sound"].collidepoint(pos):
        sound.toggle_mute()
        sound.play("click")
        return

    if engine.state == GameState.MENU:
        for name in DIFFICULTY_ORDER:
            key = f"diff_{name}"
            if key in rects and rects[key].collidepoint(pos):
                engine.set_difficulty(name)
                sound.play("click")
                return
        if "menu_wall" in rects and rects["menu_wall"].collidepoint(pos):
            engine.toggle_wrap_around()
            sound.play("click")
            return
        if "menu_start" in rects and rects["menu_start"].collidepoint(pos):
            sound.play("click")
            engine.start_game()
            return

    if engine.state == GameState.GAME_OVER:
        if "gameover_retry" in rects and rects["gameover_retry"].collidepoint(pos):
            sound.play("click")
            engine.start_game()
            return
        if "gameover_menu" in rects and rects["gameover_menu"].collidepoint(pos):
            sound.play("click")
            engine.return_to_menu()


def _handle_keydown(
    key: int,
    engine: SnakeEngine,
    sound: SoundManager,
) -> None:
    """Handle keyboard shortcuts and directional movement."""
    if key == pygame.K_m:
        sound.toggle_mute()
        sound.play("click")
        return

    if key == pygame.K_t:
        engine.toggle_wrap_around()
        sound.play("click")
        return

    if engine.state == GameState.PLAYING:
        if key in _MOVEMENT_KEYS:
            engine.queue_direction(_MOVEMENT_KEYS[key])
        elif key in (pygame.K_p, pygame.K_SPACE):
            engine.toggle_pause()
            sound.play("click")
        elif key == pygame.K_ESCAPE:
            engine.return_to_menu()
            sound.play("click")
        return

    if engine.state == GameState.PAUSED:
        if key in (pygame.K_p, pygame.K_SPACE):
            engine.toggle_pause()
            sound.play("click")
        elif key == pygame.K_w:
            engine.toggle_wrap_around()
            sound.play("click")
        elif key == pygame.K_r:
            sound.play("click")
            engine.start_game()
        elif key == pygame.K_ESCAPE:
            sound.play("click")
            engine.return_to_menu()
        elif key in _DIFFICULTY_KEYS:
            engine.set_difficulty(_DIFFICULTY_KEYS[key])
            sound.play("click")
        return

    if engine.state == GameState.MENU:
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            sound.play("click")
            engine.start_game()
        elif key == pygame.K_w:
            engine.toggle_wrap_around()
            sound.play("click")
        elif key in _DIFFICULTY_KEYS:
            engine.set_difficulty(_DIFFICULTY_KEYS[key])
            sound.play("click")
        return

    if engine.state == GameState.GAME_OVER:
        if key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
            sound.play("click")
            engine.start_game()
        elif key == pygame.K_w:
            engine.toggle_wrap_around()
            sound.play("click")
        elif key == pygame.K_ESCAPE:
            sound.play("click")
            engine.return_to_menu()


def _play_step_sounds(events: StepEvents, sound: SoundManager) -> None:
    """Trigger sound effects matching engine step events."""
    if events.ate_bonus:
        sound.play("bonus")
    elif events.ate_normal:
        sound.play("eat")
    if events.bonus_spawned:
        sound.play("bonus_spawn")
    if events.game_over:
        sound.play("gameover")


def run_game() -> None:
    """Initialize Pygame and run the main Dragon Snake loop."""
    pygame.init()
    pygame.display.set_caption("Dragon Snake")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    engine = SnakeEngine()
    renderer = GameRenderer(screen)
    sound = SoundManager()

    # Use the custom dragon head sprite as the window icon
    pygame.display.set_icon(renderer._build_dragon_head_sprite(32, False))

    elapsed = 0.0
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.1)
        elapsed += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                _handle_keydown(event.key, engine, sound)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                _handle_click(event.pos, engine, renderer, sound)

        events = engine.update(dt)
        _play_step_sounds(events, sound)
        renderer.render(engine, elapsed, sound.enabled and sound.available)

    pygame.quit()


if __name__ == "__main__":
    run_game()
