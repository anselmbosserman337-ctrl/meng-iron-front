"""Pooled Energy Star pickups with magnet attraction and XP collection (Stage 5)."""

from __future__ import annotations

import math
import random

import pygame

from entities.player import Player
from game.settings import (
    COLOR_CREAM,
    COLOR_MAGNET,
    COLOR_MINT,
    PICKUP_DRIFT_DAMP,
    PICKUP_LIFETIME,
    PICKUP_MAGNET_PULL_SPEED,
    PICKUP_MAGNET_RANGE,
    PICKUP_POOL_SIZE,
    PICKUP_RADIUS,
)

_PASTEL_STAR_COLORS = [COLOR_CREAM, COLOR_MAGNET, COLOR_MINT, (255, 244, 170)]


class Pickup:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.velocity = pygame.Vector2()
        self.radius = PICKUP_RADIUS
        self.xp_value = 0
        self.lifetime = 0.0
        self.color = COLOR_CREAM
        self.active = False
        self.spin = 0.0

    def reset(self, position: pygame.Vector2, xp_value: int) -> None:
        self.position.update(position)
        self.velocity.update(0, 0)
        self.radius = PICKUP_RADIUS
        self.xp_value = xp_value
        self.lifetime = PICKUP_LIFETIME
        self.color = random.choice(_PASTEL_STAR_COLORS)
        self.spin = random.uniform(0, math.tau)
        self.active = True

    def deactivate(self) -> None:
        self.active = False

    def update(self, dt: float, player: Player, arena: pygame.Rect, magnet_range: float) -> bool:
        """Advance one pickup. Returns True if collected this frame."""
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.deactivate()
            return False
        self.spin += dt * 2.2
        to_player = player.position - self.position
        distance = to_player.length()
        if distance <= self.radius + player.radius:
            self.deactivate()
            return True
        if distance < magnet_range and distance > 0:
            pull = PICKUP_MAGNET_PULL_SPEED * (1.0 + (1.0 - distance / magnet_range) * 1.6)
            self.velocity = to_player.normalize() * pull
        else:
            self.velocity *= PICKUP_DRIFT_DAMP
        self.position += self.velocity * dt
        self.position.x = max(arena.left + self.radius, min(arena.right - self.radius, self.position.x))
        self.position.y = max(arena.top + self.radius, min(arena.bottom - self.radius, self.position.y))
        return False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        points = []
        for index in range(10):
            angle = self.spin + index * math.pi / 5
            radius = self.radius if index % 2 == 0 else self.radius * 0.45
            points.append(self.position + pygame.Vector2(math.cos(angle), math.sin(angle)) * radius)
        pygame.draw.polygon(surface, COLOR_CREAM, points)
        pygame.draw.polygon(surface, self.color, points, 3)
        pygame.draw.circle(surface, self.color, self.position, max(2, self.radius // 3))


class PickupPool:
    def __init__(self, size: int) -> None:
        self.pickups = [Pickup() for _ in range(size)]
        self.peak_active = 0

    @property
    def size(self) -> int:
        return len(self.pickups)

    @property
    def active_count(self) -> int:
        return sum(pickup.active for pickup in self.pickups)

    def acquire(self, position: pygame.Vector2, xp_value: int) -> Pickup | None:
        for pickup in self.pickups:
            if not pickup.active:
                pickup.reset(position, xp_value)
                self.peak_active = max(self.peak_active, self.active_count)
                return pickup
        return None

    def update(self, dt: float, player: Player, arena: pygame.Rect) -> int:
        if not player.alive:
            return 0
        magnet_range = PICKUP_MAGNET_RANGE * player.magnet_range_mult
        collected = 0
        for pickup in self.pickups:
            if not pickup.active:
                continue
            if pickup.update(dt, player, arena, magnet_range):
                collected += pickup.xp_value
        return collected

    def draw(self, surface: pygame.Surface) -> None:
        for pickup in self.pickups:
            if pickup.active:
                pickup.draw(surface)

    def reset(self) -> None:
        for pickup in self.pickups:
            pickup.deactivate()
        self.peak_active = 0
