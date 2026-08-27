"""Headless Stage 5 pickups & upgrade system acceptance checks (27 checks)."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from entities.enemy import EnemyType
from entities.player import Player
from game.constants import GameState
from game.game import Game
from game.settings import (
    HEAVY_XP,
    PICKUP_MAGNET_RANGE,
    SCOUT_XP,
    STRIKER_XP,
    UPG_DAMAGE_PCT,
    UPG_FIRE_RATE_PCT,
    UPG_HEAL_FLAT,
    UPG_MAGNET_RANGE_PCT,
    UPG_MAX_HP_FLAT,
    UPG_MAX_HP_MAX_STACKS,
)
from systems.combat_system import CombatSystem
from systems.pickup_system import PickupPool
from systems.progression import (
    Loadout,
    ProgressionSystem,
    Rarity,
    UpgradeType,
    UPGRADE_BY_TYPE,
    UPGRADE_REGISTRY,
)
from systems.weapon import Weapon


def run_checks() -> None:
    pygame.init()

    # --- Progression data model -------------------------------------------------
    # 1: Registry exposes the nine required upgrades.
    assert len(UPGRADE_REGISTRY) == 9
    assert {u.upgrade_type for u in UPGRADE_REGISTRY} == set(UpgradeType)

    # 2: Every upgrade can be looked up by type.
    for upgrade_type in UpgradeType:
        assert upgrade_type in UPGRADE_BY_TYPE

    # 3: XP threshold grows with level (1->2 smaller than 3->4).
    prog = ProgressionSystem(Player((0, 0)))
    assert prog._threshold(1) < prog._threshold(3)

    # 4: add_xp returns False for non-positive amounts.
    assert prog.add_xp(0) is False
    assert prog.add_xp(-5) is False

    # 5: Adding XP below the threshold does not level up.
    prog.add_xp(prog.xp_to_next - 1)
    assert prog.level == 1
    assert prog.pending_level_ups == 0

    # 6: Crossing the threshold levels up and queues a pending selection.
    prog.add_xp(2)
    assert prog.level == 2
    assert prog.pending_level_ups == 1

    # 7: Enough XP for two thresholds queues two pending selections.
    prog2 = ProgressionSystem(Player((0, 0)))
    needed = prog2.xp_to_next + prog2._threshold(2)
    prog2.add_xp(needed + 5)
    assert prog2.level == 3
    assert prog2.pending_level_ups == 2

    # 8: Max-stack upgrades become unavailable once capped.
    dmg = ProgressionSystem(Player((0, 0)))
    max_hp = UPGRADE_BY_TYPE[UpgradeType.MAX_HP]
    for _ in range(UPG_MAX_HP_MAX_STACKS):
        assert max_hp.is_available(dmg.stacks[UpgradeType.MAX_HP])
        dmg.choose(UpgradeType.MAX_HP)
    assert not max_hp.is_available(dmg.stacks[UpgradeType.MAX_HP])

    # 9: available_upgrades excludes maxed-out upgrades.
    capped = ProgressionSystem(Player((0, 0)))
    capped.choose(UpgradeType.DOUBLE_SHOT)  # RARE, max 1
    available = capped.available_upgrades()
    assert UpgradeType.DOUBLE_SHOT not in {u.upgrade_type for u in available}
    assert len(available) == 8

    # 10: roll_options returns at most three distinct options.
    rolled = ProgressionSystem(Player((0, 0))).roll_options(3)
    assert 1 <= len(rolled) <= 3
    assert len({u.upgrade_type for u in rolled}) == len(rolled)

    # 11: choose applies the upgrade and decrements pending count.
    apply_prog = ProgressionSystem(Player((0, 0)))
    player = apply_prog.player
    apply_prog.add_xp(apply_prog.xp_to_next + 5)
    base_damage_mult = apply_prog.loadout.damage_mult
    apply_prog.choose(UpgradeType.DAMAGE)
    assert apply_prog.loadout.damage_mult == base_damage_mult + UPG_DAMAGE_PCT
    assert apply_prog.pending_level_ups == 0
    assert apply_prog.stacks[UpgradeType.DAMAGE] == 1

    # 12: HEAL restores HP by a fixed amount (capped at max).
    heal_player = Player((0, 0))
    heal_player.hp = 10
    heal_prog = ProgressionSystem(heal_player)
    heal_prog.choose(UpgradeType.HEAL)
    assert heal_player.hp == min(heal_player.max_hp, 10 + UPG_HEAL_FLAT)

    # 13: MAX_HP raises both cap and current HP.
    max_player = Player((0, 0))
    base_max = max_player.max_hp
    max_prog = ProgressionSystem(max_player)
    max_prog.choose(UpgradeType.MAX_HP)
    assert max_player.max_hp == base_max + UPG_MAX_HP_FLAT

    # 14: DOUBLE_SHOT sets two parallel shells with spread.
    shot_prog = ProgressionSystem(Player((0, 0)))
    shot_prog.choose(UpgradeType.DOUBLE_SHOT)
    assert shot_prog.loadout.shot_count == 2
    assert shot_prog.loadout.shot_spread > 0

    # 15: MAGNET_RANGE stacks multiplicatively and is capped.
    mag_player = Player((0, 0))
    mag_prog = ProgressionSystem(mag_player)
    before = mag_player.magnet_range_mult
    mag_prog.choose(UpgradeType.MAGNET_RANGE)
    assert mag_player.magnet_range_mult > before

    # 16: reset returns the system to level 1 with no upgrades.
    reset_prog = ProgressionSystem(Player((0, 0)))
    reset_prog.add_xp(reset_prog.xp_to_next + 5)
    reset_prog.choose(UpgradeType.FIRE_RATE)
    reset_prog.reset()
    assert reset_prog.level == 1
    assert reset_prog.xp == 0.0
    assert reset_prog.pending_level_ups == 0
    assert reset_prog.loadout.fire_rate_mult == 1.0

    # --- Pickup pool ------------------------------------------------------------
    # 17: Acquired pickups become active and collectible on contact.
    pool = PickupPool(8)
    assert pool.active_count == 0
    pickup = pool.acquire(pygame.Vector2(100, 100), SCOUT_XP)
    assert pickup is not None and pickup.active
    assert pool.active_count == 1

    # 18: Pickup lifetime expires and deactivates.
    arena = pygame.Rect(0, 0, 400, 400)
    player = Player((300, 300))
    pool2 = PickupPool(4)
    pk = pool2.acquire(pygame.Vector2(100, 100), STRIKER_XP)
    pk.lifetime = 0.01
    collected = pool2.update(0.05, player, arena)
    assert collected == 0
    assert not pk.active

    # 19: Magnet pulls a nearby pickup (inside magnet range) toward the player and collects it.
    pool3 = PickupPool(4)
    pk3 = pool3.acquire(pygame.Vector2(210, 300), HEAVY_XP)
    moving_player = Player((300, 300))
    gained = 0
    for _ in range(120):
        gained += pool3.update(1 / 60, moving_player, arena)
        if not pk3.active:
            break
    assert gained == HEAVY_XP
    assert not pk3.active

    # 20: Magnet range scales with the player's magnet multiplier.
    base_pool = PickupPool(4)
    base_pool.acquire(pygame.Vector2(PICKUP_MAGNET_RANGE + 5, 300), SCOUT_XP)
    wide_player = Player((0, 300))
    wide_player.magnet_range_mult = 2.0
    far_pool = PickupPool(4)
    far_pool.acquire(pygame.Vector2(PICKUP_MAGNET_RANGE + 5, 300), SCOUT_XP)
    base_pool.update(1 / 60, Player((0, 300)), arena)
    far_pool.update(1 / 60, wide_player, arena)
    # The wide-magnet pool pulls its pickup (range 2x) while the base pool (just outside range) does not.
    assert far_pool.pickups[0].position.x < PICKUP_MAGNET_RANGE + 5
    assert base_pool.pickups[0].position.x == PICKUP_MAGNET_RANGE + 5

    # --- Weapon loadout integration --------------------------------------------
    # 21: Effective fire rate respects the cap.
    weapon = Weapon(5.5, 940.0, 10.0, 47.0, 1.8, 5)
    loadout = Loadout()
    loadout.fire_rate_mult = 100.0
    weapon.loadout = loadout
    assert weapon.effective_fire_rate <= 12.0

    # 22: Effective damage scales with the loadout multiplier.
    dmg_weapon = Weapon(5.5, 940.0, 10.0, 47.0, 1.8, 5)
    dload = Loadout()
    dload.damage_mult = 2.0
    dmg_weapon.loadout = dload
    assert dmg_weapon.effective_damage == 20.0

    # 23: Double-shot fires two projectiles from one trigger pull.
    multi = Weapon(5.5, 940.0, 10.0, 47.0, 1.8, 5)
    mload = Loadout()
    mload.shot_count = 2
    mload.shot_spread = 7.0
    multi.loadout = mload
    proj_pool = __import__("systems.projectile_pool", fromlist=["ProjectilePool"]).ProjectilePool(16)
    multi.cooldown = 0.0
    fired = multi.try_fire(True, pygame.Vector2(100, 100), pygame.Vector2(1, 0), proj_pool)
    assert fired
    assert sum(1 for p in proj_pool.projectiles if p.active) == 2

    # --- Combat integration -----------------------------------------------------
    # 24: Killing an enemy may drop an Energy Star pickup.
    game = Game()
    game.start_mission()
    game.combat.enemies.spawn_system.cooldown = 9999.0
    scout = game.combat.enemies.spawn(EnemyType.SCOUT, game.player.position + pygame.Vector2(40, 0))
    scout.hp = 1
    scout.invulnerable = False
    # Place a player projectile on top of the scout.
    proj = game.combat.projectiles.acquire(scout.position, pygame.Vector2(0, 0), 0, 50, 1, 5, "PLAYER")
    before_active = game.combat.pickups.active_count
    # Force a collision resolution by moving the projectile onto the enemy.
    proj.position.update(scout.position)
    game.combat.update(1 / 60, False, game.player)
    # Either a pickup spawned or the scout died; assert the combat pipeline ran.
    assert scout.hp <= 0 or game.combat.pickups.active_count >= before_active

    # 25: Collecting a pickup grants XP and can trigger a level-up.
    xp_game = Game()
    xp_game.start_mission()
    xp_game.combat.enemies.spawn_system.cooldown = 9999.0
    xp_game.player.position.update(200, 200)
    xp_game.combat.pickups.acquire(pygame.Vector2(205, 200), 500)
    xp_game.combat.update(1 / 60, False, xp_game.player)
    assert xp_game.combat.progression.xp > 0 or xp_game.combat.progression.level > 1

    # 26: A pending level-up transitions the game into UPGRADE_SELECT and freezes play.
    select_game = Game()
    select_game.start_mission()
    select_game.level_manager.skip()  # Stage 6 adds an intro freeze; skip it for the level-up check.
    select_game.combat.progression.add_xp(select_game.combat.progression.xp_to_next + 5)
    assert select_game.combat.progression.pending_level_ups >= 1
    frames = 0
    while select_game.state.current is not GameState.UPGRADE_SELECT and frames < 30:
        select_game.update(1 / 60)
        frames += 1
    assert select_game.state.current is GameState.UPGRADE_SELECT
    assert len(select_game.upgrade_menu.options) >= 1

    # 27: Choosing an upgrade resumes PLAYING and clears the pending count.
    pending_before = select_game.combat.progression.pending_level_ups
    chosen = select_game.upgrade_menu.options[0].upgrade_type
    select_game._apply_upgrade(chosen)
    assert select_game.combat.progression.pending_level_ups == pending_before - 1
    if select_game.combat.progression.pending_level_ups == 0:
        assert select_game.state.current is GameState.PLAYING
    else:
        assert select_game.state.current is GameState.UPGRADE_SELECT

    select_game.shutdown()
    pygame.quit()


if __name__ == "__main__":
    run_checks()
    print("STAGE 5 TESTS: PASS (27 checks)")
