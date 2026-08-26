"""Prototype arena and debug HUD drawing."""

import pygame

from game.settings import COLOR_GRID, COLOR_MUTED, COLOR_PRIMARY, COLOR_TEXT


class Hud:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 23)
        self.small_font = pygame.font.Font(None, 19)

    def draw_arena_labels(self, surface: pygame.Surface, arena: pygame.Rect) -> None:
        label = self.font.render("PROTOTYPE ARENA", True, COLOR_TEXT)
        pilot = self.small_font.render("PILOT: MENG // SECTOR 00", True, COLOR_PRIMARY)
        surface.blit(label, (arena.left, 42))
        surface.blit(pilot, (arena.right - pilot.get_width(), 47))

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
    ) -> None:
        panel = pygame.Rect(62, 118, 260, 205)
        pygame.draw.rect(surface, (8, 13, 28), panel)
        pygame.draw.rect(surface, COLOR_GRID, panel, 1)
        lines = [
            f"FPS: {fps:5.1f}",
            f"STATE: {state}",
            f"PLAYER X: {player_position.x:7.1f}",
            f"PLAYER Y: {player_position.y:7.1f}",
            f"ACTIVE PROJECTILES: {active_projectiles}",
            f"PROJECTILE POOL: {projectile_pool_size}",
            f"WEAPON COOLDOWN: {weapon_cooldown:0.3f}",
            f"TURRET ANGLE: {turret_angle:7.1f}",
        ]
        for index, line in enumerate(lines):
            text = self.small_font.render(line, True, COLOR_MUTED)
            surface.blit(text, (panel.x + 12, panel.y + 10 + index * 23))
