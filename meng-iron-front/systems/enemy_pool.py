"""Fixed-capacity pool for reusable enemies."""

import pygame

from entities.enemy import Enemy, EnemyType


class EnemyPool:
    def __init__(self, size: int) -> None:
        self.enemies = [Enemy(index) for index in range(size)]
        self.peak_active = 0

    @property
    def size(self) -> int:
        return len(self.enemies)

    @property
    def active_count(self) -> int:
        return sum(enemy.active for enemy in self.enemies)

    def acquire(self, enemy_type: EnemyType, position: pygame.Vector2) -> Enemy | None:
        enemy = next((item for item in self.enemies if not item.active), None)
        if enemy is None:
            return None
        enemy.reset(enemy_type, position)
        self.peak_active = max(self.peak_active, self.active_count)
        return enemy

    def reset(self) -> None:
        for enemy in self.enemies:
            enemy.deactivate()
        self.peak_active = 0
