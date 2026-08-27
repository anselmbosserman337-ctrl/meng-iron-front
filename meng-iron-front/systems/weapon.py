"""Configurable fire-rate-limited weapon with upgrade-aware firing."""

import math

import pygame

from game.settings import PLAYER_FIRE_RATE_CAP, PLAYER_PROJECTILE_SPEED_CAP_MULT, UPGRADE_DOUBLE_SHOT_SPREAD
from systems.projectile_pool import ProjectilePool


class Weapon:
    def __init__(
        self,
        fire_rate: float,
        projectile_speed: float,
        projectile_damage: float,
        muzzle_offset: float,
        projectile_lifetime: float,
        projectile_radius: int,
    ) -> None:
        self.base_fire_rate = fire_rate
        self.base_projectile_speed = projectile_speed
        self.base_projectile_damage = projectile_damage
        self.muzzle_offset = muzzle_offset
        self.projectile_lifetime = projectile_lifetime
        self.projectile_radius = projectile_radius
        self.weapon_enabled = True
        self.cooldown = 0.0
        self.loadout = None  # set externally to a ProgressionSystem.Loadout

    def update(self, dt: float) -> None:
        self.cooldown = max(0.0, self.cooldown - dt)

    @property
    def effective_fire_rate(self) -> float:
        if self.loadout is None:
            return self.base_fire_rate
        return min(self.base_fire_rate * self.loadout.fire_rate_mult, PLAYER_FIRE_RATE_CAP)

    @property
    def effective_damage(self) -> float:
        if self.loadout is None:
            return self.base_projectile_damage
        return self.base_projectile_damage * self.loadout.damage_mult

    @property
    def effective_speed(self) -> float:
        if self.loadout is None:
            return self.base_projectile_speed
        return self.base_projectile_speed * self.loadout.projectile_speed_mult

    def try_fire(
        self,
        trigger_active: bool,
        muzzle_position: pygame.Vector2,
        direction: pygame.Vector2,
        pool: ProjectilePool,
        owner: str = "PLAYER",
    ) -> bool:
        if not trigger_active or not self.weapon_enabled or self.cooldown > 0:
            return False
        if direction.length_squared() == 0:
            return False
        shots = self.loadout.shot_count if self.loadout is not None else 1
        spread = self.loadout.shot_spread if self.loadout is not None else 0.0
        base_angle = math.degrees(math.atan2(direction.y, direction.x))
        for index in range(shots):
            offset = spread * (index - (shots - 1) / 2.0)
            shot_direction = pygame.Vector2(1, 0).rotate(base_angle + offset)
            projectile = pool.acquire(
                muzzle_position,
                shot_direction,
                self.effective_speed,
                self.effective_damage,
                self.projectile_lifetime,
                self.projectile_radius,
                owner,
            )
            if projectile is None:
                return False
        self.cooldown = 1.0 / self.effective_fire_rate
        return True

    def reset(self) -> None:
        self.cooldown = 0.0
        self.weapon_enabled = True
