"""Reusable plasma projectile entity."""

import pygame

from game.settings import PROJECTILE_TRAIL_LENGTH


class Projectile:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.velocity = pygame.Vector2()
        self.direction = pygame.Vector2(1, 0)
        self.speed = 0.0
        self.damage = 0.0
        self.lifetime = 0.0
        self.active = False
        self.radius = 0
        self.owner = "NONE"
        self.trail: list[pygame.Vector2] = []

    def reset(
        self,
        position: pygame.Vector2,
        direction: pygame.Vector2,
        speed: float,
        damage: float,
        lifetime: float,
        radius: int,
        owner: str,
    ) -> None:
        self.position.update(position)
        self.direction = direction.normalize() if direction.length_squared() else pygame.Vector2(1, 0)
        self.speed = speed
        self.velocity = self.direction * speed
        self.damage = damage
        self.lifetime = lifetime
        self.radius = radius
        self.owner = owner
        self.trail.clear()
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def update(self, dt: float, active_bounds: pygame.Rect) -> None:
        if not self.active:
            return
        self.trail.append(self.position.copy())
        if len(self.trail) > PROJECTILE_TRAIL_LENGTH:
            del self.trail[0]
        self.position += self.velocity * dt
        self.lifetime -= dt
        if self.lifetime <= 0 or not active_bounds.collidepoint(self.position):
            self.deactivate()

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        if self.owner == "ENEMY":
            self._draw_enemy(surface)
            return
        trail_count = len(self.trail)
        for index, trail_position in enumerate(self.trail):
            intensity = (index + 1) / max(1, trail_count)
            radius = max(1, int(self.radius * intensity * 0.75))
            color = (int(90 + 60 * intensity), int(70 + 50 * intensity), int(190 + 60 * intensity))
            pygame.draw.circle(surface, color, trail_position, radius)
        pygame.draw.circle(surface, (120, 90, 230), self.position, self.radius + 5)
        pygame.draw.circle(surface, (158, 122, 255), self.position, self.radius + 2)
        pygame.draw.circle(surface, (228, 214, 255), self.position, self.radius)
        # tiny 4-point sparkle (cheap, reads as "star energy")
        spark = max(2, self.radius + 3)
        cx, cy = int(self.position.x), int(self.position.y)
        pygame.draw.line(surface, (255, 255, 255), (cx - spark, cy), (cx + spark, cy), 2)
        pygame.draw.line(surface, (255, 255, 255), (cx, cy - spark), (cx, cy + spark), 2)
        pygame.draw.circle(surface, (255, 255, 255), self.position, max(1, self.radius // 2))

    def _draw_enemy(self, surface: pygame.Surface) -> None:
        trail_count = len(self.trail)
        for index, trail_position in enumerate(self.trail):
            intensity = (index + 1) / max(1, trail_count)
            radius = max(1, int(self.radius * intensity * 0.8))
            color = (int(255 - 40 * intensity), int(190 - 40 * intensity), int(170 - 50 * intensity))
            pygame.draw.circle(surface, color, trail_position, radius)
        pygame.draw.circle(surface, (255, 145, 120), self.position, self.radius + 5)
        pygame.draw.circle(surface, (255, 196, 170), self.position, self.radius + 2)
        pygame.draw.circle(surface, (255, 248, 220), self.position, self.radius)
        pygame.draw.circle(surface, (255, 255, 255), self.position, max(1, self.radius // 2))
