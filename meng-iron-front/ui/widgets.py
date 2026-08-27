"""Reusable lightweight UI widgets — scrapbook / paper-garden style.

Every button is drawn on a cream paper panel with a pastel ink border and a
little piece of tape, so the main menu, pause, game-over and mission-complete
screens all share one visual language.
"""

from collections.abc import Callable

import pygame

from game.settings import (
    COLOR_BTN_INK,
    COLOR_BTN_PAPER,
    COLOR_BTN_PAPER_HOVER,
    COLOR_BTN_TAPE,
)


class Button:
    def __init__(
        self,
        label: str,
        center: tuple[int, int],
        size: tuple[int, int],
        action: Callable[[], None],
        accent: tuple[int, int, int] | None = None,
    ) -> None:
        self.label = label
        self.base_rect = pygame.Rect(0, 0, *size)
        self.base_rect.center = center
        self.action = action
        self.accent = accent or COLOR_BTN_INK
        self.hover_amount = 0.0

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        target = 1.0 if self.base_rect.collidepoint(mouse_position) else 0.0
        self.hover_amount += (target - self.hover_amount) * min(1.0, dt * 12)

    def handle_click(self, mouse_position: pygame.Vector2) -> bool:
        if self.base_rect.collidepoint(mouse_position):
            self.action()
            return True
        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        grow = int(self.hover_amount * 6)
        rect = self.base_rect.inflate(grow, grow)
        paper = tuple(
            min(255, COLOR_BTN_PAPER[i] + int((COLOR_BTN_PAPER_HOVER[i] - COLOR_BTN_PAPER[i]) * self.hover_amount))
            for i in range(3)
        )
        # soft paper shadow
        shadow = rect.move(4, 6)
        pygame.draw.rect(surface, (214, 206, 186), shadow, border_radius=12)
        # paper body + ink border
        pygame.draw.rect(surface, paper, rect, border_radius=12)
        pygame.draw.rect(surface, self.accent, rect, 2, border_radius=12)
        # piece of tape across the top
        tape_width = min(int(rect.width * 0.42), 96)
        tape = pygame.Rect(0, 0, tape_width, 15)
        tape.center = (rect.centerx, rect.top)
        pygame.draw.rect(surface, COLOR_BTN_TAPE, tape, border_radius=3)
        # label
        text = font.render(self.label, True, COLOR_BTN_INK)
        surface.blit(text, text.get_rect(center=rect.center))
