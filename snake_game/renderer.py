"""Pygame rendering layer with custom vector-drawn Dragon Head with Big Ears."""

from __future__ import annotations

import math
from typing import Optional

import pygame

from snake_game.config import (
    CELL_SIZE,
    COLOR_BG,
    COLOR_BODY_ALT,
    COLOR_BODY_PRIMARY,
    COLOR_BODY_RIDGE,
    COLOR_DRAGON_EAR_INNER,
    COLOR_DRAGON_EAR_OUTER,
    COLOR_DRAGON_EYE,
    COLOR_DRAGON_HEAD,
    COLOR_DRAGON_HEAD_DARK,
    COLOR_DRAGON_HORN,
    COLOR_DRAGON_PUPIL,
    COLOR_DRAGON_SNOUT,
    COLOR_DRAGON_TONGUE,
    COLOR_FOOD_HIGHLIGHT,
    COLOR_FOOD_LEAF,
    COLOR_FOOD_RED,
    COLOR_GOLD,
    COLOR_GOLD_DARK,
    COLOR_GRID_A,
    COLOR_GRID_B,
    COLOR_HUD_BG,
    COLOR_HUD_BORDER,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_WALL_BORDER,
    COLOR_WRAP_BORDER,
    DIFFICULTIES,
    DIFFICULTY_ORDER,
    HUD_HEIGHT,
    PLAYFIELD_HEIGHT,
    PLAYFIELD_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from snake_game.engine import Direction, GameState, SnakeEngine


_DIRECTION_ANGLES = {
    Direction.RIGHT: 0,
    Direction.UP: 90,
    Direction.LEFT: 180,
    Direction.DOWN: -90,
}


class GameRenderer:
    """Renders the HUD, grid, dragon snake, bonus food, and interactive overlays."""

    def __init__(self, screen: pygame.Surface) -> None:
        self.screen = screen
        self.font_title = pygame.font.SysFont("segoeui", 36, bold=True)
        self.font_large = pygame.font.SysFont("segoeui", 24, bold=True)
        self.font_medium = pygame.font.SysFont("segoeui", 17, bold=True)
        self.font_small = pygame.font.SysFont("segoeui", 14)

        self.interactive_rects: dict[str, pygame.Rect] = {}
        self._head_cache: dict[tuple[Direction, bool, int], pygame.Surface] = {}

    def render(self, engine: SnakeEngine, elapsed_seconds: float, sound_enabled: bool) -> None:
        """Render the complete current frame."""
        self.interactive_rects.clear()
        self.screen.fill(COLOR_BG)

        self._draw_hud(engine, sound_enabled)
        self._draw_playfield(engine, elapsed_seconds)

        if engine.state == GameState.MENU:
            self._draw_menu_overlay(engine, elapsed_seconds)
        elif engine.state == GameState.PAUSED:
            self._draw_pause_overlay(engine)
        elif engine.state == GameState.GAME_OVER:
            self._draw_game_over_overlay(engine)

        pygame.display.flip()

    def _draw_hud(self, engine: SnakeEngine, sound_enabled: bool) -> None:
        """Draw the top status bar with scores, mode badges, and bonus timer."""
        hud_rect = pygame.Rect(0, 0, PLAYFIELD_WIDTH, HUD_HEIGHT)
        pygame.draw.rect(self.screen, COLOR_HUD_BG, hud_rect)
        pygame.draw.line(
            self.screen,
            COLOR_HUD_BORDER,
            (0, HUD_HEIGHT - 1),
            (PLAYFIELD_WIDTH, HUD_HEIGHT - 1),
            2,
        )

        # Score and High Score
        score_label = self.font_small.render("SCORE", True, COLOR_TEXT_MUTED)
        score_val = self.font_large.render(str(engine.score), True, COLOR_TEXT_PRIMARY)
        self.screen.blit(score_label, (16, 10))
        self.screen.blit(score_val, (16, 28))

        best_label = self.font_small.render("BEST", True, COLOR_TEXT_MUTED)
        best_val = self.font_large.render(str(engine.high_score), True, COLOR_GOLD)
        self.screen.blit(best_label, (112, 10))
        self.screen.blit(best_val, (112, 28))

        # Active bonus food countdown bar
        if engine.bonus_food is not None:
            bar_x, bar_y, bar_w, bar_h = 205, 34, 150, 14
            bonus_lbl = self.font_small.render(
                f"GOLDEN +{engine.bonus_food.points}", True, COLOR_GOLD
            )
            self.screen.blit(bonus_lbl, (bar_x, 12))
            pygame.draw.rect(
                self.screen, (42, 38, 28), (bar_x, bar_y, bar_w, bar_h), border_radius=7
            )
            fill_w = max(4, int(bar_w * engine.bonus_food.progress))
            pygame.draw.rect(
                self.screen, COLOR_GOLD, (bar_x, bar_y, fill_w, bar_h), border_radius=7
            )
            pygame.draw.rect(
                self.screen, COLOR_GOLD_DARK, (bar_x, bar_y, bar_w, bar_h), 1, border_radius=7
            )

        # Difficulty badge
        diff_preset = DIFFICULTIES[engine.difficulty]
        diff_rect = pygame.Rect(PLAYFIELD_WIDTH - 275, 18, 86, 32)
        pygame.draw.rect(self.screen, (28, 38, 58), diff_rect, border_radius=8)
        pygame.draw.rect(self.screen, diff_preset.accent_color, diff_rect, 2, border_radius=8)
        diff_txt = self.font_small.render(engine.difficulty.upper(), True, diff_preset.accent_color)
        self.screen.blit(diff_txt, diff_txt.get_rect(center=diff_rect.center))

        # Wall mode badge (clickable)
        wall_text = "WRAP" if engine.wrap_around else "SOLID"
        wall_color = COLOR_WRAP_BORDER if engine.wrap_around else COLOR_TEXT_MUTED
        wall_rect = pygame.Rect(PLAYFIELD_WIDTH - 180, 18, 82, 32)
        pygame.draw.rect(self.screen, (28, 38, 58), wall_rect, border_radius=8)
        pygame.draw.rect(self.screen, wall_color, wall_rect, 2, border_radius=8)
        wall_lbl = self.font_small.render(wall_text, True, wall_color)
        self.screen.blit(wall_lbl, wall_lbl.get_rect(center=wall_rect.center))
        self.interactive_rects["hud_wall"] = wall_rect

        # Sound toggle badge (clickable)
        sound_rect = pygame.Rect(PLAYFIELD_WIDTH - 88, 18, 72, 32)
        sound_color = (110, 210, 160) if sound_enabled else (180, 100, 110)
        pygame.draw.rect(self.screen, (28, 38, 58), sound_rect, border_radius=8)
        pygame.draw.rect(self.screen, sound_color, sound_rect, 1, border_radius=8)
        sound_lbl = self.font_small.render("SFX ON" if sound_enabled else "MUTED", True, sound_color)
        self.screen.blit(sound_lbl, sound_lbl.get_rect(center=sound_rect.center))
        self.interactive_rects["hud_sound"] = sound_rect

    def _draw_playfield(self, engine: SnakeEngine, elapsed_seconds: float) -> None:
        """Draw the checkerboard grid, border, foods, and dragon snake."""
        for gx in range(engine.grid_width):
            for gy in range(engine.grid_height):
                color = COLOR_GRID_A if (gx + gy) % 2 == 0 else COLOR_GRID_B
                rect = pygame.Rect(
                    gx * CELL_SIZE,
                    HUD_HEIGHT + gy * CELL_SIZE,
                    CELL_SIZE,
                    CELL_SIZE,
                )
                pygame.draw.rect(self.screen, color, rect)

        # Wall border indicator: dashed teal for wrap-around, solid steel for classic walls
        border_rect = pygame.Rect(0, HUD_HEIGHT, PLAYFIELD_WIDTH, PLAYFIELD_HEIGHT)
        if engine.wrap_around:
            self._draw_dashed_border(border_rect, COLOR_WRAP_BORDER)
        else:
            pygame.draw.rect(self.screen, COLOR_WALL_BORDER, border_rect, 3)

        # Normal food (ruby apple)
        self._draw_normal_food(engine.food, elapsed_seconds)

        # Timed golden bonus food
        if engine.bonus_food is not None:
            self._draw_bonus_food(engine.bonus_food.position, elapsed_seconds)

        # Dragon body from tail to neck, then Dragon Head on top
        self._draw_dragon_body(engine.snake)
        if engine.snake:
            hx, hy = engine.snake[0]
            center = (
                hx * CELL_SIZE + CELL_SIZE // 2,
                HUD_HEIGHT + hy * CELL_SIZE + CELL_SIZE // 2,
            )
            tongue_out = int(elapsed_seconds * 3.5) % 4 == 0
            head_surf = self._get_dragon_head_sprite(engine.direction, tongue_out, CELL_SIZE)
            self.screen.blit(head_surf, head_surf.get_rect(center=center))

    def _draw_dashed_border(self, rect: pygame.Rect, color: tuple[int, int, int]) -> None:
        """Draw a dashed border around the playfield to signify wrap-around edges."""
        dash, gap = 12, 8
        for x in range(rect.left, rect.right, dash + gap):
            end_x = min(x + dash, rect.right)
            pygame.draw.line(self.screen, color, (x, rect.top + 1), (end_x, rect.top + 1), 2)
            pygame.draw.line(self.screen, color, (x, rect.bottom - 2), (end_x, rect.bottom - 2), 2)
        for y in range(rect.top, rect.bottom, dash + gap):
            end_y = min(y + dash, rect.bottom)
            pygame.draw.line(self.screen, color, (rect.left + 1, y), (rect.left + 1, end_y), 2)
            pygame.draw.line(self.screen, color, (rect.right - 2, y), (rect.right - 2, end_y), 2)

    def _draw_normal_food(self, pos: tuple[int, int], elapsed_seconds: float) -> None:
        """Draw a glowing ruby fruit at grid position."""
        cx = pos[0] * CELL_SIZE + CELL_SIZE // 2
        cy = HUD_HEIGHT + pos[1] * CELL_SIZE + CELL_SIZE // 2
        pulse = 1.0 + 0.06 * math.sin(elapsed_seconds * 5.0)
        radius = int((CELL_SIZE * 0.36) * pulse)

        pygame.draw.circle(self.screen, COLOR_FOOD_RED, (cx, cy + 1), radius)
        pygame.draw.circle(
            self.screen,
            COLOR_FOOD_HIGHLIGHT,
            (cx - radius // 3, cy - radius // 3),
            max(2, radius // 3),
        )
        # Small leaf on top
        leaf_pts = [(cx, cy - radius + 2), (cx + 6, cy - radius - 4), (cx + 2, cy - radius + 4)]
        pygame.draw.polygon(self.screen, COLOR_FOOD_LEAF, leaf_pts)

    def _draw_bonus_food(self, pos: tuple[int, int], elapsed_seconds: float) -> None:
        """Draw a pulsing golden star/gem bonus food at grid position."""
        cx = pos[0] * CELL_SIZE + CELL_SIZE // 2
        cy = HUD_HEIGHT + pos[1] * CELL_SIZE + CELL_SIZE // 2
        pulse = 1.0 + 0.14 * math.sin(elapsed_seconds * 9.0)
        outer_r = CELL_SIZE * 0.44 * pulse
        inner_r = outer_r * 0.48

        # Soft halo
        halo_surf = pygame.Surface((CELL_SIZE * 2, CELL_SIZE * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            halo_surf,
            (255, 206, 68, 55),
            (CELL_SIZE, CELL_SIZE),
            int(outer_r * 1.25),
        )
        self.screen.blit(halo_surf, halo_surf.get_rect(center=(cx, cy)))

        points = []
        rot = elapsed_seconds * 1.8
        for i in range(10):
            angle = rot + i * (math.pi / 5)
            r = outer_r if i % 2 == 0 else inner_r
            points.append((cx + math.cos(angle) * r, cy + math.sin(angle) * r))
        pygame.draw.polygon(self.screen, COLOR_GOLD, points)
        pygame.draw.polygon(self.screen, (255, 248, 200), points, 2)

    def _draw_dragon_body(self, snake: list[tuple[int, int]]) -> None:
        """Draw scaled dragon body segments from tail to neck."""
        total = len(snake)
        if total <= 1:
            return

        for idx in range(total - 1, 0, -1):
            gx, gy = snake[idx]
            cx = gx * CELL_SIZE + CELL_SIZE // 2
            cy = HUD_HEIGHT + gy * CELL_SIZE + CELL_SIZE // 2

            # Taper slightly toward the tail tip
            taper = 1.0 - (idx / max(total, 2)) * 0.34
            radius = max(5, int((CELL_SIZE * 0.42) * taper))
            body_color = COLOR_BODY_PRIMARY if idx % 2 == 1 else COLOR_BODY_ALT

            pygame.draw.circle(self.screen, COLOR_DRAGON_HEAD_DARK, (cx, cy), radius + 1)
            pygame.draw.circle(self.screen, body_color, (cx, cy), radius)

            # Dorsal dragon scale diamond along the back
            ridge_r = max(2, int(radius * 0.45))
            diamond = [
                (cx, cy - ridge_r),
                (cx + ridge_r, cy),
                (cx, cy + ridge_r),
                (cx - ridge_r, cy),
            ]
            pygame.draw.polygon(self.screen, COLOR_BODY_RIDGE, diamond)

    def _get_dragon_head_sprite(
        self, direction: Direction, tongue_out: bool, cell_size: int
    ) -> pygame.Surface:
        """Return a cached, anti-aliased Dragon Head with Big Ears sprite for the given direction."""
        key = (direction, tongue_out, cell_size)
        cached = self._head_cache.get(key)
        if cached is not None:
            return cached

        sprite = self._build_dragon_head_sprite(cell_size, tongue_out)
        angle = _DIRECTION_ANGLES[direction]
        if angle != 0:
            sprite = pygame.transform.rotate(sprite, angle)
        self._head_cache[key] = sprite
        return sprite

    @staticmethod
    def _build_dragon_head_sprite(cell_size: int, tongue_out: bool) -> pygame.Surface:
        """Draw an expressive vector dragon head with big flared ears facing RIGHT."""
        scale = 3
        canvas_px = int(cell_size * 2.15) * scale
        hi_res = pygame.Surface((canvas_px, canvas_px), pygame.SRCALPHA)
        cx, cy = canvas_px / 2.0, canvas_px / 2.0
        u = cell_size * scale  # 1 cell unit in high-res pixels

        # 1. Animated forked dragon tongue (drawn behind snout tip)
        if tongue_out:
            t_start = cx + u * 0.50
            t_mid = cx + u * 0.78
            t_tip = cx + u * 0.94
            w = max(2, int(u * 0.055))
            pygame.draw.line(hi_res, COLOR_DRAGON_TONGUE, (t_start, cy), (t_mid, cy), w)
            pygame.draw.line(
                hi_res, COLOR_DRAGON_TONGUE, (t_mid, cy), (t_tip, cy - u * 0.13), w
            )
            pygame.draw.line(
                hi_res, COLOR_DRAGON_TONGUE, (t_mid, cy), (t_tip, cy + u * 0.13), w
            )

        # 2. Big flared dragon ears (symmetric top and bottom relative to RIGHT axis)
        for sign in (-1, 1):
            outer_ear = [
                (cx - u * 0.08, cy + sign * u * 0.24),
                (cx - u * 0.28, cy + sign * u * 0.88),  # Big flared ear tip!
                (cx - u * 0.56, cy + sign * u * 0.76),
                (cx - u * 0.36, cy + sign * u * 0.36),
                (cx - u * 0.30, cy + sign * u * 0.16),
            ]
            inner_ear = [
                (cx - u * 0.14, cy + sign * u * 0.32),
                (cx - u * 0.29, cy + sign * u * 0.76),
                (cx - u * 0.45, cy + sign * u * 0.67),
                (cx - u * 0.32, cy + sign * u * 0.36),
            ]
            pygame.draw.polygon(hi_res, COLOR_DRAGON_HEAD_DARK, outer_ear)
            pygame.draw.polygon(hi_res, COLOR_DRAGON_EAR_OUTER, outer_ear, 0)
            pygame.draw.polygon(
                hi_res, COLOR_DRAGON_HEAD_DARK, outer_ear, max(2, int(u * 0.04))
            )
            pygame.draw.polygon(hi_res, COLOR_DRAGON_EAR_INNER, inner_ear)

        # 3. Swept twin dragon horns tucked between skull and big ears
        for sign in (-1, 1):
            horn = [
                (cx - u * 0.18, cy + sign * u * 0.18),
                (cx - u * 0.64, cy + sign * u * 0.34),
                (cx - u * 0.30, cy + sign * u * 0.08),
            ]
            pygame.draw.polygon(hi_res, COLOR_DRAGON_HORN, horn)
            pygame.draw.polygon(
                hi_res, COLOR_DRAGON_HEAD_DARK, horn, max(1, int(u * 0.03))
            )

        # 4. Main dragon skull + tapered snout
        head_poly = [
            (cx - u * 0.38, cy - u * 0.28),
            (cx - u * 0.02, cy - u * 0.36),
            (cx + u * 0.36, cy - u * 0.24),
            (cx + u * 0.58, cy - u * 0.11),
            (cx + u * 0.58, cy + u * 0.11),
            (cx + u * 0.36, cy + u * 0.24),
            (cx - u * 0.02, cy + u * 0.36),
            (cx - u * 0.38, cy + u * 0.28),
            (cx - u * 0.45, cy),
        ]
        pygame.draw.polygon(hi_res, COLOR_DRAGON_HEAD, head_poly)
        pygame.draw.polygon(
            hi_res, COLOR_DRAGON_HEAD_DARK, head_poly, max(2, int(u * 0.045))
        )

        # Snout bridge highlight
        snout_poly = [
            (cx - u * 0.06, cy - u * 0.16),
            (cx + u * 0.52, cy - u * 0.08),
            (cx + u * 0.52, cy + u * 0.08),
            (cx - u * 0.06, cy + u * 0.16),
        ]
        pygame.draw.polygon(hi_res, COLOR_DRAGON_SNOUT, snout_poly)

        # 5. Glowing amber eyes with slit pupils and brow crests
        for sign in (-1, 1):
            ex = cx + u * 0.10
            ey = cy + sign * u * 0.19
            eye_r = max(3, int(u * 0.11))
            pygame.draw.circle(hi_res, COLOR_DRAGON_HEAD_DARK, (ex, ey), eye_r + 2)
            pygame.draw.circle(hi_res, COLOR_DRAGON_EYE, (ex, ey), eye_r)
            pupil_rect = pygame.Rect(
                ex - u * 0.025, ey - u * 0.075, max(2, u * 0.05), max(4, u * 0.15)
            )
            pygame.draw.ellipse(hi_res, COLOR_DRAGON_PUPIL, pupil_rect)
            pygame.draw.circle(
                hi_res,
                (255, 255, 255),
                (int(ex + u * 0.03), int(ey - sign * u * 0.03)),
                max(1, int(u * 0.025)),
            )

        # 6. Nostrils near snout tip
        for sign in (-1, 1):
            nx = int(cx + u * 0.44)
            ny = int(cy + sign * u * 0.065)
            pygame.draw.circle(hi_res, COLOR_DRAGON_HEAD_DARK, (nx, ny), max(2, int(u * 0.038)))

        final_size = canvas_px // scale
        return pygame.transform.smoothscale(hi_res, (final_size, final_size))

    def _draw_menu_overlay(self, engine: SnakeEngine, elapsed_seconds: float) -> None:
        """Render the start menu overlay with dragon emblem, settings, and Start CTA."""
        self._draw_dim_backdrop(185)
        card = pygame.Rect(0, 0, 490, 440)
        card.center = (WINDOW_WIDTH // 2, HUD_HEIGHT + PLAYFIELD_HEIGHT // 2)
        self._draw_card(card)

        # Hero dragon head emblem
        tongue_out = int(elapsed_seconds * 3.0) % 4 == 0
        emblem = self._build_dragon_head_sprite(46, tongue_out)
        self.screen.blit(emblem, emblem.get_rect(center=(card.centerx, card.top + 54)))

        title = self.font_title.render("DRAGON SNAKE", True, COLOR_DRAGON_SNOUT)
        self.screen.blit(title, title.get_rect(center=(card.centerx, card.top + 112)))

        # Difficulty selection row
        diff_lbl = self.font_small.render("DIFFICULTY (1 / 2 / 3)", True, COLOR_TEXT_MUTED)
        self.screen.blit(diff_lbl, diff_lbl.get_rect(center=(card.centerx, card.top + 150)))

        btn_w, btn_h, gap = 112, 38, 16
        total_w = btn_w * 3 + gap * 2
        start_x = card.centerx - total_w // 2
        for idx, name in enumerate(DIFFICULTY_ORDER):
            rect = pygame.Rect(start_x + idx * (btn_w + gap), card.top + 166, btn_w, btn_h)
            selected = engine.difficulty == name
            accent = DIFFICULTIES[name].accent_color
            fill = (36, 52, 74) if selected else (24, 32, 48)
            pygame.draw.rect(self.screen, fill, rect, border_radius=10)
            pygame.draw.rect(
                self.screen, accent if selected else COLOR_HUD_BORDER, rect, 2, border_radius=10
            )
            txt = self.font_medium.render(name, True, accent if selected else COLOR_TEXT_MUTED)
            self.screen.blit(txt, txt.get_rect(center=rect.center))
            self.interactive_rects[f"diff_{name}"] = rect

        # Wall mode toggle button
        wall_lbl = self.font_small.render("WALL MODE (W)", True, COLOR_TEXT_MUTED)
        self.screen.blit(wall_lbl, wall_lbl.get_rect(center=(card.centerx, card.top + 226)))

        wall_rect = pygame.Rect(card.centerx - 150, card.top + 242, 300, 40)
        wall_accent = COLOR_WRAP_BORDER if engine.wrap_around else COLOR_WALL_BORDER
        wall_caption = (
            "Wrap-Around Edges (Pass Through)"
            if engine.wrap_around
            else "Solid Walls (Classic Arcade)"
        )
        pygame.draw.rect(self.screen, (28, 38, 56), wall_rect, border_radius=10)
        pygame.draw.rect(self.screen, wall_accent, wall_rect, 2, border_radius=10)
        wall_txt = self.font_medium.render(wall_caption, True, COLOR_TEXT_PRIMARY)
        self.screen.blit(wall_txt, wall_txt.get_rect(center=wall_rect.center))
        self.interactive_rects["menu_wall"] = wall_rect

        # Start CTA button
        start_rect = pygame.Rect(card.centerx - 130, card.top + 306, 260, 48)
        pygame.draw.rect(self.screen, COLOR_DRAGON_HEAD, start_rect, border_radius=12)
        pygame.draw.rect(self.screen, COLOR_BODY_RIDGE, start_rect, 2, border_radius=12)
        start_txt = self.font_large.render("START GAME", True, (10, 22, 16))
        self.screen.blit(start_txt, start_txt.get_rect(center=start_rect.center))
        self.interactive_rects["menu_start"] = start_rect

        # Controls hint
        hint1 = self.font_small.render(
            "Move: Arrows / WASD   |   Pause: P / Space   |   Mute: M",
            True,
            COLOR_TEXT_MUTED,
        )
        hint2 = self.font_small.render(
            f"Best ({engine.difficulty}, {'Wrap' if engine.wrap_around else 'Solid'}): {engine.high_score}   |   Overall Best: {engine.overall_high_score}",
            True,
            COLOR_GOLD,
        )
        self.screen.blit(hint1, hint1.get_rect(center=(card.centerx, card.top + 382)))
        self.screen.blit(hint2, hint2.get_rect(center=(card.centerx, card.top + 408)))

    def _draw_pause_overlay(self, engine: SnakeEngine) -> None:
        """Render pause dialog overlay."""
        self._draw_dim_backdrop(165)
        card = pygame.Rect(0, 0, 380, 240)
        card.center = (WINDOW_WIDTH // 2, HUD_HEIGHT + PLAYFIELD_HEIGHT // 2)
        self._draw_card(card)

        title = self.font_title.render("PAUSED", True, COLOR_GOLD)
        self.screen.blit(title, title.get_rect(center=(card.centerx, card.top + 48)))

        lines = [
            "Space / P  -  Resume",
            f"W  -  Wall Mode ({'Wrap' if engine.wrap_around else 'Solid'})",
            "R  -  Restart Run",
            "Esc  -  Main Menu",
        ]
        for i, line in enumerate(lines):
            txt = self.font_medium.render(line, True, COLOR_TEXT_PRIMARY)
            self.screen.blit(txt, txt.get_rect(center=(card.centerx, card.top + 104 + i * 32)))

    def _draw_game_over_overlay(self, engine: SnakeEngine) -> None:
        """Render game over summary with score, high score badge, and restart actions."""
        self._draw_dim_backdrop(180)
        card = pygame.Rect(0, 0, 410, 290)
        card.center = (WINDOW_WIDTH // 2, HUD_HEIGHT + PLAYFIELD_HEIGHT // 2)
        self._draw_card(card)

        title = self.font_title.render("GAME OVER", True, (244, 96, 96))
        self.screen.blit(title, title.get_rect(center=(card.centerx, card.top + 46)))

        if engine.beat_high_score_this_run and engine.score > 0:
            badge = self.font_medium.render("NEW HIGH SCORE!", True, COLOR_GOLD)
            self.screen.blit(badge, badge.get_rect(center=(card.centerx, card.top + 86)))

        score_txt = self.font_large.render(f"Score: {engine.score}", True, COLOR_TEXT_PRIMARY)
        best_txt = self.font_medium.render(f"Mode Best: {engine.high_score}", True, COLOR_GOLD)
        self.screen.blit(score_txt, score_txt.get_rect(center=(card.centerx, card.top + 128)))
        self.screen.blit(best_txt, best_txt.get_rect(center=(card.centerx, card.top + 162)))

        retry_rect = pygame.Rect(card.centerx - 155, card.top + 196, 145, 42)
        menu_rect = pygame.Rect(card.centerx + 10, card.top + 196, 145, 42)

        pygame.draw.rect(self.screen, COLOR_DRAGON_HEAD, retry_rect, border_radius=10)
        retry_lbl = self.font_medium.render("PLAY AGAIN (R)", True, (10, 22, 16))
        self.screen.blit(retry_lbl, retry_lbl.get_rect(center=retry_rect.center))
        self.interactive_rects["gameover_retry"] = retry_rect

        pygame.draw.rect(self.screen, (36, 48, 70), menu_rect, border_radius=10)
        pygame.draw.rect(self.screen, COLOR_HUD_BORDER, menu_rect, 2, border_radius=10)
        menu_lbl = self.font_medium.render("MENU (Esc)", True, COLOR_TEXT_PRIMARY)
        self.screen.blit(menu_lbl, menu_lbl.get_rect(center=menu_rect.center))
        self.interactive_rects["gameover_menu"] = menu_rect

        hint = self.font_small.render("Press Enter / Space to Retry", True, COLOR_TEXT_MUTED)
        self.screen.blit(hint, hint.get_rect(center=(card.centerx, card.top + 260)))

    def _draw_dim_backdrop(self, alpha: int) -> None:
        """Draw a translucent backdrop over the playfield."""
        overlay = pygame.Surface((WINDOW_WIDTH, PLAYFIELD_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 12, 20, alpha))
        self.screen.blit(overlay, (0, HUD_HEIGHT))

    def _draw_card(self, rect: pygame.Rect) -> None:
        """Draw a styled modal card."""
        pygame.draw.rect(self.screen, COLOR_HUD_BG, rect, border_radius=16)
        pygame.draw.rect(self.screen, COLOR_HUD_BORDER, rect, 2, border_radius=16)
