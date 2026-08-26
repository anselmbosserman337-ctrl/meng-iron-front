"""Stage 2 player-combat coordinator."""

import pygame

from effects.muzzle_flash import MuzzleFlashPool
from entities.player import Player
from game.settings import (
    FIRE_SHAKE_DURATION,
    FIRE_SHAKE_STRENGTH,
    MUZZLE_FLASH_DURATION,
    MUZZLE_FLASH_POOL_SIZE,
    PLAYER_MUZZLE_OFFSET,
    PLAYER_PROJECTILE_DAMAGE,
    PLAYER_PROJECTILE_LIFETIME,
    PLAYER_PROJECTILE_RADIUS,
    PLAYER_PROJECTILE_SPEED,
    PLAYER_WEAPON_FIRE_RATE,
    PROJECTILE_POOL_SIZE,
)
from systems.camera import Camera
from systems.projectile_pool import ProjectilePool
from systems.weapon import Weapon


class CombatSystem:
    def __init__(self, projectile_bounds: pygame.Rect) -> None:
        self.projectile_bounds = projectile_bounds.copy()
        self.projectiles = ProjectilePool(PROJECTILE_POOL_SIZE)
        self.weapon = Weapon(
            PLAYER_WEAPON_FIRE_RATE,
            PLAYER_PROJECTILE_SPEED,
            PLAYER_PROJECTILE_DAMAGE,
            PLAYER_MUZZLE_OFFSET,
            PLAYER_PROJECTILE_LIFETIME,
            PLAYER_PROJECTILE_RADIUS,
        )
        self.muzzle_flashes = MuzzleFlashPool(MUZZLE_FLASH_POOL_SIZE)
        self.camera = Camera()

    def update(self, dt: float, trigger_active: bool, player: Player) -> bool:
        self.weapon.update(dt)
        muzzle_position = player.muzzle_position()
        turret_direction = player.turret_direction()
        fired = self.weapon.try_fire(
            trigger_active,
            muzzle_position,
            turret_direction,
            self.projectiles,
        )
        if fired:
            player.apply_recoil()
            self.muzzle_flashes.spawn(muzzle_position, turret_direction, MUZZLE_FLASH_DURATION)
            self.camera.add_shake(FIRE_SHAKE_STRENGTH, FIRE_SHAKE_DURATION)
        self.projectiles.update(dt, self.projectile_bounds)
        self.muzzle_flashes.update(dt)
        self.camera.update(dt)
        return fired

    def draw(self, surface: pygame.Surface) -> None:
        self.projectiles.draw(surface)
        self.muzzle_flashes.draw(surface)

    def reset(self) -> None:
        self.weapon.reset()
        self.projectiles.reset()
        self.muzzle_flashes.reset()
        self.camera.reset()
