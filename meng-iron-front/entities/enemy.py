"""Pooled Stage 3 enemy entities and their type configuration."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
import math

import pygame

from game.settings import (
    COLOR_HEAVY,
    COLOR_HP_BACKGROUND,
    COLOR_HP_FILL,
    COLOR_INK_BROWN,
    COLOR_SCOUT,
    COLOR_STICKER_WHITE,
    COLOR_STRIKER,
    ENEMY_DAMAGE_FLASH_DURATION,
    ENEMY_HP_BAR_DURATION,
    HEAVY_CONTACT_DAMAGE,
    HEAVY_HP,
    HEAVY_RADIUS,
    HEAVY_SCORE,
    HEAVY_SPEED,
    HEAVY_WEAPON_DAMAGE,
    HEAVY_WEAPON_FIRE_RATE,
    HEAVY_WEAPON_INITIAL_DELAY,
    HEAVY_WEAPON_LIFETIME,
    HEAVY_WEAPON_PREF_RANGE,
    HEAVY_WEAPON_RADIUS,
    HEAVY_WEAPON_RANGE,
    HEAVY_WEAPON_SPEED,
    HEAVY_WEAPON_CHARGE_DURATION,
    SCOUT_CONTACT_DAMAGE,
    SCOUT_HP,
    SCOUT_RADIUS,
    SCOUT_SCORE,
    SCOUT_SPEED,
    SCOUT_WEAPON_DAMAGE,
    SCOUT_WEAPON_FIRE_RATE,
    SCOUT_WEAPON_INITIAL_DELAY,
    SCOUT_WEAPON_LIFETIME,
    SCOUT_WEAPON_PREF_RANGE,
    SCOUT_WEAPON_RADIUS,
    SCOUT_WEAPON_RANGE,
    SCOUT_WEAPON_SPEED,
    STRIKER_CONTACT_DAMAGE,
    STRIKER_HP,
    STRIKER_RADIUS,
    STRIKER_SCORE,
    STRIKER_SPEED,
    STRIKER_WEAPON_DAMAGE,
    STRIKER_WEAPON_FIRE_RATE,
    STRIKER_WEAPON_INITIAL_DELAY,
    STRIKER_WEAPON_LIFETIME,
    STRIKER_WEAPON_PREF_RANGE,
    STRIKER_WEAPON_RADIUS,
    STRIKER_WEAPON_RANGE,
    STRIKER_WEAPON_SPEED,
)


class EnemyType(Enum):
    SCOUT = auto()
    STRIKER = auto()
    HEAVY = auto()


@dataclass(frozen=True)
class EnemyConfig:
    max_hp: float
    speed: float
    radius: int
    score: int
    color: tuple[int, int, int]
    weapon_fire_rate: float
    weapon_projectile_speed: float
    weapon_projectile_damage: float
    weapon_projectile_radius: int
    weapon_projectile_lifetime: float
    weapon_range: float
    weapon_preferred_range: float
    weapon_initial_delay: float
    contact_damage: float


ENEMY_CONFIGS: dict[EnemyType, EnemyConfig] = {
    EnemyType.SCOUT: EnemyConfig(
        SCOUT_HP,
        SCOUT_SPEED,
        SCOUT_RADIUS,
        SCOUT_SCORE,
        COLOR_SCOUT,
        SCOUT_WEAPON_FIRE_RATE,
        SCOUT_WEAPON_SPEED,
        SCOUT_WEAPON_DAMAGE,
        SCOUT_WEAPON_RADIUS,
        SCOUT_WEAPON_LIFETIME,
        SCOUT_WEAPON_RANGE,
        SCOUT_WEAPON_PREF_RANGE,
        SCOUT_WEAPON_INITIAL_DELAY,
        SCOUT_CONTACT_DAMAGE,
    ),
    EnemyType.STRIKER: EnemyConfig(
        STRIKER_HP,
        STRIKER_SPEED,
        STRIKER_RADIUS,
        STRIKER_SCORE,
        COLOR_STRIKER,
        STRIKER_WEAPON_FIRE_RATE,
        STRIKER_WEAPON_SPEED,
        STRIKER_WEAPON_DAMAGE,
        STRIKER_WEAPON_RADIUS,
        STRIKER_WEAPON_LIFETIME,
        STRIKER_WEAPON_RANGE,
        STRIKER_WEAPON_PREF_RANGE,
        STRIKER_WEAPON_INITIAL_DELAY,
        STRIKER_CONTACT_DAMAGE,
    ),
    EnemyType.HEAVY: EnemyConfig(
        HEAVY_HP,
        HEAVY_SPEED,
        HEAVY_RADIUS,
        HEAVY_SCORE,
        COLOR_HEAVY,
        HEAVY_WEAPON_FIRE_RATE,
        HEAVY_WEAPON_SPEED,
        HEAVY_WEAPON_DAMAGE,
        HEAVY_WEAPON_RADIUS,
        HEAVY_WEAPON_LIFETIME,
        HEAVY_WEAPON_RANGE,
        HEAVY_WEAPON_PREF_RANGE,
        HEAVY_WEAPON_INITIAL_DELAY,
        HEAVY_CONTACT_DAMAGE,
    ),
}


class Enemy:
    def __init__(self, pool_index: int) -> None:
        self.pool_index = pool_index
        self.enemy_type = EnemyType.SCOUT
        self.position = pygame.Vector2()
        self.velocity = pygame.Vector2()
        self.direction = pygame.Vector2(0, 1)
        self.speed = 0.0
        self.max_hp = 0.0
        self.hp = 0.0
        self.radius = 0
        self.active = False
        self.score_value = 0
        self.damage_flash_timer = 0.0
        self.hp_bar_timer = 0.0
        self.ai_time = 0.0
        self.weapon_cooldown = 0.0
        self.weapon_fire_rate = 0.0
        self.weapon_projectile_speed = 0.0
        self.weapon_projectile_damage = 0.0
        self.weapon_projectile_radius = 0
        self.weapon_projectile_lifetime = 0.0
        self.weapon_range = 0.0
        self.weapon_preferred_range = 0.0
        self.contact_damage = 0.0

    def reset(self, enemy_type: EnemyType, position: pygame.Vector2) -> None:
        config = ENEMY_CONFIGS[enemy_type]
        self.enemy_type = enemy_type
        self.position.update(position)
        self.velocity.update(0, 0)
        self.direction.update(0, 1)
        self.speed = config.speed
        self.max_hp = config.max_hp
        self.hp = config.max_hp
        self.radius = config.radius
        self.active = True
        self.score_value = config.score
        self.damage_flash_timer = 0.0
        self.hp_bar_timer = 0.0
        self.ai_time = 0.0
        self.weapon_fire_rate = config.weapon_fire_rate
        self.weapon_projectile_speed = config.weapon_projectile_speed
        self.weapon_projectile_damage = config.weapon_projectile_damage
        self.weapon_projectile_radius = config.weapon_projectile_radius
        self.weapon_projectile_lifetime = config.weapon_projectile_lifetime
        self.weapon_range = config.weapon_range
        self.weapon_preferred_range = config.weapon_preferred_range
        self.contact_damage = config.contact_damage
        self.weapon_cooldown = config.weapon_initial_delay

    def deactivate(self) -> None:
        self.active = False
        self.velocity.update(0, 0)
        self.damage_flash_timer = 0.0
        self.hp_bar_timer = 0.0

    def take_damage(self, damage: float) -> bool:
        if not self.active:
            return False
        self.hp = max(0.0, self.hp - max(0.0, damage))
        self.damage_flash_timer = ENEMY_DAMAGE_FLASH_DURATION
        self.hp_bar_timer = ENEMY_HP_BAR_DURATION
        died = self.hp <= 0.0
        if died:
            self.deactivate()
        return died

    def update(self, dt: float, player_position: pygame.Vector2, arena: pygame.Rect) -> None:
        if not self.active:
            return
        self.ai_time += dt
        self.weapon_cooldown = max(0.0, self.weapon_cooldown - dt)
        to_player = player_position - self.position
        distance = to_player.length()
        desired = to_player.normalize() if distance else pygame.Vector2()

        if self.enemy_type is EnemyType.SCOUT:
            pass  # close-range harasser: drive straight at the player
        elif self.enemy_type is EnemyType.STRIKER and distance:
            # keep a preferred engagement distance: retreat when too close, close in when too far
            if distance < self.weapon_preferred_range * 0.8:
                desired = -desired
            elif distance > self.weapon_preferred_range * 1.35:
                desired = desired
            else:
                sway = math.sin(self.ai_time * 2.4 + self.pool_index * 0.73) * 0.5
                desired = (desired + desired.rotate(90) * sway).normalize()
        elif self.enemy_type is EnemyType.HEAVY:
            turn_amount = min(1.0, dt * 1.45)
            desired = self.direction.lerp(desired, turn_amount)
            if desired.length_squared():
                desired = desired.normalize()

        if desired.length_squared():
            self.direction.update(desired)
        self.velocity = self.direction * self.speed
        self.position += self.velocity * dt
        self.position.x = max(arena.left + self.radius, min(arena.right - self.radius, self.position.x))
        self.position.y = max(arena.top + self.radius, min(arena.bottom - self.radius, self.position.y))
        self.damage_flash_timer = max(0.0, self.damage_flash_timer - dt)
        self.hp_bar_timer = max(0.0, self.hp_bar_timer - dt)

    def draw(self, surface: pygame.Surface, sprite: pygame.Surface | None = None) -> None:
        if not self.active:
            return
        if sprite is not None:
            heading = math.degrees(math.atan2(self.direction.y, self.direction.x))
            rotated = pygame.transform.rotozoom(sprite, -(heading + 90.0), 1.0)
            rect = rotated.get_rect(center=self.position)
            surface.blit(rotated, rect)
            if self.damage_flash_timer > 0:
                pygame.draw.circle(surface, COLOR_STICKER_WHITE, self.position, self.radius + 4, 3)
        else:
            self._draw_procedural(surface)
        self._draw_hp_bar(surface)

    def _draw_procedural(self, surface: pygame.Surface) -> None:
        config = ENEMY_CONFIGS[self.enemy_type]
        forward = self.direction if self.direction.length_squared() else pygame.Vector2(0, 1)
        side = forward.rotate(90)
        center = self.position
        outline = COLOR_STICKER_WHITE
        body_color = (255, 244, 211) if self.damage_flash_timer > 0 else config.color

        pygame.draw.circle(surface, outline, center, self.radius + 6)
        pygame.draw.circle(surface, body_color, center, self.radius + 2)
        pygame.draw.circle(surface, COLOR_INK_BROWN, center, self.radius + 2, 2)
        track_length = self.radius * 0.9
        for offset in (-self.radius * 0.72, self.radius * 0.72):
            track_center = center + side * offset
            pygame.draw.line(
                surface,
                outline,
                track_center - forward * track_length,
                track_center + forward * track_length,
                max(5, self.radius // 3 + 4),
            )
            pygame.draw.line(
                surface,
                COLOR_INK_BROWN,
                track_center - forward * track_length,
                track_center + forward * track_length,
                max(2, self.radius // 4),
            )
        barrel_end = center + forward * (self.radius + 12)
        pygame.draw.line(surface, outline, center, barrel_end, 9)
        pygame.draw.line(surface, COLOR_INK_BROWN, center, barrel_end, 4)
        pygame.draw.circle(surface, outline, center, max(8, self.radius // 2 + 2))
        pygame.draw.circle(surface, body_color, center, max(6, self.radius // 2))
        pygame.draw.circle(surface, COLOR_INK_BROWN, center, max(6, self.radius // 2), 2)

        if self.enemy_type is EnemyType.HEAVY and 0 <= self.weapon_cooldown < HEAVY_WEAPON_CHARGE_DURATION:
            charge = 1.0 - (self.weapon_cooldown / HEAVY_WEAPON_CHARGE_DURATION)
            ring_radius = round(self.radius + 6 + charge * 12)
            pygame.draw.circle(surface, (255, 176, 120), center, ring_radius, 3)

        if self.enemy_type is EnemyType.SCOUT:
            pygame.draw.circle(surface, (255, 229, 148), center, 4)
        elif self.enemy_type is EnemyType.STRIKER:
            for direction in (-side, side):
                point = center + direction * (self.radius + 6)
                pygame.draw.polygon(surface, outline, [point + forward * 5, point - forward * 5, point + direction * 8])
                pygame.draw.polygon(
                    surface,
                    (255, 205, 150),
                    [point + forward * 4, point - forward * 4, point + direction * 6],
                )
        else:
            pygame.draw.circle(surface, (255, 218, 151), center - side * 7, 4)
            pygame.draw.circle(surface, (255, 218, 151), center + side * 7, 4)

    def _draw_hp_bar(self, surface: pygame.Surface) -> None:
        if self.hp_bar_timer <= 0 and self.enemy_type is not EnemyType.HEAVY:
            return
        width = self.radius * 2
        background = pygame.Rect(0, 0, width + 6, 8)
        background.midbottom = (round(self.position.x), round(self.position.y - self.radius - 10))
        pygame.draw.rect(surface, COLOR_STICKER_WHITE, background, border_radius=4)
        inner = background.inflate(-4, -4)
        pygame.draw.rect(surface, COLOR_HP_BACKGROUND, inner, border_radius=2)
        ratio = self.hp / self.max_hp if self.max_hp else 0.0
        fill = inner.copy()
        fill.width = round(inner.width * ratio)
        if fill.width > 0:
            pygame.draw.rect(surface, COLOR_HP_FILL, fill, border_radius=2)
