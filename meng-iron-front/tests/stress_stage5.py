"""Headless Stage 5 stress test: long run + pool saturation + rapid level-ups."""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.constants import GameState
from game.game import Game
from systems.pickup_system import PickupPool
from systems.progression import ProgressionSystem


def run_stress() -> None:
    pygame.init()

    # 1: Sustained play with continuous firing and leveling must not crash.
    game = Game()
    game.start_mission()
    game.combat.enemies.spawn_system.cooldown = 0.0
    frames = 0
    level_ups_resolved = 0
    while frames < 4000:
        # Feed XP so level-ups fire repeatedly and exercise the upgrade path.
        if frames % 30 == 0:
            game.combat.progression.add_xp(game.combat.progression.xp_to_next + 1)
        game.update(1 / 60)
        if game.state.current is GameState.UPGRADE_SELECT:
            game._apply_upgrade(game.upgrade_menu.options[0].upgrade_type)
            level_ups_resolved += 1
        frames += 1
    assert frames == 4000
    assert level_ups_resolved > 0
    game.shutdown()

    # 2: Pickup pool never exceeds its capacity and recycles cleanly.
    arena = pygame.Rect(0, 0, 600, 600)
    pool = PickupPool(64)
    player = __import__("entities.player", fromlist=["Player"]).Player((300, 300))
    for i in range(2000):
        if i % 3 == 0:
            pool.acquire(pygame.Vector2(100 + (i % 50), 300), 12)
        pool.update(1 / 60, player, arena)
    assert pool.active_count <= 64
    assert pool.peak_active <= 64

    # 3: Progression can be driven through many level-ups without overflow.
    prog = ProgressionSystem(player)
    for _ in range(500):
        prog.add_xp(prog.xp_to_next + 1)
        prog.choose(prog.available_upgrades()[0].upgrade_type)
    assert prog.level > 50
    assert prog.pending_level_ups == 0

    pygame.quit()


if __name__ == "__main__":
    run_stress()
    print("STAGE 5 STRESS: PASS")
