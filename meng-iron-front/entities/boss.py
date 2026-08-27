"""THE ERASER KING — Paper Garden mini-boss.

A single large, slow, cute eraser-tank boss that reuses the existing
projectile pool for its three attack patterns (Triple Shot, Star Burst,
Heavy Shot) and a lightweight Phase 2. It is intentionally built on top of
the same collision / projectile / feedback systems as the regular enemies
rather than a separate engine.
"""

from __future__ import annotations

import math

import pygame

from game.settings import (
    BOSS_ATTACK_INTERVAL,
    BOSS_CONTACT_DAMAGE,
    BOSS_ENTRANCE_TARGET_OFFSET,
    BOSS_HEAVY_DAMAGE,
    BOSS_HEAVY_LIFETIME,
    BOSS_HEAVY_RADIUS,
    BOSS_HEAVY_SPEED,
    BOSS_HEAVY_WINDUP,
    BOSS_HP,
    BOSS_PHASE2_INTERVAL_MULT,
    BOSS_PHASE2_THRESHOLD,
    BOSS_RADIUS,
    BOSS_SPEED,
    BOSS_STAR_COUNT,
    BOSS_STAR_DAMAGE,
    BOSS_STAR_LIFETIME,
    BOSS_STAR_RADIUS,
    BOSS_STAR_SPEED,
    BOSS_TRIPLE_DAMAGE,
    BOSS_TRIPLE_LIFETIME,
    BOSS_TRIPLE_RADIUS,
    BOSS_TRIPLE_SPEED,
    COLOR_INK_BROWN,
    COLOR_STICKER_WHITE,
)
from systems.projectile_pool import ProjectilePool

# Cyclic attack pattern. "GAP" is a deliberate pause between attacks.
_ATTACK_PATTERN = ("TRIPLE", "GAP", "STAR", "GAP", "HEAVY", "GAP")


