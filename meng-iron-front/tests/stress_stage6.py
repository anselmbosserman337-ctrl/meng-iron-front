"""Stage 6 stress test: Wave 3 + Boss pressure under sustained combat.

Run with:  python -m tests.stress_stage6
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

pygame.init()

from game.constants import GameState
from game.game import Game
from game.settings import (
    ENEMY_POOL_SIZE,
    PICKUP_POOL_SIZE,
    PROJECTILE_POOL_SIZE,
)


def kill_all_enemies(g: Game) -> None:
    for enemy in g.combat.enemies.pool.enemies:
        if enemy.active:
            enemy.take_damage(1e9)


def run_stress() -> dict:
    g = Game()
    g.input.firing = lambda: True  # hold fire the whole time
    g.start_mission()
    frames = 0
    boss_stress_frames = 0
    peaks = {
        "player_proj": 0,
        "enemy_proj": 0,
        "enemies": 0,
        "pickups": 0,
    }
    while frames < 8000 and g.state.current is not GameState.MISSION_COMPLETE:
        # Sustain the commander so the assault keeps coming (we test pools, not survival).
        g.player.hp = g.player.max_hp
        g.player.alive = True
        kill_all_enemies(g)  # progress the waves
        boss = g.combat.boss
        if boss is not None and boss.active and boss.state == "ACTIVE":
            boss_stress_frames += 1
            if boss_stress_frames > 600:  # let the boss fire its patterns ~10s, then finish it
                boss.take_damage(1e9)
        if g.state.current == GameState.UPGRADE_SELECT:
            g._apply_upgrade(g.upgrade_menu.options[0].upgrade_type)
        g.update(1 / 60)
        peaks["player_proj"] = max(peaks["player_proj"], g.combat.projectiles.active_count)
        peaks["enemy_proj"] = max(
            peaks["enemy_proj"],
            sum(1 for p in g.combat.projectiles.projectiles if p.active and p.owner == "ENEMY"),
        )
        peaks["enemies"] = max(peaks["enemies"], g.combat.enemies.active_count)
        peaks["pickups"] = max(peaks["pickups"], g.combat.pickups.active_count)
        frames += 1

    assert g.state.current is GameState.MISSION_COMPLETE, "stress run should reach MISSION COMPLETE"
    assert peaks["player_proj"] <= PROJECTILE_POOL_SIZE
    assert peaks["enemy_proj"] <= PROJECTILE_POOL_SIZE
    assert peaks["enemies"] <= ENEMY_POOL_SIZE
    assert peaks["pickups"] <= PICKUP_POOL_SIZE
    return {"frames": frames, "boss_stress_frames": boss_stress_frames, "peaks": peaks}


if __name__ == "__main__":
    report = run_stress()
    print("STAGE 6 STRESS: PASS")
    print(f"  frames: {report['frames']}")
    print(f"  boss stress frames: {report['boss_stress_frames']}")
    print(f"  peak player projectiles: {report['peaks']['player_proj']} / {PROJECTILE_POOL_SIZE}")
    print(f"  peak enemy projectiles: {report['peaks']['enemy_proj']} / {PROJECTILE_POOL_SIZE}")
    print(f"  peak active enemies:    {report['peaks']['enemies']} / {ENEMY_POOL_SIZE}")
    print(f"  peak pickups:           {report['peaks']['pickups']} / {PICKUP_POOL_SIZE}")
