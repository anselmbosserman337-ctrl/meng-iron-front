"""Stage 1 player tank prototype."""

import math

import pygame

from game.settings import (
    COLOR_ACCENT,
    COLOR_PLAYER_ACCENT,
    COLOR_PLAYER_BODY,
    COLOR_PLAYER_BODY_DARK,
    COLOR_PLAYER_OUTLINE,
    COLOR_PLAYER_STAR,
    PLAYER_HIT_FLASH_DURATION,
    PLAYER_INVULN_DURATION,
    PLAYER_MAX_HP,
    PLAYER_MUZZLE_OFFSET,
    PLAYER_RECOIL_DISTANCE,
    PLAYER_RECOIL_RECOVERY,
    PLAYER_SPEED,
)


class Player:
    def __init__(self, position: tuple[float, float]) -> None:
        self.position = pygame.Vector2(position)
        self.body_angle = -90.0
        self.turret_angle = -90.0
        self.radius = 27
        self.recoil = 0.0
        self.max_hp = PLAYER_MAX_HP
        self.hp = PLAYER_MAX_HP
        self.alive = True
        self.invulnerability_timer = 0.0
        self.hit_flash_timer = 0.0
        self.damage_taken = 0.0
        self.damage_reduction = 0.0
        self.move_speed_mult = 1.0
        self.magnet_range_mult = 1.0

    def reset(self, position: tuple[float, float]) -> None:
        self.position.update(position)
        self.body_angle = -90.0
        self.turret_angle = -90.0
        self.recoil = 0.0
        self.max_hp = PLAYER_MAX_HP
        self.hp = PLAYER_MAX_HP
        self.alive = True
        self.invulnerability_timer = 0.0
        self.hit_flash_timer = 0.0
        self.damage_taken = 0.0
        self.damage_reduction = 0.0
        self.move_speed_mult = 1.0
        self.magnet_range_mult = 1.0

    def update(
        self,
        dt: float,
        movement: pygame.Vector2,
        aim_position: pygame.Vector2,
        arena: pygame.Rect,
    ) -> None:
        if movement.length_squared() > 0:
            self.position += movement * (PLAYER_SPEED * self.move_speed_mult) * dt
            self.body_angle = math.degrees(math.atan2(movement.y, movement.x))

        self.position.x = max(arena.left + self.radius, min(arena.right - self.radius, self.position.x))
        self.position.y = max(arena.top + self.radius, min(arena.bottom - self.radius, self.position.y))

        aim = aim_position - self.position
        if aim.length_squared() > 0:
            self.turret_angle = math.degrees(math.atan2(aim.y, aim.x))

        self.recoil = max(0.0, self.recoil - PLAYER_RECOIL_RECOVERY * dt)
        self.invulnerability_timer = max(0.0, self.invulnerability_timer - dt)
        self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

    def take_damage(self, damage: float) -> bool:
        if not self.alive or self.invulnerability_timer > 0:
            return False
        reduced = max(0.0, damage * (1.0 - self.damage_reduction))
        self.hp = max(0.0, self.hp - reduced)
        self.invulnerability_timer = PLAYER_INVULN_DURATION
        self.hit_flash_timer = PLAYER_HIT_FLASH_DURATION
        self.damage_taken += reduced
        if self.hp <= 0:
            self.alive = False
        return True

    def heal(self, amount: float) -> None:
        if not self.alive:
            return
        self.hp = min(self.max_hp, self.hp + max(0.0, amount))

    @property
    def invulnerable(self) -> bool:
        return self.invulnerability_timer > 0

    def turret_direction(self) -> pygame.Vector2:
        return pygame.Vector2(1, 0).rotate(self.turret_angle)

    def muzzle_position(self) -> pygame.Vector2:
        return self.position + self.turret_direction() * (PLAYER_MUZZLE_OFFSET - self.recoil)

    def apply_recoil(self) -> None:
        self.recoil = PLAYER_RECOIL_DISTANCE

    @staticmethod
    def _rotated_points(
        center: pygame.Vector2,
        points: list[tuple[float, float]],
        angle: float,
    ) -> list[pygame.Vector2]:
        return [center + pygame.Vector2(point).rotate(angle) for point in points]

    def draw(self, surface: pygame.Surface) -> None:
        if not self.alive:
            return
        center = self.position
        if self.invulnerable:
            self._draw_invuln_glow(surface)
        body = self._rotated_points(center, [(-28, -20), (28, -20), (33, 0), (28, 20), (-28, 20), (-33, 0)], self.body_angle)
        pygame.draw.polygon(surface, COLOR_PLAYER_BODY, body)
        pygame.draw.polygon(surface, COLOR_PLAYER_OUTLINE, body, 3)

        forward = pygame.Vector2(1, 0).rotate(self.body_angle)
        side = forward.rotate(90)
        for offset in (-20, 20):
            track_center = center + side * offset
            pygame.draw.line(surface, COLOR_PLAYER_BODY_DARK, track_center - forward * 22, track_center + forward * 22, 7)

        barrel_direction = self.turret_direction()
        barrel_end = center + barrel_direction * (42 - self.recoil)
        pygame.draw.line(surface, COLOR_PLAYER_ACCENT, center, barrel_end, 9)
        pygame.draw.circle(surface, COLOR_PLAYER_BODY, center, 17)
        pygame.draw.circle(surface, COLOR_PLAYER_OUTLINE, center, 17, 2)
        pygame.draw.circle(surface, COLOR_PLAYER_STAR, barrel_end + barrel_direction, 5)

        if self.hit_flash_timer > 0:
            progress = self.hit_flash_timer / PLAYER_HIT_FLASH_DURATION
            tint = pygame.Surface((self.radius * 2 + 24, self.radius * 2 + 24), pygame.SRCALPHA)
            center_tint = (tint.get_width() // 2, tint.get_height() // 2)
            pygame.draw.circle(tint, (255, 196, 205, int(120 * progress)), center_tint, self.radius + 6)
            surface.blit(tint, (round(self.position.x - center_tint[0]), round(self.position.y - center_tint[1])))

    def _draw_invuln_glow(self, surface: pygame.Surface) -> None:
        glow = pygame.Surface((self.radius * 2 + 40, self.radius * 2 + 40), pygame.SRCALPHA)
        center_glow = (glow.get_width() // 2, glow.get_height() // 2)
        pygame.draw.circle(glow, (255, 250, 235, 70), center_glow, self.radius + 10)
        surface.blit(glow, (round(self.position.x - center_glow[0]), round(self.position.y - center_glow[1])))
