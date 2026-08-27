"""Headless Stage 2 weapon and projectile acceptance checks."""

import os
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.constants import GameState
from game.game import Game
from systems.projectile_pool import ProjectilePool
from systems.weapon import Weapon


def make_weapon() -> Weapon:
    return Weapon(
        fire_rate=5.0,
        projectile_speed=800.0,
        projectile_damage=10.0,
        muzzle_offset=47.0,
        projectile_lifetime=1.0,
        projectile_radius=5,
    )


def run_checks() -> None:
    pygame.init()
    bounds = pygame.Rect(0, 0, 200, 200)
    pool = ProjectilePool(4)
    weapon = make_weapon()
    origin = pygame.Vector2(100, 100)
    direction = pygame.Vector2(0, -1)

    assert weapon.try_fire(True, origin, direction, pool)
    assert pool.active_count == 1
    assert not weapon.try_fire(True, origin, direction, pool)
    weapon.update(0.19)
    assert not weapon.try_fire(True, origin, direction, pool)
    weapon.update(0.02)
    assert weapon.try_fire(True, origin, direction, pool)

    first = pool.projectiles[0]
    assert first.active
    assert first.owner == "PLAYER"
    assert first.velocity == pygame.Vector2(0, -800)

    lifetime_pool = ProjectilePool(1)
    lifetime_projectile = lifetime_pool.acquire(origin, pygame.Vector2(1, 0), 10, 1, 0.05, 3, "PLAYER")
    assert lifetime_projectile is not None and lifetime_projectile.active
    lifetime_pool.update(0.06, bounds)
    assert not lifetime_projectile.active

    boundary_pool = ProjectilePool(1)
    boundary_projectile = boundary_pool.acquire(pygame.Vector2(195, 100), pygame.Vector2(1, 0), 100, 1, 2, 3, "PLAYER")
    assert boundary_projectile is not None
    boundary_pool.update(0.1, bounds)
    assert not boundary_projectile.active

    game = Game()
    game.start_mission()
    game.level_manager.skip()  # Stage 6 adds an intro freeze; skip it for the weapon check.
    with (
        patch.object(game, "window_to_logical", return_value=(1000.0, game.player.position.y)),
        patch.object(game.input, "movement_vector", return_value=pygame.Vector2()),
        patch.object(game.input, "firing", return_value=True),
    ):
        game.update(1 / 60)
    assert game.combat.projectiles.active_count == 1
    assert game.player.recoil > 0
    assert any(flash.active for flash in game.combat.muzzle_flashes.flashes)
    assert game.combat.camera.offset.length() <= 4.0

    active_projectile = next(projectile for projectile in game.combat.projectiles.projectiles if projectile.active)
    paused_position = active_projectile.position.copy()
    paused_lifetime = active_projectile.lifetime
    paused_cooldown = game.combat.weapon.cooldown
    paused_recoil = game.player.recoil
    game.state.change(GameState.PAUSED)
    game.update(0.5)
    assert active_projectile.position == paused_position
    assert active_projectile.lifetime == paused_lifetime
    assert game.combat.weapon.cooldown == paused_cooldown
    assert game.player.recoil == paused_recoil

    game.start_mission()
    assert game.combat.projectiles.active_count == 0
    assert game.combat.weapon.cooldown == 0
    assert game.player.recoil == 0
    assert not any(flash.active for flash in game.combat.muzzle_flashes.flashes)
    assert game.combat.camera.offset == pygame.Vector2()

    game.render()
    game.shutdown()
    pygame.quit()


if __name__ == "__main__":
    run_checks()
    print("STAGE 2 WEAPON TESTS: PASS")
