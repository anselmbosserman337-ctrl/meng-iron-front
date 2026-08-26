"""Small pooled muzzle-flash effect."""

import pygame


class MuzzleFlash:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.direction = pygame.Vector2(1, 0)
        self.duration = 0.0
        self.remaining = 0.0
        self.active = False

    def reset(self, position: pygame.Vector2, direction: pygame.Vector2, duration: float) -> None:
        self.position.update(position)
        self.direction = direction.normalize() if direction.length_squared() else pygame.Vector2(1, 0)
        self.duration = duration
        self.remaining = duration
        self.active = True

    def update(self, dt: float) -> None:
        self.remaining -= dt
        if self.remaining <= 0:
            self.active = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        intensity = self.remaining / self.duration
        center = self.position
        forward = self.direction
        side = forward.rotate(90)
        core_radius = max(2, int(8 * intensity))
        pygame.draw.circle(surface, (83, 90, 220), center, core_radius + 8)
        pygame.draw.circle(surface, (198, 210, 255), center, core_radius + 3)
        pygame.draw.circle(surface, (255, 255, 255), center, core_radius)
        pygame.draw.line(surface, (160, 168, 255), center - side * 13 * intensity, center + side * 13 * intensity, 3)
        pygame.draw.line(surface, (210, 222, 255), center, center + forward * 21 * intensity, 4)


class MuzzleFlashPool:
    def __init__(self, size: int) -> None:
        self.flashes = [MuzzleFlash() for _ in range(size)]

    def spawn(self, position: pygame.Vector2, direction: pygame.Vector2, duration: float) -> None:
        flash = next((item for item in self.flashes if not item.active), self.flashes[0])
        flash.reset(position, direction, duration)

    def update(self, dt: float) -> None:
        for flash in self.flashes:
            if flash.active:
                flash.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        for flash in self.flashes:
            if flash.active:
                flash.draw(surface)

    def reset(self) -> None:
        for flash in self.flashes:
            flash.active = False
