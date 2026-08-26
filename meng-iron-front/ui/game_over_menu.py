"""Defeat screen with final mission stats and recovery options."""

from collections.abc import Callable

import pygame

from game.settings import COLOR_ACCENT, COLOR_MUTED, COLOR_PRIMARY, COLOR_TEXT, SCREEN_HEIGHT, SCREEN_WIDTH
from ui.widgets import Button


class GameOverMenu:
    def __init__(self, retry_action: Callable[[], None], menu_action: Callable[[], None]) -> None:
        self.title_font = pygame.font.Font(None, 82)
        self.subtitle_font = pygame.font.Font(None, 30)
        self.stat_font = pygame.font.Font(None, 34)
        self.small_font = pygame.font.Font(None, 20)
        self.buttons = [
            Button("RETRY", (SCREEN_WIDTH // 2 - 170, 506), (300, 58), retry_action),
            Button("MAIN MENU", (SCREEN_WIDTH // 2 + 170, 506), (300, 58), menu_action),
        ]

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            button.update(dt, mouse_position)

    def handle_click(self, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            if button.handle_click(mouse_position):
                break

    def draw(self, surface: pygame.Surface, score: int, kills: int, damage_taken: int) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 5, 15, 228))
        surface.blit(overlay, (0, 0))

        title = self.title_font.render("MISSION FAILED", True, (255, 121, 131))
        subtitle = self.subtitle_font.render("COMMANDER MENG", True, COLOR_TEXT)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 196)))
        surface.blit(subtitle, subtitle.get_rect(center=(SCREEN_WIDTH // 2, 256)))

        stats = [
            ("SCORE", f"{score:06d}"),
            ("KILLS", f"{kills:03d}"),
            ("DAMAGE TAKEN", f"{damage_taken:04d}"),
        ]
        for index, (label, value) in enumerate(stats):
            y = 330 + index * 50
            label_text = self.small_font.render(label, True, COLOR_MUTED)
            value_text = self.stat_font.render(value, True, COLOR_TEXT)
            surface.blit(label_text, label_text.get_rect(midright=(SCREEN_WIDTH // 2 - 30, y + 8)))
            surface.blit(value_text, value_text.get_rect(midleft=(SCREEN_WIDTH // 2 + 30, y)))

        tip = self.small_font.render("MENG PROTOCOL // REGROUP AND REDEPLOY", True, COLOR_ACCENT)
        surface.blit(tip, tip.get_rect(center=(SCREEN_WIDTH // 2, 470)))

        for button in self.buttons:
            button.draw(surface, self.stat_font)
