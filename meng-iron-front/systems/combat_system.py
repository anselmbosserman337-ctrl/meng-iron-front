"""Player combat coordinator extended with the Stage 3 enemy pipeline."""

import random

import pygame

from effects.muzzle_flash import MuzzleFlashPool
from effects.combat_feedback import CombatFeedback
from entities.boss import BossEnemy
from entities.enemy import EnemyType
from entities.player import Player
from game.settings import (
    BOSS_SCORE,
    ENEMY_DEATH_SHAKE_DURATION,
    FIRE_SHAKE_DURATION,
    FIRE_SHAKE_STRENGTH,
    HEAVY_DEATH_SHAKE,
    HEAVY_DROP_CHANCE,
    HEAVY_XP,
    MUZZLE_FLASH_DURATION,
    MUZZLE_FLASH_POOL_SIZE,
    PLAYER_DEATH_SHAKE_DURATION,
    PLAYER_DEATH_SHAKE_STRENGTH,
    PLAYER_HIT_SHAKE_DURATION,
    PLAYER_HIT_SHAKE_STRENGTH,
    PLAYER_MUZZLE_OFFSET,
    PLAYER_PROJECTILE_DAMAGE,
    PLAYER_PROJECTILE_LIFETIME,
    PLAYER_PROJECTILE_RADIUS,
    PLAYER_PROJECTILE_SPEED,
    PLAYER_WEAPON_FIRE_RATE,
    PROJECTILE_POOL_SIZE,
    PICKUP_POOL_SIZE,
    SCOUT_DEATH_SHAKE,
    SCOUT_DROP_CHANCE,
    SCOUT_XP,
    STRIKER_DEATH_SHAKE,
    STRIKER_DROP_CHANCE,
    STRIKER_XP,
)
from systems.audio_manager import sfx
from systems.camera import Camera
from systems.collision_system import CollisionSystem
from systems.enemy_manager import EnemyManager
from systems.pickup_system import PickupPool
from systems.projectile_pool import ProjectilePool
from systems.progression import ProgressionSystem
from systems.score_system import ScoreSystem
from systems.weapon import Weapon


