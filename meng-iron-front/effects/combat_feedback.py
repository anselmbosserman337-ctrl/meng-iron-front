"""Pooled pastel hit, explosion, and floating-damage feedback."""

from __future__ import annotations

import pygame

from entities.enemy import EnemyType
from game.settings import (
    COLOR_INK_BROWN,
    COLOR_STICKER_WHITE,
    EXPLOSION_POOL_SIZE,
    FLOATING_TEXT_DURATION,
    FLOATING_TEXT_POOL_SIZE,
    HIT_EFFECT_POOL_SIZE,
)


class HitEffect:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.remaining = 0.0
        self.duration = 0.0
        self.active = False

    def reset(self, position: pygame.Vector2) -> None:
        self.position.update(position)
        self.duration = 0.16
        self.remaining = self.duration
        self.active = True

    def update(self, dt: float) -> None:
        self.remaining = max(0.0, self.remaining - dt)
        self.active = self.remaining > 0

    def draw(self, surface: pygame.Surface) -> None:
        progress = 1.0 - self.remaining / self.duration
        radius = round(7 + progress * 15)
        color = (255, 246, 197)
        pygame.draw.circle(surface, color, self.position, radius, max(1, round(3 * (1 - progress))))
        for index in range(4):
            direction = pygame.Vector2(1, 0).rotate(index * 90 + 45)
            pygame.draw.circle(surface, COLOR_STICKER_WHITE, self.position + direction * (8 + progress * 13), 2)


class Explosion:
    def __init__(self, index: int) -> None:
        self.index = index
        self.position = pygame.Vector2()
        self.remaining = 0.0
        self.duration = 0.0
        self.radius = 0
        self.active = False

    def reset(self, position: pygame.Vector2, enemy_type: EnemyType | None = None, radius: int = 24) -> None:
        self.position.update(position)
        self.duration = 0.48 if enemy_type is EnemyType.HEAVY else 0.36
        self.remaining = self.duration
        self.radius = radius
        self.active = True

    def update(self, dt: float) -> None:
        self.remaining = max(0.0, self.remaining - dt)
        self.active = self.remaining > 0

    def draw(self, surface: pygame.Surface) -> None:
        progress = 1.0 - self.remaining / self.duration
        fade = 1.0 - progress
        burst_radius = round(self.radius * (0.7 + progress * 1.45))
        pygame.draw.circle(surface, COLOR_STICKER_WHITE, self.position, burst_radius + 6)
        pygame.draw.circle(surface, (255, 168, 111), self.position, burst_radius)
        pygame.draw.circle(surface, (255, 224, 134), self.position, max(2, round(burst_radius * 0.62)))
        pygame.draw.circle(surface, (255, 248, 215), self.position, max(1, round(burst_radius * 0.32)))
        for index in range(8):
            direction = pygame.Vector2(1, 0).rotate(index * 45 + self.index * 13)
            distance = self.radius * (1.0 + progress * 1.7)
            point = self.position + direction * distance
            color = (255, 199, 106) if index % 2 else (242, 142, 155)
            pygame.draw.circle(surface, color, point, max(1, round(4 * fade)))
        for index in range(4):
            angle = index * 90 + 22.5
            direction = pygame.Vector2(1, 0).rotate(angle)
            side = direction.rotate(90)
            center = self.position + direction * (self.radius * (1.2 + progress))
            size = max(2.0, 6.0 * fade)
            points = [center + direction * size, center + side * size * 0.45, center - direction * size, center - side * size * 0.45]
            pygame.draw.polygon(surface, COLOR_STICKER_WHITE, points)


class FloatingDamageText:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.damage = 0
        self.remaining = 0.0
        self.active = False

    def reset(self, position: pygame.Vector2, damage: float) -> None:
        self.position.update(position)
        self.damage = round(damage)
        self.remaining = FLOATING_TEXT_DURATION
        self.active = True

    def update(self, dt: float) -> None:
        self.position.y -= 34.0 * dt
        self.remaining = max(0.0, self.remaining - dt)
        self.active = self.remaining > 0

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        alpha = round(255 * self.remaining / FLOATING_TEXT_DURATION)
        text = font.render(str(self.damage), True, COLOR_INK_BROWN)
        sticker = font.render(str(self.damage), True, COLOR_STICKER_WHITE)
        text.set_alpha(alpha)
        sticker.set_alpha(alpha)
        rect = text.get_rect(center=self.position)
        for offset in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            surface.blit(sticker, rect.move(offset))
        surface.blit(text, rect)


class CombatFeedback:
    def __init__(self) -> None:
        self.hit_effects = [HitEffect() for _ in range(HIT_EFFECT_POOL_SIZE)]
        self.explosions = [Explosion(index) for index in range(EXPLOSION_POOL_SIZE)]
        self.damage_texts = [FloatingDamageText() for _ in range(FLOATING_TEXT_POOL_SIZE)]
        self.font = pygame.font.Font(None, 22)

    def spawn_hit(self, position: pygame.Vector2, damage: float) -> None:
        self._next(self.hit_effects).reset(position)
        self._next(self.damage_texts).reset(position + pygame.Vector2(0, -16), damage)

    def spawn_explosion(self, position: pygame.Vector2, enemy_type: EnemyType, radius: int) -> None:
        self._next(self.explosions).reset(position, enemy_type, radius)

    def spawn_explosion_at(self, position: pygame.Vector2, radius: int) -> None:
        self._next(self.explosions).reset(position, None, radius)

    def spawn_pickup(self, position: pygame.Vector2) -> None:
        """Light star-burst when an Energy Star is collected (no camera shake)."""
        self._next(self.hit_effects).reset(position)

    def update(self, dt: float) -> None:
        for effect in self.hit_effects:
            if effect.active:
                effect.update(dt)
        for explosion in self.explosions:
            if explosion.active:
                explosion.update(dt)
        for text in self.damage_texts:
            if text.active:
                text.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        for effect in self.hit_effects:
            if effect.active:
                effect.draw(surface)
        for explosion in self.explosions:
            if explosion.active:
                explosion.draw(surface)
        for text in self.damage_texts:
            if text.active:
                text.draw(surface, self.font)

    def reset(self) -> None:
        for collection in (self.hit_effects, self.explosions, self.damage_texts):
            for item in collection:
                item.active = False

    @staticmethod
    def _next(items: list[HitEffect] | list[Explosion] | list[FloatingDamageText]):
        return next((item for item in items if not item.active), items[0])
