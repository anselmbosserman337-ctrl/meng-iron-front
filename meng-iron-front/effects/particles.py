"""Low-cost menu ambience particles."""

import random

import pygame

from game.settings import SCREEN_HEIGHT, SCREEN_WIDTH


class AmbientParticles:
    def __init__(self, count: int = 42) -> None:
        self.particles = [
            [random.uniform(0, SCREEN_WIDTH), random.uniform(0, SCREEN_HEIGHT), random.uniform(8, 25), random.randint(1, 2)]
            for _ in range(count)
        ]

    def update(self, dt: float) -> None:
        for particle in self.particles:
            particle[1] -= particle[2] * dt
            if particle[1] < -4:
                particle[0] = random.uniform(0, SCREEN_WIDTH)
                particle[1] = SCREEN_HEIGHT + 4

    def draw(self, surface: pygame.Surface) -> None:
        for x_pos, y_pos, _, radius in self.particles:
            pygame.draw.circle(surface, (71, 82, 157), (int(x_pos), int(y_pos)), int(radius))
