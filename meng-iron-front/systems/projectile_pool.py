"""Fixed-size projectile object pool."""

import pygame

from entities.projectile import Projectile


class ProjectilePool:
    def __init__(self, size: int) -> None:
        self.projectiles = [Projectile() for _ in range(size)]
        self.peak_active = 0

    @property
    def size(self) -> int:
        return len(self.projectiles)

    @property
    def active_count(self) -> int:
        return sum(projectile.active for projectile in self.projectiles)

    def acquire(
        self,
        position: pygame.Vector2,
        direction: pygame.Vector2,
        speed: float,
        damage: float,
        lifetime: float,
        radius: int,
        owner: str,
    ) -> Projectile | None:
        for projectile in self.projectiles:
            if not projectile.active:
                projectile.reset(position, direction, speed, damage, lifetime, radius, owner)
                self.peak_active = max(self.peak_active, self.active_count)
                return projectile
        return None

    def update(self, dt: float, active_bounds: pygame.Rect) -> None:
        for projectile in self.projectiles:
            if projectile.active:
                projectile.update(dt, active_bounds)

    def draw(self, surface: pygame.Surface) -> None:
        for projectile in self.projectiles:
            if projectile.active:
                projectile.draw(surface)

    def reset(self) -> None:
        for projectile in self.projectiles:
            projectile.deactivate()
            projectile.trail.clear()
        self.peak_active = 0
