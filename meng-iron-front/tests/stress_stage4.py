"""Stage 4 survival-combat stress probe: enemy fire + player fire + collisions."""

import os
from time import perf_counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from entities.enemy import EnemyType
from entities.player import Player
from systems.combat_system import CombatSystem


def run_stress_probe(frames: int = 900) -> dict[str, float | int | bool]:
    pygame.init()
    arena = pygame.Rect(48, 100, 1184, 572)
    projectile_bounds = arena.inflate(140, 140)
    player = Player(arena.center)
    # Keep the probe pilot alive so enemy fire stays active for the whole run.
    player.max_hp = 100000.0
    player.hp = 100000.0
    combat = CombatSystem(projectile_bounds, arena)
    combat.enemies.spawn_system.cooldown = 9999.0
    surface = pygame.Surface((1280, 720))
    enemy_ids = tuple(id(enemy) for enemy in combat.enemies.pool.enemies)
    projectile_ids = tuple(id(projectile) for projectile in combat.projectiles.projectiles)
    peak_enemies = 0
    peak_player_projectiles = 0
    peak_enemy_projectiles = 0

    def fill_enemies() -> None:
        while combat.enemies.active_count < 20:
            index = combat.enemies.active_count
            enemy_type = tuple(EnemyType)[index % 3]
            x = arena.left + 80 + (index % 10) * 105
            y = arena.top + 80 + (index // 10) * 360
            combat.enemies.spawn(enemy_type, pygame.Vector2(x, y))

    fill_enemies()
    started = perf_counter()
    for frame in range(frames):
        active = combat.enemies.active_enemies
        if frame % 3 == 0 and active:
            target = active[frame % len(active)]
            target.hp = min(target.hp, 10.0)
            combat.projectiles.acquire(target.position, pygame.Vector2(1, 0), 0, 10, 1, 5, "PLAYER")
        combat.update(1 / 60, frame % 2 == 0, player)
        fill_enemies()
        surface.fill((5, 8, 18))
        combat.draw_enemies(surface)
        player.draw(surface)
        combat.draw(surface)
        peak_enemies = max(peak_enemies, combat.enemies.active_count)
        peak_player_projectiles = max(
            peak_player_projectiles,
            sum(1 for projectile in combat.projectiles.projectiles if projectile.active and projectile.owner == "PLAYER"),
        )
        peak_enemy_projectiles = max(
            peak_enemy_projectiles,
            sum(1 for projectile in combat.projectiles.projectiles if projectile.active and projectile.owner == "ENEMY"),
        )
    elapsed = perf_counter() - started

    assert enemy_ids == tuple(id(enemy) for enemy in combat.enemies.pool.enemies)
    assert projectile_ids == tuple(id(projectile) for projectile in combat.projectiles.projectiles)
    result: dict[str, float | int | bool] = {
        "fps": frames / elapsed,
        "enemy_pool": combat.enemies.pool.size,
        "peak_active_enemies": peak_enemies,
        "peak_active_player_projectiles": peak_player_projectiles,
        "peak_active_enemy_projectiles": peak_enemy_projectiles,
        "enemy_shots_fired": combat.enemy_shots_fired,
        "object_growth": False,
    }
    pygame.quit()
    return result


if __name__ == "__main__":
    metrics = run_stress_probe()
    print("STAGE 4 STRESS TEST: PASS")
    for key, value in metrics.items():
        print(f"{key}={value:.1f}" if isinstance(value, float) else f"{key}={value}")
