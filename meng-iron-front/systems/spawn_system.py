"""Weighted edge spawning for the Prototype Arena."""

from __future__ import annotations

import random
from typing import Callable

import pygame

from entities.enemy import ENEMY_CONFIGS, Enemy, EnemyType
from game.settings import (
    ENEMY_INITIAL_SPAWN_DELAY,
    ENEMY_MAX_ACTIVE,
    ENEMY_SAFE_SPAWN_DISTANCE,
    ENEMY_SPAWN_ACCELERATION,
    ENEMY_SPAWN_INTERVAL,
    ENEMY_SPAWN_MIN_INTERVAL,
    HEAVY_WEIGHT,
    SCOUT_WEIGHT,
    STRIKER_WEIGHT,
)


class SpawnSystem:
    def __init__(self, seed: int = 1703) -> None:
        self.random = random.Random(seed)
        self.cooldown = ENEMY_INITIAL_SPAWN_DELAY
        self.elapsed = 0.0

    def reset(self) -> None:
        self.random.seed(1703)
        self.cooldown = ENEMY_INITIAL_SPAWN_DELAY
        self.elapsed = 0.0

    def update(
        self,
        dt: float,
        player_position: pygame.Vector2,
        arena: pygame.Rect,
        active_count: int,
        spawn: Callable[[EnemyType, pygame.Vector2], Enemy | None],
    ) -> Enemy | None:
        self.elapsed += dt
        self.cooldown = max(0.0, self.cooldown - dt)
        if self.cooldown > 0 or active_count >= ENEMY_MAX_ACTIVE:
            return None

        enemy_type = self.random.choices(
            (EnemyType.SCOUT, EnemyType.STRIKER, EnemyType.HEAVY),
            weights=(SCOUT_WEIGHT, STRIKER_WEIGHT, HEAVY_WEIGHT),
            k=1,
        )[0]
        position = self._safe_edge_position(enemy_type, player_position, arena)
        interval = max(
            ENEMY_SPAWN_MIN_INTERVAL,
            ENEMY_SPAWN_INTERVAL - self.elapsed * ENEMY_SPAWN_ACCELERATION,
        )
        self.cooldown = interval
        return spawn(enemy_type, position) if position is not None else None

    def _safe_edge_position(
        self,
        enemy_type: EnemyType,
        player_position: pygame.Vector2,
        arena: pygame.Rect,
    ) -> pygame.Vector2 | None:
        radius = ENEMY_CONFIGS[enemy_type].radius
        for _ in range(16):
            edge = self.random.randrange(4)
            if edge == 0:
                position = pygame.Vector2(self.random.uniform(arena.left + radius, arena.right - radius), arena.top + radius)
            elif edge == 1:
                position = pygame.Vector2(self.random.uniform(arena.left + radius, arena.right - radius), arena.bottom - radius)
            elif edge == 2:
                position = pygame.Vector2(arena.left + radius, self.random.uniform(arena.top + radius, arena.bottom - radius))
            else:
                position = pygame.Vector2(arena.right - radius, self.random.uniform(arena.top + radius, arena.bottom - radius))
            if position.distance_squared_to(player_position) >= ENEMY_SAFE_SPAWN_DISTANCE**2:
                return position
        return None

    def safe_edge_position(
        self,
        enemy_type: EnemyType,
        player_position: pygame.Vector2,
        arena: pygame.Rect,
    ) -> pygame.Vector2:
        """Public safe-spawn helper reused by the data-driven wave manager."""
        position = self._safe_edge_position(enemy_type, player_position, arena)
        if position is None:
            radius = ENEMY_CONFIGS[enemy_type].radius
            return pygame.Vector2(
                arena.left + radius + 6,
                arena.top + arena.height * (0.25 + 0.5 * self.random.random()),
            )
        return position
