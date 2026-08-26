"""Main menu presentation and interaction."""

import math
from collections.abc import Callable

import pygame

from game.settings import COLOR_ACCENT, COLOR_GRID, COLOR_MUTED, COLOR_PRIMARY, COLOR_TEXT, SCREEN_HEIGHT, SCREEN_WIDTH
from ui.widgets import Button


class MainMenu:
    def __init__(self, start_action: Callable[[], None], exit_action: Callable[[], None]) -> None:
        self.time = 0.0
        self.message = "MENG SYSTEM INITIALIZING..."
        self.title_font = pygame.font.Font(None, 100)
        self.subtitle_font = pygame.font.Font(None, 29)
        self.button_font = pygame.font.Font(None, 27)
        self.small_font = pygame.font.Font(None, 20)
        self.buttons = [
            Button("START MISSION", (SCREEN_WIDTH // 2, 420), (310, 58), start_action),
            Button("SETTINGS", (SCREEN_WIDTH // 2, 495), (310, 58), self._settings),
            Button("EXIT", (SCREEN_WIDTH // 2, 570), (310, 58), exit_action),
        ]

    def _settings(self) -> None:
        self.message = "SETTINGS MODULE // COMING SOON"

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        self.time += dt
        for button in self.buttons:
            button.update(dt, mouse_position)

    def handle_click(self, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            if button.handle_click(mouse_position):
                break

    def draw(self, surface: pygame.Surface) -> None:
        for x_pos in range(0, SCREEN_WIDTH, 64):
            pygame.draw.line(surface, COLOR_GRID, (x_pos, 0), (x_pos, SCREEN_HEIGHT), 1)
        for y_pos in range(0, SCREEN_HEIGHT, 64):
            pygame.draw.line(surface, COLOR_GRID, (0, y_pos), (SCREEN_WIDTH, y_pos), 1)

        for y_pos in range(0, SCREEN_HEIGHT, 6):
            pygame.draw.line(surface, (7, 10, 22), (0, y_pos), (SCREEN_WIDTH, y_pos))

        pulse = (math.sin(self.time * 2.0) + 1.0) * 0.5
        title_color = tuple(int(COLOR_PRIMARY[i] + (COLOR_ACCENT[i] - COLOR_PRIMARY[i]) * pulse) for i in range(3))
        title = self.title_font.render("MENG: IRON FRONT", True, title_color)
        subtitle = self.subtitle_font.render("COMMANDER SYSTEM ONLINE", True, COLOR_TEXT)
        identity = self.small_font.render("MENG // COMMANDER AUTHORIZATION: ACTIVE", True, COLOR_MUTED)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 205)))
        surface.blit(subtitle, subtitle.get_rect(center=(SCREEN_WIDTH // 2, 280)))
        surface.blit(identity, identity.get_rect(center=(SCREEN_WIDTH // 2, 322)))
        pygame.draw.line(surface, COLOR_PRIMARY, (380, 345), (900, 345), 2)

        for button in self.buttons:
            button.draw(surface, self.button_font)

        message = self.small_font.render(self.message, True, COLOR_MUTED)
        surface.blit(message, message.get_rect(center=(SCREEN_WIDTH // 2, 650)))
