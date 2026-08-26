"""Circle collision checks for player projectiles, enemy projectiles, and contact."""

from dataclasses import dataclass

import pygame

from entities.enemy import Enemy, EnemyType
from entities.player import Player
from entities.projectile import Projectile


@dataclass(frozen=True)
class HitEvent:
    position: pygame.Vector2
    enemy_type: EnemyType
    damage: float
    killed: bool
    score_value: int
    radius: int


@dataclass(frozen=True)
class PlayerHitEvent:
    position: pygame.Vector2
    damage: float


@dataclass(frozen=True)
class ContactEvent:
    position: pygame.Vector2
    damage: float
    applied: bool


class CollisionSystem:
    def __init__(self) -> None:
        self.checks_last_frame = 0
        self.enemy_checks_last_frame = 0
        self.contact_events_last_frame = 0

    def resolve_player_projectiles(
        self,
        projectiles: list[Projectile],
        enemies: list[Enemy],
    ) -> list[HitEvent]:
        self.checks_last_frame = 0
        events: list[HitEvent] = []
        for projectile in projectiles:
            if not projectile.active or projectile.owner != "PLAYER":
                continue
            for enemy in enemies:
                if not enemy.active:
                    continue
                self.checks_last_frame += 1
                combined_radius = projectile.radius + enemy.radius
                previous = projectile.trail[-1] if projectile.trail else projectile.position
                travel = projectile.position - previous
                if travel.length_squared():
                    fraction = max(
                        0.0,
                        min(1.0, (enemy.position - previous).dot(travel) / travel.length_squared()),
                    )
                    closest = previous + travel * fraction
                else:
                    closest = projectile.position
                if closest.distance_squared_to(enemy.position) > combined_radius * combined_radius:
                    continue
                projectile.deactivate()
                position = enemy.position.copy()
                enemy_type = enemy.enemy_type
                score_value = enemy.score_value
                radius = enemy.radius
                killed = enemy.take_damage(projectile.damage)
                events.append(HitEvent(position, enemy_type, projectile.damage, killed, score_value, radius))
                break
        return events

    def resolve_enemy_projectiles(
        self,
        projectiles: list[Projectile],
        player: Player,
    ) -> list[PlayerHitEvent]:
        self.enemy_checks_last_frame = 0
        events: list[PlayerHitEvent] = []
        if not player.alive:
            return events
        for projectile in projectiles:
            if not projectile.active or projectile.owner != "ENEMY":
                continue
            self.enemy_checks_last_frame += 1
            combined_radius = projectile.radius + player.radius
            previous = projectile.trail[-1] if projectile.trail else projectile.position
            travel = projectile.position - previous
            if travel.length_squared():
                fraction = max(
                    0.0,
                    min(1.0, (player.position - previous).dot(travel) / travel.length_squared()),
                )
                closest = previous + travel * fraction
            else:
                closest = projectile.position
            if closest.distance_squared_to(player.position) > combined_radius * combined_radius:
                continue
            projectile.deactivate()
            applied = player.take_damage(projectile.damage)
            events.append(PlayerHitEvent(projectile.position.copy(), projectile.damage if applied else 0.0))
        return events

    def resolve_contact_damage(
        self,
        enemies: list[Enemy],
        player: Player,
    ) -> list[ContactEvent]:
        self.contact_events_last_frame = 0
        events: list[ContactEvent] = []
        if not player.alive:
            return events
        for enemy in enemies:
            if not enemy.active:
                continue
            self.contact_events_last_frame += 1
            combined_radius = enemy.radius + player.radius
            if enemy.position.distance_squared_to(player.position) > combined_radius * combined_radius:
                continue
            applied = player.take_damage(enemy.contact_damage)
            events.append(ContactEvent(enemy.position.copy(), enemy.contact_damage, applied))
        return events

    def reset(self) -> None:
        self.checks_last_frame = 0
        self.enemy_checks_last_frame = 0
        self.contact_events_last_frame = 0

