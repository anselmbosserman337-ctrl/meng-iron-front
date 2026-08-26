"""Player combat coordinator extended with the Stage 3 enemy pipeline."""

import pygame

from effects.muzzle_flash import MuzzleFlashPool
from effects.combat_feedback import CombatFeedback
from entities.enemy import EnemyType
from entities.player import Player
from game.settings import (
    ENEMY_DEATH_SHAKE_DURATION,
    FIRE_SHAKE_DURATION,
    FIRE_SHAKE_STRENGTH,
    HEAVY_DEATH_SHAKE,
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
    SCOUT_DEATH_SHAKE,
    STRIKER_DEATH_SHAKE,
)
from systems.camera import Camera
from systems.collision_system import CollisionSystem
from systems.enemy_manager import EnemyManager
from systems.projectile_pool import ProjectilePool
from systems.score_system import ScoreSystem
from systems.weapon import Weapon


class CombatSystem:
    def __init__(self, projectile_bounds: pygame.Rect, arena: pygame.Rect | None = None) -> None:
        self.projectile_bounds = projectile_bounds.copy()
        self.arena = arena.copy() if arena is not None else projectile_bounds.copy()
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
        self.enemy_shots_fired = 0
        self.contact_events_last_frame = 0
        self.player_hits_last_frame = 0
        self._death_triggered = False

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
        self.enemy_shots_fired += self.enemies.update(
            dt,
            player.position,
            player.radius,
            self.arena,
            True,
            self.projectiles,
            player.alive,
        )
        events = self.collisions.resolve_player_projectiles(
            self.projectiles.projectiles,
            self.enemies.pool.enemies,
        )
        for event in events:
            self.feedback.spawn_hit(event.position, event.damage)
            if event.killed:
                self.score.register_kill(event.score_value)
                self.feedback.spawn_explosion(event.position, event.enemy_type, event.radius)
                shake_strength = {
                    EnemyType.SCOUT: SCOUT_DEATH_SHAKE,
                    EnemyType.STRIKER: STRIKER_DEATH_SHAKE,
                    EnemyType.HEAVY: HEAVY_DEATH_SHAKE,
                }[event.enemy_type]
                self.camera.add_shake(shake_strength, ENEMY_DEATH_SHAKE_DURATION)

        self._resolve_player_defense(dt, player)

        self.muzzle_flashes.update(dt)
        self.feedback.update(dt)
        self.camera.update(dt)
        return fired

    def _resolve_player_defense(self, dt: float, player: Player) -> None:
        enemy_hits = self.collisions.resolve_enemy_projectiles(self.projectiles.projectiles, player)
        self.player_hits_last_frame = len(enemy_hits)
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
        self.enemy_shots_fired = 0
        self.contact_events_last_frame = 0
        self.player_hits_last_frame = 0
        self._death_triggered = False