class CombatSystem:
    def __init__(
        self,
        projectile_bounds: pygame.Rect,
        arena: pygame.Rect | None = None,
        player: Player | None = None,
    ) -> None:
        self.projectile_bounds = projectile_bounds.copy()
        self.arena = arena.copy() if arena is not None else projectile_bounds.copy()
        self.player = player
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
        self.enemies = EnemyManager()
        self.collisions = CollisionSystem()
        self.score = ScoreSystem()
        self.feedback = CombatFeedback()
        self.progression = ProgressionSystem(player) if player is not None else ProgressionSystem(Player(self.arena.center))
        if self.player is None:
            self.player = self.progression.player
        self.weapon.loadout = self.progression.loadout
        self.pickups = PickupPool(PICKUP_POOL_SIZE)
        self.enemy_shots_fired = 0
        self.contact_events_last_frame = 0
        self.player_hits_last_frame = 0
        self.xp_collected_last_frame = 0
        self._death_triggered = False
        self.boss = None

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
            sfx("player_fire")
        self.projectiles.update(dt, self.projectile_bounds)
        shots_before = self.enemy_shots_fired
        self.enemy_shots_fired += self.enemies.update(
            dt,
            player.position,
            player.radius,
            self.arena,
            False,  # Stage 6: wave manager (LevelManager) owns spawning, not the prototype auto-spawner.
            self.projectiles,
            player.alive,
        )
        if self.enemy_shots_fired > shots_before:
            sfx("enemy_fire")
        self._update_boss(dt, player)
        events = self.collisions.resolve_player_projectiles(
            self.projectiles.projectiles,
            self.enemies.pool.enemies,
        )
        for event in events:
            self.feedback.spawn_hit(event.position, event.damage)
            if event.killed:
                self.score.register_kill(event.score_value)
                self.feedback.spawn_explosion(event.position, event.enemy_type, event.radius)
                sfx("explosion")
                shake_strength = {
                    EnemyType.SCOUT: SCOUT_DEATH_SHAKE,
                    EnemyType.STRIKER: STRIKER_DEATH_SHAKE,
                    EnemyType.HEAVY: HEAVY_DEATH_SHAKE,
                }[event.enemy_type]
                self.camera.add_shake(shake_strength, ENEMY_DEATH_SHAKE_DURATION)
                self._spawn_pickup(event.position, event.enemy_type)

        self._resolve_boss_collisions(dt, player)

        self.xp_collected_last_frame = self.pickups.update(dt, self.player, self.arena)
        if self.xp_collected_last_frame > 0:
            self.feedback.spawn_pickup(self.player.position)
            self.progression.add_xp(self.xp_collected_last_frame)
            sfx("pickup")

        self._resolve_player_defense(dt, player)

        self.muzzle_flashes.update(dt)
        self.feedback.update(dt)
        self.camera.update(dt)
        return fired

    def _spawn_pickup(self, position: pygame.Vector2, enemy_type: EnemyType) -> None:
        drop_chance, xp_value = {
            EnemyType.SCOUT: (SCOUT_DROP_CHANCE, SCOUT_XP),
            EnemyType.STRIKER: (STRIKER_DROP_CHANCE, STRIKER_XP),
            EnemyType.HEAVY: (HEAVY_DROP_CHANCE, HEAVY_XP),
        }[enemy_type]
        if random.random() <= drop_chance:  # noqa: S311 - cosmetic drop roll, not security
            self.pickups.acquire(position, xp_value)

    # --- Stage 6: wave / boss API ---------------------------------------------
    def spawn_enemy(self, enemy_type: EnemyType, position: pygame.Vector2):
        """Spawn an enemy at a fixed position (driven by the LevelManager)."""
        return self.enemies.spawn(enemy_type, position)

    def spawn_boss(self, arena: pygame.Rect) -> None:
        """Spawn THE ERASER KING and register it for collision / draw."""
        self.boss = BossEnemy()
        self.boss.spawn(arena)

    def clear_boss(self) -> None:
        self.boss = None

    def _update_boss(self, dt: float, player: Player) -> None:
        if self.boss is None or not self.boss.active:
            return
        self.boss.update(dt, player.position, self.arena, self.projectiles)

    def _resolve_boss_collisions(self, dt: float, player: Player) -> None:
        boss = self.boss
        if boss is None or not boss.active or boss.state != "ACTIVE":
            return
        for projectile in self.projectiles.projectiles:
            if not projectile.active or projectile.owner != "PLAYER":
                continue
            combined = projectile.radius + boss.radius
            if projectile.position.distance_squared_to(boss.position) > combined * combined:
                continue
            projectile.deactivate()
            self.feedback.spawn_hit(projectile.position, projectile.damage)
            if boss.take_damage(projectile.damage):
                self._on_boss_defeated(boss)
        if player.alive:
            combined = boss.radius + player.radius
            if boss.position.distance_squared_to(player.position) <= combined * combined:
                if player.take_damage(boss.contact_damage):
                    self.feedback.spawn_hit(player.position, boss.contact_damage)
                    self.camera.add_shake(PLAYER_HIT_SHAKE_STRENGTH, PLAYER_HIT_SHAKE_DURATION)

    def _on_boss_defeated(self, boss: BossEnemy) -> None:
        self.score.register_kill(BOSS_SCORE)
        sfx("boss_defeated")
        self.camera.add_shake(5.0, 0.6)
        radius = boss.radius
        for _ in range(9):
            offset = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)) * radius
            self.feedback.spawn_explosion_at(boss.position + offset, max(18, radius // 2))
        for _ in range(12):
            offset = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)) * radius * 1.4
            self.feedback.spawn_pickup(boss.position + offset)

    def _resolve_player_defense(self, dt: float, player: Player) -> None:
        enemy_hits = self.collisions.resolve_enemy_projectiles(self.projectiles.projectiles, player)
        self.player_hits_last_frame = len(enemy_hits)
        if enemy_hits:
            sfx("hit")
        for hit in enemy_hits:
            self.feedback.spawn_hit(hit.position, hit.damage)
            self.camera.add_shake(PLAYER_HIT_SHAKE_STRENGTH, PLAYER_HIT_SHAKE_DURATION)
            if not player.alive:
                self._trigger_player_death(player)

        contact_events = self.collisions.resolve_contact_damage(self.enemies.pool.enemies, player)
        self.contact_events_last_frame = len(contact_events)
        for contact in contact_events:
            if contact.applied:
                self.feedback.spawn_hit(contact.position, contact.damage)
                self.camera.add_shake(PLAYER_HIT_SHAKE_STRENGTH, PLAYER_HIT_SHAKE_DURATION)
                if not player.alive:
                    self._trigger_player_death(player)

    def _trigger_player_death(self, player: Player) -> None:
        if self._death_triggered:
            return
        self._death_triggered = True
        self.feedback.spawn_explosion_at(player.position, 48)
        self.camera.add_shake(PLAYER_DEATH_SHAKE_STRENGTH, PLAYER_DEATH_SHAKE_DURATION)

    def update_post_death(self, dt: float, player: Player) -> None:
        self.projectiles.update(dt, self.projectile_bounds)
        self.muzzle_flashes.update(dt)
        self.feedback.update(dt)
        self.camera.update(dt)

    def draw_enemies(self, surface: pygame.Surface) -> None:
        self.enemies.draw(surface)

    def draw(self, surface: pygame.Surface) -> None:
        self.projectiles.draw(surface)
        self.pickups.draw(surface)
        if self.boss is not None:
            self.boss.draw(surface)
        self.muzzle_flashes.draw(surface)
        self.feedback.draw(surface)

    def reset(self) -> None:
        self.weapon.reset()
        self.projectiles.reset()
        self.muzzle_flashes.reset()
        self.camera.reset()
        self.enemies.reset()
        self.collisions.reset()
        self.score.reset()
        self.feedback.reset()
        self.progression.reset()
        self.weapon.loadout = self.progression.loadout
        self.pickups.reset()
        self.clear_boss()
        self.enemy_shots_fired = 0
        self.contact_events_last_frame = 0
        self.player_hits_last_frame = 0
        self.xp_collected_last_frame = 0
        self._death_triggered = False
