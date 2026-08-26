"""Render-offset camera with restrained screen shake."""

import random

import pygame


class Camera:
    def __init__(self) -> None:
        self.offset = pygame.Vector2()
        self._strength = 0.0
        self._duration = 0.0
        self._remaining = 0.0

    def add_shake(self, strength: float, duration: float) -> None:
        self._strength = min(4.0, max(self._strength, strength))
        self._duration = max(self._duration, duration)
        self._remaining = max(self._remaining, duration)

    def update(self, dt: float) -> None:
        self._remaining = max(0.0, self._remaining - dt)
        if self._remaining <= 0 or self._duration <= 0:
            self.offset.update(0, 0)
            self._strength = 0.0
            self._duration = 0.0
            return
        fade = self._remaining / self._duration
        amount = self._strength * fade
        self.offset.update(random.uniform(-amount, amount), random.uniform(-amount, amount))

    def reset(self) -> None:
        self.offset.update(0, 0)
        self._strength = 0.0
        self._duration = 0.0
        self._remaining = 0.0
