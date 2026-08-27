"""Stage 6 verification: Paper Garden complete first level.

Run with:  python -m tests.test_stage6
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

pygame.init()

import sys

from entities.boss import BossEnemy
from entities.enemy import EnemyType
from entities.player import Player
from game.constants import GameState
from game.game import Game
from game.settings import (
    BOSS_ATTACK_INTERVAL,
    BOSS_HEAVY_RADIUS,
    BOSS_HP,
    BOSS_PHASE2_INTERVAL_MULT,
    BOSS_RADIUS,
    PROJECTILE_POOL_SIZE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from systems.collision_system import CollisionSystem
from systems.level_manager import LevelManager, LevelState, PAPER_GARDEN_WAVES
from systems.progression import ProgressionSystem, UpgradeType
from systems.projectile_pool import ProjectilePool
from systems.weapon import Weapon


def fresh_game() -> Game:
    return Game()


def kill_all_enemies(g: Game) -> None:
    for enemy in g.combat.enemies.pool.enemies:
        if enemy.active:
            enemy.take_damage(1e9)


def run_playthrough(g: Game, max_frames: int = 9000) -> int:
    """Fast-forward the whole level by removing enemies/boss each frame."""
    frames = 0
    while frames < max_frames and g.state.current is not GameState.MISSION_COMPLETE:
        kill_all_enemies(g)
        boss = g.combat.boss
        if boss is not None and boss.active and boss.state == "ACTIVE":
            boss.take_damage(1e9)
        if g.state.current == GameState.UPGRADE_SELECT:
            g._apply_upgrade(g.upgrade_menu.options[0].upgrade_type)
        g.update(1 / 60)
        frames += 1
    return frames


# 1. Paper Garden Level initialization -----------------------------------------
def test_paper_garden_level_init():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    assert lm.state is LevelState.INTRO
    assert len(lm.waves) == 3


# 2. From INTRO enter Wave 1 ---------------------------------------------------
def test_intro_to_wave_one():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    assert lm.state is LevelState.INTRO
    lm.skip()
    assert lm.state is LevelState.WAVE_ACTIVE
    assert lm.current_wave_index == 0


# 3. Wave 1 config correct -----------------------------------------------------
def test_wave_one_config():
    cfg = PAPER_GARDEN_WAVES[0]
    assert cfg.composition == {EnemyType.SCOUT: 8, EnemyType.STRIKER: 2}
    assert cfg.max_active == 8
    assert cfg.spawn_interval == 1.1


# 4. Wave enemies spawn per config (no overflow) ------------------------------
def test_wave_one_spawns_per_config():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    peak_active = 0
    for _ in range(4000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        peak_active = max(peak_active, g.combat.enemies.active_count)
        if lm.state is not LevelState.WAVE_ACTIVE:
            break
    assert lm.total_enemies_spawned == 10
    assert peak_active <= PAPER_GARDEN_WAVES[0].max_active


# 5. Wave does not infinitely spawn -------------------------------------------
def test_wave_not_infinite():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(4000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is not LevelState.WAVE_ACTIVE:
            break
    # Spawned exactly the configured total, never more.
    assert lm.total_enemies_spawned == 10


# 6. Wave complete condition --------------------------------------------------
def test_wave_complete_condition():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(4000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is not LevelState.WAVE_ACTIVE:
            break
    assert lm.state is LevelState.WAVE_CLEAR


# 7. Wave 1 -> Wave 2 ---------------------------------------------------------
def test_wave_one_to_wave_two():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(6000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.current_wave_index == 1 and lm.state is LevelState.WAVE_ACTIVE:
            break
    assert lm.current_wave_index == 1


# 8. Wave 2 -> Wave 3 ---------------------------------------------------------
def test_wave_two_to_wave_three():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(9000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.current_wave_index == 2 and lm.state is LevelState.WAVE_ACTIVE:
            break
    assert lm.current_wave_index == 2


# 9. Wave 3 -> Boss Warning ---------------------------------------------------
def test_wave_three_to_boss_warning():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(12000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is LevelState.BOSS_WARNING:
            break
    assert lm.state is LevelState.BOSS_WARNING


# 10. Boss correctly spawned -------------------------------------------------
def test_boss_spawned():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(14000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is LevelState.BOSS_ACTIVE:
            break
    assert g.combat.boss is not None
    assert isinstance(g.combat.boss, BossEnemy)


# 11. Boss HP / radius correct ------------------------------------------------
def test_boss_hp_and_radius():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(14000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is LevelState.BOSS_ACTIVE:
            break
    assert g.combat.boss.hp == BOSS_HP
    assert g.combat.boss.radius == BOSS_RADIUS


# 12. Boss HP bar state -------------------------------------------------------
def test_boss_hp_bar_state():
    g = fresh_game()
    lm = LevelManager(g.combat, g.arena)
    lm.start()
    lm.skip()
    for _ in range(16000):
        kill_all_enemies(g)
        lm.update(1 / 60, g.player)
        if lm.state is LevelState.BOSS_ACTIVE and g.combat.boss.state == "ACTIVE":
            break
    assert lm.boss_active
    assert 0.0 < lm.boss_hp_ratio <= 1.0


# 13. Boss Triple Shot --------------------------------------------------------
def test_boss_triple_shot():
    pool = ProjectilePool(PROJECTILE_POOL_SIZE)
    boss = BossEnemy()
    boss.spawn(pygame.Rect(0, 0, 1280, 720))
    boss.state = "ACTIVE"
    boss.pattern_index = 0
    boss.action_timer = 0.0
    player = pygame.Vector2(640, 600)
    boss.update(1 / 60, player, pygame.Rect(0, 0, 1280, 720), pool)
    count = sum(1 for p in pool.projectiles if p.active and p.owner == "ENEMY")
    assert count == 3


# 14. Boss Star Burst ---------------------------------------------------------
def test_boss_star_burst():
    pool = ProjectilePool(PROJECTILE_POOL_SIZE)
    boss = BossEnemy()
    boss.spawn(pygame.Rect(0, 0, 1280, 720))
    boss.state = "ACTIVE"
    boss.pattern_index = 2
    boss.action_timer = 0.0
    player = pygame.Vector2(640, 600)
    boss.update(1 / 60, player, pygame.Rect(0, 0, 1280, 720), pool)
    count = sum(1 for p in pool.projectiles if p.active and p.owner == "ENEMY")
    assert count == 8


# 15. Boss Heavy Shot (windup then fire) --------------------------------------
def test_boss_heavy_shot():
    pool = ProjectilePool(PROJECTILE_POOL_SIZE)
    boss = BossEnemy()
    boss.spawn(pygame.Rect(0, 0, 1280, 720))
    boss.state = "ACTIVE"
    boss.pattern_index = 4
    boss.action_timer = 0.0
    boss.charging = False
    player = pygame.Vector2(640, 600)
    arena = pygame.Rect(0, 0, 1280, 720)
    boss.update(1 / 60, player, arena, pool)
    assert boss.charging  # windup started
    steps = 0
    while boss.charging and steps < 240:
        boss.update(1 / 60, player, arena, pool)
        steps += 1
    heavies = [p for p in pool.projectiles if p.active and p.owner == "ENEMY" and p.radius == BOSS_HEAVY_RADIUS]
    assert len(heavies) >= 1


# 16. Boss Phase 2 ------------------------------------------------------------
def test_boss_phase_two():
    boss = BossEnemy()
    boss.spawn(pygame.Rect(0, 0, 1280, 720))
    boss.state = "ACTIVE"
    boss.hp = boss.max_hp * 0.4
    assert boss.in_phase2
    boss.pattern_index = 0
    boss.action_timer = 100.0
    boss._advance_pattern()
    expected = BOSS_ATTACK_INTERVAL * BOSS_PHASE2_INTERVAL_MULT
    assert abs(boss.action_timer - expected) < 1e-6


# 17. Boss Death --------------------------------------------------------------
def test_boss_death():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.combat.spawn_boss(g.arena)
    boss = g.combat.boss
    boss.state = "ACTIVE"
    boss.hp = 5.0
    # Mirror the real flow: the level machine is in BOSS_ACTIVE when the boss
    # is spawned (see LevelManager._enter_boss).
    g.level_manager.state = LevelState.BOSS_ACTIVE
    proj = g.combat.projectiles.acquire(boss.position, pygame.Vector2(1, 0), 200.0, 50.0, 1.0, 6, "PLAYER")
    assert proj is not None
    g.combat._resolve_boss_collisions(1 / 60, g.player)
    assert boss.state == "DEAD"
    assert any(e.active for e in g.combat.feedback.explosions)
    g.level_manager.update(1 / 60, g.player)
    assert g.level_manager.boss_death_timer > 0


# 18. Boss death stops new enemy spawns ---------------------------------------
def test_boss_death_stops_spawns():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.combat.spawn_boss(g.arena)
    boss = g.combat.boss
    boss.state = "ACTIVE"
    boss.hp = 1.0
    proj = g.combat.projectiles.acquire(boss.position, pygame.Vector2(1, 0), 200.0, 50.0, 1.0, 6, "PLAYER")
    g.combat._resolve_boss_collisions(1 / 60, g.player)
    before = g.combat.enemies.active_count
    for _ in range(120):
        g.combat.enemies.update(1 / 60, g.player.position, g.player.radius, g.arena, False, g.combat.projectiles, g.player.alive)
    after = g.combat.enemies.active_count
    assert after == before == 0


# 19. Mission Complete reached ------------------------------------------------
def test_mission_complete_reached():
    g = fresh_game()
    g.start_mission()
    frames = run_playthrough(g)
    assert g.state.current is GameState.MISSION_COMPLETE
    assert frames < 9000


# 20. Mission stats correct ---------------------------------------------------
def test_mission_stats():
    g = fresh_game()
    g.start_mission()
    run_playthrough(g)
    assert isinstance(g.final_score, int)
    assert isinstance(g.final_kills, int)
    assert g.final_level >= 1
    assert g.level_time > 0
    assert g.final_upgrades == g.upgrades_collected


# 21. Level Timer -------------------------------------------------------------
def test_level_timer_counts():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    t0 = g.level_time
    for _ in range(60):
        g.update(1 / 60)
    assert g.level_time > t0


# 22. Pause freezes Level Timer -----------------------------------------------
def test_pause_freezes_timer():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.update(1 / 60)
    g.state.change(GameState.PAUSED)
    t = g.level_time
    for _ in range(60):
        g.update(1 / 60)
    assert g.level_time == t


# 23. Upgrade Select freezes wave ---------------------------------------------
def test_upgrade_select_freezes_wave():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    idx_before = g.level_manager.current_wave_index
    g.combat.progression.add_xp(g.combat.progression.xp_to_next + 1)
    g.update(1 / 60)
    assert g.state.current is GameState.UPGRADE_SELECT
    assert g.level_manager.state is LevelState.WAVE_ACTIVE
    assert g.level_manager.current_wave_index == idx_before


# 24. Upgrade Select restores original wave -----------------------------------
def test_upgrade_select_restores_wave():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    idx_before = g.level_manager.current_wave_index
    g.combat.progression.add_xp(g.combat.progression.xp_to_next + 1)
    g.update(1 / 60)
    g._apply_upgrade(g.upgrade_menu.options[0].upgrade_type)
    assert g.state.current is GameState.PLAYING
    assert g.level_manager.state is LevelState.WAVE_ACTIVE
    assert g.level_manager.current_wave_index == idx_before


# 25. GAME OVER in a Wave -----------------------------------------------------
def test_game_over_in_wave():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.player.hp = 1.0
    g.player.take_damage(9999)
    for _ in range(180):
        g.update(1 / 60)
        if g.state.current is GameState.GAME_OVER:
            break
    assert g.state.current is GameState.GAME_OVER


# 26. GAME OVER in Boss -------------------------------------------------------
def test_game_over_in_boss():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    frames = 0
    while g.level_manager.state is not LevelState.BOSS_ACTIVE and frames < 16000:
        kill_all_enemies(g)
        g.update(1 / 60)
        frames += 1
    g.player.hp = 1.0
    g.player.take_damage(9999)
    for _ in range(180):
        g.update(1 / 60)
        if g.state.current is GameState.GAME_OVER:
            break
    assert g.state.current is GameState.GAME_OVER


# 27. Retry from Intro --------------------------------------------------------
def test_retry_from_intro():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.update(1 / 60)
    g.start_mission()
    assert g.state.current is GameState.PLAYING
    assert g.level_manager.state is LevelState.INTRO
    assert g.level_time == 0.0
    assert g.combat.boss is None
    assert g.combat.enemies.active_count == 0


# 28. Play Again full reset ---------------------------------------------------
def test_play_again_full_reset():
    g = fresh_game()
    g.start_mission()
    run_playthrough(g)
    assert g.state.current is GameState.MISSION_COMPLETE
    g.start_mission()
    assert g.state.current is GameState.PLAYING
    assert g.level_manager.state is LevelState.INTRO
    assert g.combat.score.score == 0
    assert g.combat.progression.level == 1
    assert g.combat.enemies.active_count == 0
    assert g.combat.boss is None
    assert g.combat.projectiles.active_count == 0
    assert g.player.hp == g.player.max_hp
    assert g.level_time == 0.0


# 29. Main Menu reset ---------------------------------------------------------
def test_main_menu_reset():
    g = fresh_game()
    g.start_mission()
    g.level_manager.skip()
    g.update(1 / 60)
    g.return_to_menu()
    assert g.state.current is GameState.MAIN_MENU
    assert g.level_manager.state is LevelState.INTRO


# 30. No map asset fallback --------------------------------------------------
def test_no_map_asset_fallback():
    g = fresh_game()
    assert g.paper_garden is not None
    assert isinstance(g.paper_garden.surface, pygame.Surface)
    assert g.paper_garden.surface.get_size() == (SCREEN_WIDTH, SCREEN_HEIGHT)


# 31. No boss asset fallback -------------------------------------------------
def test_no_boss_asset_fallback():
    boss = BossEnemy()
    boss.spawn(pygame.Rect(0, 0, 1280, 720))
    surface = pygame.Surface((200, 200))
    boss.draw(surface)  # must render procedurally without any sprite
    assert boss.active


# 32-36. Stage 1-5 regressions ------------------------------------------------
def test_stage1_regression():
    assert GameState.MAIN_MENU is GameState.MAIN_MENU
    g = fresh_game()
    assert g.state.current is GameState.MAIN_MENU


def test_stage2_regression():
    pool = ProjectilePool(16)
    weapon = Weapon(5.5, 940.0, 10.0, 47.0, 1.8, 5)
    fired = weapon.try_fire(True, pygame.Vector2(100, 0), pygame.Vector2(1, 0), pool)
    assert fired


def test_stage3_regression():
    g = fresh_game()
    g.combat.enemies.spawn(EnemyType.SCOUT, pygame.Vector2(300, 300))
    g.combat.projectiles.acquire(pygame.Vector2(300, 300), pygame.Vector2(1, 0), 100.0, 25.0, 1.0, 5, "PLAYER")
    cs = CollisionSystem()
    events = cs.resolve_player_projectiles(g.combat.projectiles.projectiles, g.combat.enemies.pool.enemies)
    assert len(events) == 1 and events[0].killed


def test_stage4_regression():
    p = Player((0, 0))
    p.hp = 5.0
    p.take_damage(9999)
    assert not p.alive


def test_stage5_regression():
    p = Player((0, 0))
    prog = ProgressionSystem(p)
    before = prog.loadout.damage_mult
    prog.choose(UpgradeType.DAMAGE)
    assert prog.loadout.damage_mult > before


# 37. compileall PASS ---------------------------------------------------------
def test_compileall():
    import compileall

    result = compileall.compile_dir("game", quiet=1) and compileall.compile_dir("entities", quiet=1)
    result = result and compileall.compile_dir("systems", quiet=1)
    result = result and compileall.compile_dir("effects", quiet=1)
    result = result and compileall.compile_dir("ui", quiet=1)
    assert result


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-v"]))
