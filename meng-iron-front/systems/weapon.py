"""Configurable fire-rate-limited weapon."""

import pygame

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
        self.fire_rate = fire_rate
        self.projectile_speed = projectile_speed
        self.projectile_damage = projectile_damage
        self.muzzle_offset = muzzle_offset
        self.projectile_lifetime = projectile_lifetime
        self.projectile_radius = projectile_radius
        self.weapon_enabled = True
        self.cooldown = 0.0

    def update(self, dt: float) -> None:
        self.cooldown = max(0.0, self.cooldown - dt)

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
        projectile = pool.acquire(
            muzzle_position,
            direction,
            self.projectile_speed,
            self.projectile_damage,
            self.projectile_lifetime,
            self.projectile_radius,
            owner,
        )
        if projectile is None:
            return False
        self.cooldown = 1.0 / self.fire_rate
        return True

    def reset(self) -> None:
        self.cooldown = 0.0
        self.weapon_enabled = True
