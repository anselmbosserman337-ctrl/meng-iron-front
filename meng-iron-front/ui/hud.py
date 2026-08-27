"""Prototype arena and debug HUD drawing."""

import pygame

from entities.enemy import EnemyType
from game.settings import (
    COLOR_CORAL,
    COLOR_GRID,
    COLOR_HP_BACKGROUND,
    COLOR_HP_FILL,
    COLOR_HP_LOW,
    COLOR_INK_BROWN,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_STICKER_WHITE,
    COLOR_TEXT,
    COLOR_XP_BACKGROUND,
    COLOR_XP_FILL,
)


class Hud:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 23)
        self.small_font = pygame.font.Font(None, 19)

    def draw_arena_labels(self, surface: pygame.Surface, arena: pygame.Rect, score: int = 0, kills: int = 0) -> None:
        label = self.font.render("PAPER GARDEN", True, COLOR_TEXT)
        pilot = self.small_font.render("MENG // MISSION 01", True, COLOR_PRIMARY)
        score_text = self.font.render(f"SCORE {score:05d}   KILLS {kills:02d}", True, COLOR_TEXT)
        surface.blit(label, (arena.left, 42))
        surface.blit(pilot, (arena.right - pilot.get_width(), 47))
        surface.blit(score_text, score_text.get_rect(midtop=(arena.centerx, 42)))

    def draw_wave_info(
        self,
        surface: pygame.Surface,
        wave_number: int,
        total_waves: int,
        wave_subtitle: str,
        enemies_left: int,
        top_right: tuple[int, int],
    ) -> None:
        x, y = top_right
        wave_text = self.font.render(f"WAVE {wave_number} / {total_waves}", True, COLOR_TEXT)
        surface.blit(wave_text, (x - wave_text.get_width(), y))
        sub_text = self.small_font.render(wave_subtitle, True, COLOR_CORAL)
        surface.blit(sub_text, (x - sub_text.get_width(), y + 30))
        left_text = self.small_font.render(f"ENEMIES LEFT  {enemies_left:02d}", True, COLOR_MUTED)
        surface.blit(left_text, (x - left_text.get_width(), y + 56))

    def draw_boss_hp_bar(
        self,
        surface: pygame.Surface,
        boss_name: str,
        hp_ratio: float,
        top_center: tuple[int, int],
    ) -> None:
        cx, y = top_center
        width = 560
        height = 26
        panel = pygame.Rect(int(cx - width / 2), y, width, height)
        pygame.draw.rect(surface, COLOR_HP_BACKGROUND, panel, border_radius=13)
        pygame.draw.rect(surface, COLOR_STICKER_WHITE, panel, 3, border_radius=13)
        ratio = max(0.0, min(1.0, hp_ratio))
        fill = panel.inflate(-6, -6)
        fill.width = round((width - 12) * ratio)
        if fill.width > 0:
            pygame.draw.rect(surface, COLOR_CORAL, fill, border_radius=9)
        name = self.small_font.render(boss_name, True, COLOR_INK_BROWN)
        surface.blit(name, name.get_rect(midbottom=(cx, y - 6)))

    def draw_hp_bar(self, surface: pygame.Surface, hp: float, max_hp: float, top_left: tuple[int, int]) -> None:
        x, y = top_left
        width = 244
        height = 22
        ratio = max(0.0, min(1.0, hp / max_hp)) if max_hp else 0.0
        panel = pygame.Rect(x, y, width, height)
        pygame.draw.rect(surface, COLOR_HP_BACKGROUND, panel, border_radius=11)
        pygame.draw.rect(surface, COLOR_STICKER_WHITE, panel, 3, border_radius=11)
        fill = panel.inflate(-6, -6)
        fill.width = round((width - 12) * ratio)
        fill_color = COLOR_HP_LOW if ratio <= 0.3 else COLOR_HP_FILL
        if fill.width > 0:
            pygame.draw.rect(surface, fill_color, fill, border_radius=8)
        self._draw_heart(surface, x + 16, y + height // 2, 6)
        label = self.font.render("HP", True, COLOR_INK_BROWN)
        surface.blit(label, (x + 26, y - 20))
        value = self.small_font.render(f"{int(hp):3d} / {int(max_hp):3d}", True, COLOR_TEXT)
        surface.blit(value, (x + width - value.get_width(), y - 19))

    @staticmethod
    def _draw_heart(surface: pygame.Surface, cx: int, cy: int, size: int) -> None:
        pygame.draw.circle(surface, (255, 138, 158), (cx - size // 2, cy - size // 3), size // 2)
        pygame.draw.circle(surface, (255, 138, 158), (cx + size // 2, cy - size // 3), size // 2)
        pygame.draw.polygon(
            surface,
            (255, 138, 158),
            [(cx - size, cy), (cx + size, cy), (cx, cy + size + 1)],
        )

    def draw_xp_bar(
        self,
        surface: pygame.Surface,
        level: int,
        xp: float,
        xp_to_next: float,
        top_left: tuple[int, int],
    ) -> None:
        x, y = top_left
        width = 244
        height = 14
        ratio = max(0.0, min(1.0, xp / xp_to_next)) if xp_to_next else 0.0
        panel = pygame.Rect(x, y, width, height)
        pygame.draw.rect(surface, COLOR_XP_BACKGROUND, panel, border_radius=7)
        pygame.draw.rect(surface, COLOR_STICKER_WHITE, panel, 2, border_radius=7)
        fill = panel.inflate(-4, -4)
        fill.width = round((width - 8) * ratio)
        if fill.width > 0:
            pygame.draw.rect(surface, COLOR_XP_FILL, fill, border_radius=5)
        label = self.small_font.render(f"LV {level}", True, COLOR_TEXT)
        surface.blit(label, (x, y - 19))

    def draw_debug(
        self,
        surface: pygame.Surface,
        fps: float,
        state: str,
        player_position: pygame.Vector2,
        active_projectiles: int,
        projectile_pool_size: int,
        weapon_cooldown: float,
        turret_angle: float,
        active_enemies: int = 0,
        enemy_pool_size: int = 0,
        spawn_cooldown: float = 0.0,
        enemy_counts: dict[EnemyType, int] | None = None,
        collision_checks: int = 0,
        player_hp: float = 0.0,
        player_invuln: bool = False,
        active_enemy_projectiles: int = 0,
        enemy_shots_fired: int = 0,
        player_damage_taken: float = 0.0,
        contact_events: int = 0,
    ) -> None:
        panel = pygame.Rect(62, 118, 300, 474)
        pygame.draw.rect(surface, (8, 13, 28), panel)
        pygame.draw.rect(surface, COLOR_GRID, panel, 1)
        counts = enemy_counts or {}
        lines = [
            f"FPS: {fps:5.1f}",
            f"STATE: {state}",
            f"PLAYER X: {player_position.x:7.1f}",
            f"PLAYER Y: {player_position.y:7.1f}",
            f"ACTIVE PROJECTILES: {active_projectiles}",
            f"PROJECTILE POOL: {projectile_pool_size}",
            f"WEAPON COOLDOWN: {weapon_cooldown:0.3f}",
            f"TURRET ANGLE: {turret_angle:7.1f}",
            f"PLAYER HP: {player_hp:6.1f}",
            f"PLAYER INVULN: {'YES' if player_invuln else 'NO'}",
            f"ACTIVE ENEMIES: {active_enemies}",
            f"ENEMY POOL: {enemy_pool_size}",
            f"ENEMY PROJECTILES: {active_enemy_projectiles}",
            f"ENEMY SHOTS FIRED: {enemy_shots_fired}",
            f"PLAYER DMG TAKEN: {player_damage_taken:6.1f}",
            f"CONTACT EVENTS: {contact_events}",
            f"SPAWN COOLDOWN: {spawn_cooldown:0.2f}",
            f"SCOUT: {counts.get(EnemyType.SCOUT, 0)}",
            f"STRIKER: {counts.get(EnemyType.STRIKER, 0)}",
            f"HEAVY: {counts.get(EnemyType.HEAVY, 0)}",
            f"COLLISION CHECKS: {collision_checks}",
        ]
        for index, line in enumerate(lines):
            text = self.small_font.render(line, True, COLOR_MUTED)
            surface.blit(text, (panel.x + 12, panel.y + 9 + index * 21))
