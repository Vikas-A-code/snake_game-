"""Procedural arcade sound effects using pygame.mixer (no external audio files)."""

from __future__ import annotations

from array import array
import math
from typing import Optional

import pygame


class SoundManager:
    """Synthesizes and plays lightweight retro arcade sound effects."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.available = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._init_mixer()

    def _init_mixer(self) -> None:
        """Initialize audio mixer gracefully if an audio device exists."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self._sounds = {
                "eat": self._synth_sequence([(520, 0.055), (780, 0.075)], volume=0.28),
                "bonus": self._synth_sequence(
                    [(660, 0.06), (880, 0.06), (1175, 0.11)], volume=0.32
                ),
                "bonus_spawn": self._synth_sequence([(740, 0.05), (988, 0.08)], volume=0.22),
                "gameover": self._synth_sequence(
                    [(360, 0.10), (270, 0.12), (180, 0.22)], volume=0.32, wave="saw"
                ),
                "click": self._synth_sequence([(600, 0.035)], volume=0.18),
            }
            self.available = True
        except pygame.error:
            self.available = False

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new enabled status."""
        self.enabled = not self.enabled
        return self.enabled

    def play(self, name: str) -> None:
        """Play a named sound effect if audio is enabled and available."""
        if not self.enabled or not self.available:
            return
        sound: Optional[pygame.mixer.Sound] = self._sounds.get(name)
        if sound is not None:
            sound.play()

    @staticmethod
    def _synth_sequence(
        notes: list[tuple[float, float]],
        volume: float = 0.3,
        wave: str = "square",
        sample_rate: int = 22050,
    ) -> pygame.mixer.Sound:
        """Build a 16-bit mono PCM Sound from (frequency_hz, duration_sec) notes."""
        samples = array("h")
        max_amp = int(32767 * max(0.0, min(1.0, volume)))

        for freq, duration in notes:
            total_frames = max(1, int(sample_rate * duration))
            fade_frames = max(1, int(total_frames * 0.18))
            for i in range(total_frames):
                phase = (i * freq / sample_rate) % 1.0
                if wave == "saw":
                    raw = 2.0 * phase - 1.0
                else:
                    raw = 1.0 if phase < 0.5 else -1.0

                # Smooth envelope at start and end to avoid clicks
                env = 1.0
                if i < fade_frames:
                    env = i / fade_frames
                elif i > total_frames - fade_frames:
                    env = (total_frames - i) / fade_frames

                samples.append(int(raw * env * max_amp))

        return pygame.mixer.Sound(buffer=samples.tobytes())
