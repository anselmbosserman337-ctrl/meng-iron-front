"""Pause overlay."""

from collections.abc import Callable

import pygame

from game.settings import COLOR_MUTED, COLOR_TEXT, SCREEN_HEIGHT, SCREEN_WIDTH
from ui.widgets import Button


class PauseMenu:
    def __init__(self, resume_action: Callable[[], None], menu_action: Callable[[], None]) -> None:
        self.title_font = pygame.font.Font(None, 64)
        self.button_font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 20)
        self.buttons = [
            Button("RESUME", (SCREEN_WIDTH // 2, 390), (280, 56), resume_action),
            Button("MAIN MENU", (SCREEN_WIDTH // 2, 462), (280, 56), menu_action),
        ]

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            button.update(dt, mouse_position)

    def handle_click(self, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            if button.handle_click(mouse_position):
                break

    def draw(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 5, 15, 220))
        surface.blit(overlay, (0, 0))
        title = self.title_font.render("MISSION PAUSED", True, COLOR_TEXT)
        tip = self.small_font.render("ESC TO RESUME // MENG PROTOCOL STANDBY", True, COLOR_MUTED)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 265)))
        surface.blit(tip, tip.get_rect(center=(SCREEN_WIDTH // 2, 315)))
        for button in self.buttons:
            button.draw(surface, self.button_font)