class BossEnemy:
    def __init__(self) -> None:
        self.position = pygame.Vector2()
        self.velocity = pygame.Vector2()
        self.direction = pygame.Vector2(0, 1)
        self.radius = BOSS_RADIUS
        self.max_hp = BOSS_HP
        self.hp = BOSS_HP
        self.speed = BOSS_SPEED
        self.active = False
        self.state = "ENTERING"  # ENTERING | ACTIVE | DEAD
        self.ai_time = 0.0
        self.action_timer = 0.0
        self.pattern_index = 0
        self.charging = False
        self.charge_timer = 0.0
        self.hit_flash_timer = 0.0
        self.death_reported = False
        self.contact_damage = BOSS_CONTACT_DAMAGE
        self._entrance_target = 0.0

    # --- lifecycle -----------------------------------------------------------
    def spawn(self, arena: pygame.Rect) -> None:
        self.position.update(arena.centerx, arena.top - self.radius - 24)
        self.velocity.update(0, 0)
        self.direction.update(0, 1)
        self.max_hp = BOSS_HP
        self.hp = BOSS_HP
        self.active = True
        self.state = "ENTERING"
        self.ai_time = 0.0
        self.action_timer = BOSS_ATTACK_INTERVAL
        self.pattern_index = 0
        self.charging = False
        self.charge_timer = 0.0
        self.hit_flash_timer = 0.0
        self.death_reported = False
        self._entrance_target = arena.top + self.radius + BOSS_ENTRANCE_TARGET_OFFSET

    def deactivate(self) -> None:
        self.active = False

    def take_damage(self, damage: float) -> bool:
        if not self.active or self.state != "ACTIVE":
            return False
        self.hp = max(0.0, self.hp - max(0.0, damage))
        self.hit_flash_timer = 0.12
        died = self.hp <= 0.0
        if died:
            self.state = "DEAD"
        return died

    # --- queries --------------------------------------------------------------
    @property
    def hp_ratio(self) -> float:
        return self.hp / self.max_hp if self.max_hp else 0.0

    @property
    def in_phase2(self) -> bool:
        return self.state == "ACTIVE" and self.hp_ratio <= BOSS_PHASE2_THRESHOLD

    def consume_defeat(self) -> bool:
        """Return True exactly once when the boss has just died."""
        if self.state == "DEAD" and not self.death_reported:
            self.death_reported = True
            return True
        return False

    # --- update ---------------------------------------------------------------
    def update(self, dt: float, player_position: pygame.Vector2, arena: pygame.Rect, projectiles: ProjectilePool) -> None:
        if not self.active or self.state == "DEAD":
            return
        self.ai_time += dt
        self.hit_flash_timer = max(0.0, self.hit_flash_timer - dt)

        if self.state == "ENTERING":
            self._update_entrance(dt)
            return

        self._move(dt, player_position, arena)
        self._update_attacks(dt, player_position, projectiles)

    def _update_entrance(self, dt: float) -> None:
        target = pygame.Vector2(self.position.x, self._entrance_target)
        to_target = target - self.position
        distance = to_target.length()
        step = self.speed * 1.4 * dt
        if distance <= step:
            self.position.update(target)
            self.state = "ACTIVE"
            self.action_timer = BOSS_ATTACK_INTERVAL
            return
        self.position += to_target.normalize() * step

    def _move(self, dt: float, player_position: pygame.Vector2, arena: pygame.Rect) -> None:
        to_player = player_position - self.position
        distance = to_player.length()
        desired = to_player.normalize() if distance else pygame.Vector2(0, 1)
        # Keep a comfortable stand-off distance so the boss hovers rather than bodying the player.
        if distance < 220.0:
            desired = -desired
        elif distance < 320.0:
            desired = (desired + desired.rotate(90) * 0.4).normalize()
        desired = self.direction.lerp(desired, min(1.0, dt * 0.9))
        if desired.length_squared():
            desired = desired.normalize()
        self.direction.update(desired)
        self.position += self.direction * self.speed * dt
        self.position.x = max(arena.left + self.radius, min(arena.right - self.radius, self.position.x))
        self.position.y = max(arena.top + self.radius, min(arena.bottom - self.radius, self.position.y))

    def _update_attacks(self, dt: float, player_position: pygame.Vector2, projectiles: ProjectilePool) -> None:
        if self.charging:
            self.charge_timer -= dt
            if self.charge_timer <= 0:
                self._fire_heavy(player_position, projectiles)
                self.charging = False
                self._advance_pattern()
            return
        self.action_timer -= dt
        if self.action_timer > 0:
            return
        action = _ATTACK_PATTERN[self.pattern_index]
        if action == "TRIPLE":
            self._fire_triple(player_position, projectiles)
        elif action == "STAR":
            self._fire_star_burst(projectiles)
        elif action == "HEAVY":
            self.charging = True
            self.charge_timer = BOSS_HEAVY_WINDUP
            return
        self._advance_pattern()

    def _advance_pattern(self) -> None:
        self.pattern_index = (self.pattern_index + 1) % len(_ATTACK_PATTERN)
        interval = BOSS_ATTACK_INTERVAL * (BOSS_PHASE2_INTERVAL_MULT if self.in_phase2 else 1.0)
        self.action_timer = interval

    # --- attacks --------------------------------------------------------------
    def _fire_triple(self, player_position: pygame.Vector2, projectiles: ProjectilePool) -> None:
        base_angle = math.degrees(math.atan2(player_position.y - self.position.y, player_position.x - self.position.x))
        for offset in (-15.0, 0.0, 15.0):
            direction = pygame.Vector2(1, 0).rotate(base_angle + offset)
            muzzle = self.position + direction * (self.radius + 10)
            projectiles.acquire(
                muzzle,
                direction,
                BOSS_TRIPLE_SPEED,
                BOSS_TRIPLE_DAMAGE,
                BOSS_TRIPLE_LIFETIME,
                BOSS_TRIPLE_RADIUS,
                "ENEMY",
            )

    def _fire_star_burst(self, projectiles: ProjectilePool) -> None:
        count = BOSS_STAR_COUNT
        for index in range(count):
            angle = index * (360.0 / count)
            direction = pygame.Vector2(1, 0).rotate(angle)
            muzzle = self.position + direction * (self.radius + 8)
            projectiles.acquire(
                muzzle,
                direction,
                BOSS_STAR_SPEED,
                BOSS_STAR_DAMAGE,
                BOSS_STAR_LIFETIME,
                BOSS_STAR_RADIUS,
                "ENEMY",
            )

    def _fire_heavy(self, player_position: pygame.Vector2, projectiles: ProjectilePool) -> None:
        direction = (player_position - self.position).normalize() if player_position.distance_squared_to(self.position) else pygame.Vector2(0, 1)
        muzzle = self.position + direction * (self.radius + 14)
        projectiles.acquire(
            muzzle,
            direction,
            BOSS_HEAVY_SPEED,
            BOSS_HEAVY_DAMAGE,
            BOSS_HEAVY_LIFETIME,
            BOSS_HEAVY_RADIUS,
            "ENEMY",
        )

    # --- draw -----------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        center = self.position
        r = self.radius
        body_color = (255, 246, 222) if self.hit_flash_timer > 0 else (255, 196, 176)
        if self.in_phase2:
            body_color = (255, 170, 150)

        # White sticker outline (big).
        pygame.draw.circle(surface, COLOR_STICKER_WHITE, center, r + 10)
        # Eraser body.
        pygame.draw.circle(surface, body_color, center, r + 4)
        pygame.draw.circle(surface, COLOR_INK_BROWN, center, r + 4, 3)

        # Cute crown on top.
        crown_y = center.y - r - 2
        crown_points = [
            (center.x - r * 0.5, crown_y + 14),
            (center.x - r * 0.5, crown_y),
            (center.x - r * 0.25, crown_y + 9),
            (center.x, crown_y - 2),
            (center.x + r * 0.25, crown_y + 9),
            (center.x + r * 0.5, crown_y),
            (center.x + r * 0.5, crown_y + 14),
        ]
        pygame.draw.polygon(surface, (255, 214, 120), crown_points)
        pygame.draw.polygon(surface, COLOR_INK_BROWN, crown_points, 2)

        # Little face.
        eye_offset = r * 0.34
        eye_y = center.y - r * 0.1
        for sign in (-1, 1):
            pygame.draw.circle(surface, COLOR_INK_BROWN, (center.x + sign * eye_offset, eye_y), max(4, r // 9))
        mouth = pygame.Rect(0, 0, int(r * 0.5), int(r * 0.28))
        mouth.center = (center.x, center.y + r * 0.32)
        pygame.draw.arc(surface, COLOR_INK_BROWN, mouth, math.radians(20), math.radians(160), 3)

        # Heavy-shot windup telegraph.
        if self.charging:
            progress = 1.0 - max(0.0, self.charge_timer) / BOSS_HEAVY_WINDUP
            ring_radius = round(r + 14 + progress * 26)
            pygame.draw.circle(surface, (255, 176, 120), center, ring_radius, 4)
            pygame.draw.circle(surface, (255, 224, 134), center, ring_radius - 6, 2)
