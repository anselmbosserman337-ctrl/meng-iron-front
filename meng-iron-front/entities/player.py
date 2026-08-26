"""Stage 1 player tank prototype."""

import math

import pygame

from game.settings import (
    COLOR_ACCENT,
    COLOR_PRIMARY,
    PLAYER_MUZZLE_OFFSET,
    PLAYER_RECOIL_DISTANCE,
    PLAYER_RECOIL_RECOVERY,
    PLAYER_SPEED,
)


class Player:
    def __init__(self, position: tuple[float, float]) -> None:
        self.position = pygame.Vector2(position)
        self.body_angle = -90.0
        self.turret_angle = -90.0
        self.radius = 27
        self.recoil = 0.0

    def reset(self, position: tuple[float, float]) -> None:
        self.position.update(position)
        self.body_angle = -90.0
        self.turret_angle = -90.0
        self.recoil = 0.0

    def update(
        self,
        dt: float,
        movement: pygame.Vector2,
        aim_position: pygame.Vector2,
        arena: pygame.Rect,
    ) -> None:
        if movement.length_squared() > 0:
            self.position += movement * PLAYER_SPEED * dt
            self.body_angle = math.degrees(math.atan2(movement.y, movement.x))

        self.position.x = max(arena.left + self.radius, min(arena.right - self.radius, self.position.x))
        self.position.y = max(arena.top + self.radius, min(arena.bottom - self.radius, self.position.y))

        aim = aim_position - self.position
        if aim.length_squared() > 0:
            self.turret_angle = math.degrees(math.atan2(aim.y, aim.x))

        self.recoil = max(0.0, self.recoil - PLAYER_RECOIL_RECOVERY * dt)

    def turret_direction(self) -> pygame.Vector2:
        return pygame.Vector2(1, 0).rotate(self.turret_angle)

    def muzzle_position(self) -> pygame.Vector2:
        return self.position + self.turret_direction() * (PLAYER_MUZZLE_OFFSET - self.recoil)

    def apply_recoil(self) -> None:
        self.recoil = PLAYER_RECOIL_DISTANCE

    @staticmethod
    def _rotated_points(
        center: pygame.Vector2,
        points: list[tuple[float, float]],
        angle: float,
    ) -> list[pygame.Vector2]:
        return [center + pygame.Vector2(point).rotate(angle) for point in points]

    def draw(self, surface: pygame.Surface) -> None:
        center = self.position
        body = self._rotated_points(center, [(-28, -20), (28, -20), (33, 0), (28, 20), (-28, 20), (-33, 0)], self.body_angle)
        pygame.draw.polygon(surface, (20, 27, 53), body)
        pygame.draw.polygon(surface, COLOR_PRIMARY, body, 3)

        forward = pygame.Vector2(1, 0).rotate(self.body_angle)
        side = forward.rotate(90)
        for offset in (-20, 20):
            track_center = center + side * offset
            pygame.draw.line(surface, (91, 104, 145), track_center - forward * 22, track_center + forward * 22, 7)

        barrel_direction = self.turret_direction()
        barrel_end = center + barrel_direction * (42 - self.recoil)
        pygame.draw.line(surface, (184, 193, 255), center, barrel_end, 9)
        pygame.draw.circle(surface, COLOR_ACCENT, center, 17)
        pygame.draw.circle(surface, (210, 215, 255), center, 17, 2)
        pygame.draw.circle(surface, (236, 240, 255), barrel_end + barrel_direction, 5)
