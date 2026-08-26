"""Headless Stage 3 enemy, collision, damage, and reset acceptance checks."""

import os
from pathlib import Path
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from entities.enemy import ENEMY_CONFIGS, EnemyType
from entities.player import Player
from game.constants import GameState
from game.game import Game
from systems.collision_system import CollisionSystem
from systems.enemy_manager import EnemyManager
from systems.enemy_pool import EnemyPool
from systems.projectile_pool import ProjectilePool


def run_checks() -> None:
    pygame.init()

    # 1-3: pool acquisition, clean reset, and distinct type configuration.
    pool = EnemyPool(3)
    scout = pool.acquire(EnemyType.SCOUT, pygame.Vector2(100, 100))
    assert scout is not None and scout.active
    scout.take_damage(7)
    scout.deactivate()
    reused = pool.acquire(EnemyType.SCOUT, pygame.Vector2(120, 100))
    assert reused is scout
    assert reused.hp == reused.max_hp == ENEMY_CONFIGS[EnemyType.SCOUT].max_hp
    assert len({ENEMY_CONFIGS[kind].max_hp for kind in EnemyType}) == 3
    assert len({ENEMY_CONFIGS[kind].speed for kind in EnemyType}) == 3
    assert len({ENEMY_CONFIGS[kind].radius for kind in EnemyType}) == 3

    # 4: a Scout advances toward the player using delta time.
    start = reused.position.copy()
    reused.update(0.1, pygame.Vector2(300, 100), pygame.Rect(0, 0, 500, 500))
    assert reused.position.x > start.x

    # 5-8: player projectile collision, recycle, damage, and death.
    collision_pool = EnemyPool(1)
    target = collision_pool.acquire(EnemyType.SCOUT, pygame.Vector2(200, 200))
    assert target is not None
    projectiles = ProjectilePool(2)
    projectile = projectiles.acquire(
        target.position,
        pygame.Vector2(1, 0),
        speed=0,
        damage=10,
        lifetime=1,
        radius=5,
        owner="PLAYER",
    )
    assert projectile is not None
    collisions = CollisionSystem()
    events = collisions.resolve_player_projectiles(projectiles.projectiles, collision_pool.enemies)
    assert len(events) == 1 and collisions.checks_last_frame == 1
    assert not projectile.active
    assert target.hp == 10
    lethal = projectiles.acquire(target.position, pygame.Vector2(1, 0), 0, 10, 1, 5, "PLAYER")
    assert lethal is not None
    death_events = collisions.resolve_player_projectiles(projectiles.projectiles, collision_pool.enemies)
    assert len(death_events) == 1 and death_events[0].killed
    assert target.hp == 0 and not target.active

    # 9-11: the integrated pipeline awards score/kills and reuses the enemy slot.
    arena = pygame.Rect(40, 80, 800, 500)
    player = Player(arena.center)
    game = Game()
    game.start_mission()
    game.combat.enemies.spawn_system.cooldown = 999.0
    victim = game.combat.enemies.spawn(EnemyType.SCOUT, game.player.position + pygame.Vector2(120, 0))
    assert victim is not None
    victim.hp = 10
    shot = game.combat.projectiles.acquire(victim.position, pygame.Vector2(1, 0), 0, 10, 1, 5, "PLAYER")
    assert shot is not None
    game.combat.update(0.0, False, game.player)
    assert game.combat.score.score == ENEMY_CONFIGS[EnemyType.SCOUT].score
    assert game.combat.score.kills == 1
    recycled = game.combat.enemies.spawn(EnemyType.HEAVY, pygame.Vector2(game.arena.left + 50, game.arena.top + 50))
    assert recycled is victim and recycled.hp == ENEMY_CONFIGS[EnemyType.HEAVY].max_hp

    # 12-13: PAUSED freezes enemy motion and the spawn timer.
    game.state.change(GameState.PAUSED)
    paused_position = recycled.position.copy()
    paused_spawn_cooldown = game.combat.enemies.spawn_system.cooldown
    game.update(0.5)
    assert recycled.position == paused_position
    assert game.combat.enemies.spawn_system.cooldown == paused_spawn_cooldown

    # 14-16: a new mission clears enemies, score, and kills.
    game.start_mission()
    assert game.combat.enemies.active_count == 0
    assert game.combat.score.score == 0
    assert game.combat.score.kills == 0

    # 17: missing optional art is a supported procedural-rendering path.
    with tempfile.TemporaryDirectory() as empty_assets:
        manager = EnemyManager(Path(empty_assets))
        assert manager.sprites == {}
        fallback_enemy = manager.spawn(EnemyType.STRIKER, pygame.Vector2(100, 100))
        assert fallback_enemy is not None
        fallback_enemy.draw(pygame.Surface((220, 220), pygame.SRCALPHA), None)

    # Additional safety: edge spawning respects the configured player-safe distance.
    manager = EnemyManager(Path("missing-assets"))
    manager.spawn_system.cooldown = 0.0
    spawned = manager.spawn_system.update(0.0, pygame.Vector2(arena.center), arena, 0, manager.spawn)
    assert spawned is not None
    assert spawned.position.distance_to(pygame.Vector2(arena.center)) >= 260.0

    game.render()
    game.shutdown()
    pygame.quit()


if __name__ == "__main__":
    run_checks()
    print("STAGE 3 ENEMY COMBAT TESTS: PASS")
