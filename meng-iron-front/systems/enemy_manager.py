"""Enemy pool, spawning, movement, separation, and rendering."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pygame

from entities.enemy import ENEMY_CONFIGS, Enemy, EnemyType
from game.settings import (
    ENEMY_PLAYER_GAP,
    ENEMY_POOL_SIZE,
    ENEMY_SEPARATION_STRENGTH,
)
from systems.enemy_pool import EnemyPool
from systems.spawn_system import SpawnSystem


class EnemyManager:
    def __init__(self, asset_root: Path | None = None) -> None:
        self.pool = EnemyPool(ENEMY_POOL_SIZE)
        self.spawn_system = SpawnSystem()
        self.asset_root = asset_root or Path(__file__).resolve().parents[1] / "assets"
        self.sprites = self._load_sprites()

    @property
    def active_enemies(self) -> list[Enemy]:
        return [enemy for enemy in self.pool.enemies if enemy.active]

    @property
    def active_count(self) -> int:
        return self.pool.active_count

    def counts(self) -> Counter[EnemyType]:
        return Counter(enemy.enemy_type for enemy in self.pool.enemies if enemy.active)

    def spawn(self, enemy_type: EnemyType, position: pygame.Vector2) -> Enemy | None:
        return self.pool.acquire(enemy_type, position)

    def update(
        self,
        dt: float,
        player_position: pygame.Vector2,
        player_radius: float,
        arena: pygame.Rect,
        spawn_enabled: bool = True,
        projectiles: ProjectilePool | None = None,
        player_alive: bool = True,
    ) -> int:
        if spawn_enabled:
            self.spawn_system.update(dt, player_position, arena, self.active_count, self.spawn)

        active = self.active_enemies
        for enemy in active:
            enemy.update(dt, player_position, arena)
        self._separate(active, dt, arena)
        self._keep_away_from_player(active, player_position, player_radius, arena)

        shots_fired = 0
        if projectiles is not None and player_alive:
            shots_fired = self._update_weapons(dt, player_position, projectiles)
        return shots_fired

    def _update_weapons(
        self,
        dt: float,
        player_position: pygame.Vector2,
        projectiles: ProjectilePool,
    ) -> int:
        shots_fired = 0
        for enemy in self.active_enemies:
            if enemy.weapon_cooldown > 0:
                continue
            distance = enemy.position.distance_to(player_position)
            if distance > enemy.weapon_range or distance <= 0:
                continue
            direction = (player_position - enemy.position).normalize()
            muzzle = enemy.position + direction * (enemy.radius + 8)
            projectile = projectiles.acquire(
                muzzle,
                direction,
                enemy.weapon_projectile_speed,
                enemy.weapon_projectile_damage,
                enemy.weapon_projectile_lifetime,
                enemy.weapon_projectile_radius,
                "ENEMY",
            )
            if projectile is None:
                continue
            enemy.weapon_cooldown = 1.0 / enemy.weapon_fire_rate
            shots_fired += 1
        return shots_fired

    def draw(self, surface: pygame.Surface) -> None:
        for enemy in self.pool.enemies:
            if enemy.active:
                enemy.draw(surface, self.sprites.get(enemy.enemy_type))

    def reset(self) -> None:
        self.pool.reset()
        self.spawn_system.reset()

    def _separate(self, active: list[Enemy], dt: float, arena: pygame.Rect) -> None:
        for index, first in enumerate(active):
            for second in active[index + 1 :]:
                delta = second.position - first.position
                minimum = first.radius + second.radius + 4.0
                distance_squared = delta.length_squared()
                if distance_squared >= minimum * minimum:
                    continue
                if distance_squared == 0:
                    normal = pygame.Vector2(1, 0).rotate((first.pool_index * 47 + second.pool_index * 19) % 360)
                    distance = 0.0
                else:
                    distance = distance_squared**0.5
                    normal = delta / distance
                correction = normal * min((minimum - distance) * 0.5, ENEMY_SEPARATION_STRENGTH * dt)
                first.position -= correction
                second.position += correction
                self._clamp(first, arena)
                self._clamp(second, arena)

    @staticmethod
    def _keep_away_from_player(
        active: list[Enemy],
        player_position: pygame.Vector2,
        player_radius: float,
        arena: pygame.Rect,
    ) -> None:
        for enemy in active:
            delta = enemy.position - player_position
            minimum = enemy.radius + player_radius + ENEMY_PLAYER_GAP
            if delta.length_squared() >= minimum * minimum:
                continue
            normal = delta.normalize() if delta.length_squared() else pygame.Vector2(0, 1)
            enemy.position = player_position + normal * minimum
            EnemyManager._clamp(enemy, arena)

    @staticmethod
    def _clamp(enemy: Enemy, arena: pygame.Rect) -> None:
        enemy.position.x = max(arena.left + enemy.radius, min(arena.right - enemy.radius, enemy.position.x))
        enemy.position.y = max(arena.top + enemy.radius, min(arena.bottom - enemy.radius, enemy.position.y))

    def _load_sprites(self) -> dict[EnemyType, pygame.Surface]:
        sprites: dict[EnemyType, pygame.Surface] = {}
        for enemy_type in EnemyType:
            slug = enemy_type.name.lower()
            candidates = (
                self.asset_root / "tanks" / "enemies" / f"{slug}.png",
                self.asset_root / "tanks" / "enemies" / slug / f"{slug}.png",
            )
            path = next((candidate for candidate in candidates if candidate.is_file()), None)
            if path is None:
                continue
            try:
                source = pygame.image.load(str(path))
                diameter = ENEMY_CONFIGS[enemy_type].radius * 3
                sprites[enemy_type] = pygame.transform.smoothscale(source, (diameter, diameter))
            except (pygame.error, OSError):
                continue
        return sprites
