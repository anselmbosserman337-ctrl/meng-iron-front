"""Headless Stage 4 player health and enemy offense acceptance checks."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from entities.enemy import ENEMY_CONFIGS, EnemyType
from entities.player import Player
from entities.projectile import Projectile
from game.constants import GameState
from game.game import Game
from game.settings import PLAYER_MAX_HP
from systems.collision_system import CollisionSystem
from systems.enemy_pool import EnemyPool
from systems.projectile_pool import ProjectilePool


def run_checks() -> None:
    pygame.init()

    # 1: Player health initializes at full.
    player = Player((100, 100))
    assert player.max_hp == PLAYER_MAX_HP
    assert player.hp == PLAYER_MAX_HP
    assert player.alive
    assert player.invulnerability_timer == 0.0

    # 2: take_damage reduces hp and opens the invulnerability window.
    assert player.take_damage(30) is True
    assert player.hp == PLAYER_MAX_HP - 30
    assert player.invulnerability_timer > 0

    # 3: Invulnerability blocks follow-up damage on the same frame.
    assert player.take_damage(20) is False
    assert player.hp == PLAYER_MAX_HP - 30

    # 4: Once invulnerability clears, damage applies again.
    player.invulnerability_timer = 0.0
    assert player.take_damage(20) is True
    assert player.hp == PLAYER_MAX_HP - 50

    # 5: Enemies generate faction-tagged projectiles when the player is in range.
    game = Game()
    game.start_mission()
    game.combat.enemies.spawn_system.cooldown = 9999.0
    scout = game.combat.enemies.spawn(EnemyType.SCOUT, game.player.position + pygame.Vector2(120, 0))
    assert scout is not None
    scout.weapon_cooldown = 0.0
    for _ in range(3):
        game.combat.update(1 / 60, False, game.player)
    enemy_projectiles = [p for p in game.combat.projectiles.projectiles if p.active and p.owner == "ENEMY"]
    assert len(enemy_projectiles) >= 1

    # 6: Enemy projectile carries the ENEMY faction.
    pooled = game.combat.projectiles.acquire(game.player.position, pygame.Vector2(1, 0), 300, 5, 1.5, 5, "ENEMY")
    assert pooled is not None and pooled.owner == "ENEMY"

    # 7-8: Enemy projectile hits the player, is recycled, and deals damage.
    target = Player((200, 200))
    projectile = Projectile()
    projectile.reset(target.position, pygame.Vector2(0, 0), 0, 10, 1, 5, "ENEMY")
    collisions = CollisionSystem()
    hit_events = collisions.resolve_enemy_projectiles([projectile], target)
    assert len(hit_events) == 1
    assert target.hp == PLAYER_MAX_HP - 10
    assert not projectile.active

    # 9: The three enemy types use distinct weapon configurations.
    configs = ENEMY_CONFIGS
    assert len({configs[k].weapon_fire_rate for k in EnemyType}) == 3
    assert len({configs[k].weapon_projectile_damage for k in EnemyType}) == 3
    assert len({configs[k].weapon_range for k in EnemyType}) == 3
    assert len({configs[k].contact_damage for k in EnemyType}) == 3

    # 10: Enemy weapon cooldown gates firing.
    game2 = Game()
    game2.start_mission()
    game2.combat.enemies.spawn_system.cooldown = 9999.0
    striker = game2.combat.enemies.spawn(EnemyType.STRIKER, game2.player.position + pygame.Vector2(150, 0))
    striker.weapon_cooldown = 0.0
    shots_before = game2.combat.enemy_shots_fired
    game2.combat.update(1 / 60, False, game2.player)
    assert game2.combat.enemy_shots_fired == shots_before + 1
    assert striker.weapon_cooldown > 0

    # 11-12: Contact damage applies once, then is blocked by invulnerability.
    contact_player = Player((0, 0))
    pool = EnemyPool(1)
    heavy = pool.acquire(EnemyType.HEAVY, pygame.Vector2(0, 0))
    assert heavy is not None
    contact = CollisionSystem()
    events = contact.resolve_contact_damage([heavy], contact_player)
    assert len(events) == 1 and events[0].applied
    assert contact_player.hp == PLAYER_MAX_HP - configs[EnemyType.HEAVY].contact_damage
    hp_after_first = contact_player.hp
    contact.resolve_contact_damage([heavy], contact_player)
    assert contact_player.hp == hp_after_first

    # 13: Player death triggers when hp is depleted.
    dying = Player((0, 0))
    dying.invulnerability_timer = 0.0
    dying.hp = 5
    assert dying.take_damage(50) is True
    assert not dying.alive
    assert dying.hp == 0

    # 14: Death transitions to GAME_OVER after the short delay.
    death_game = Game()
    death_game.start_mission()
    death_game.player.invulnerability_timer = 0.0
    death_game.player.hp = 0.0001
    death_game.player.take_damage(10)
    assert not death_game.player.alive
    frames = 0
    while death_game.state.current is not GameState.GAME_OVER and frames < 200:
        death_game.update(1 / 60)
        frames += 1
    assert death_game.state.current is GameState.GAME_OVER

    # 15: Retry restores full health and returns to PLAYING.
    assert death_game.state.current is GameState.GAME_OVER
    death_game.start_mission()
    assert death_game.player.hp == PLAYER_MAX_HP
    assert death_game.player.alive
    assert death_game.state.current is GameState.PLAYING

    # 16-18: Retry clears enemy projectiles, enemies, score, and kills.
    death_game.combat.enemies.spawn(EnemyType.SCOUT, death_game.player.position + pygame.Vector2(100, 0))
    death_game.combat.projectiles.acquire(death_game.player.position, pygame.Vector2(1, 0), 100, 5, 1, 5, "ENEMY")
    assert death_game.combat.enemies.active_count >= 1
    assert any(p.active and p.owner == "ENEMY" for p in death_game.combat.projectiles.projectiles)
    death_game.start_mission()
    assert death_game.combat.enemies.active_count == 0
    assert not any(p.active and p.owner == "ENEMY" for p in death_game.combat.projectiles.projectiles)
    assert death_game.combat.score.score == 0 and death_game.combat.score.kills == 0

    # 19: Pause freezes enemy projectiles.
    pause_game = Game()
    pause_game.start_mission()
    frozen = pause_game.combat.projectiles.acquire(
        pause_game.player.position + pygame.Vector2(200, 0),
        pygame.Vector2(-1, 0),
        300,
        5,
        2,
        5,
        "ENEMY",
    )
    assert frozen.active
    position_before = frozen.position.copy()
    pause_game.state.change(GameState.PAUSED)
    pause_game.update(0.5)
    assert frozen.position == position_before

    # 20: Pause freezes the enemy weapon cooldown.
    cooldown_game = Game()
    cooldown_game.start_mission()
    cooldown_game.combat.enemies.spawn_system.cooldown = 9999.0
    heavy_enemy = cooldown_game.combat.enemies.spawn(EnemyType.HEAVY, cooldown_game.player.position + pygame.Vector2(200, 0))
    heavy_enemy.weapon_cooldown = 0.3
    cooldown_game.state.change(GameState.PAUSED)
    cooldown_game.update(0.5)
    assert heavy_enemy.weapon_cooldown == 0.3

    death_game.shutdown()
    pygame.quit()


if __name__ == "__main__":
    run_checks()
    print("STAGE 4 TESTS: PASS")
