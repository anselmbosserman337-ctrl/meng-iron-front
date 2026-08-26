"""Reusable lightweight UI widgets."""

from collections.abc import Callable

import pygame

from game.settings import COLOR_ACCENT, COLOR_PANEL, COLOR_PRIMARY, COLOR_TEXT


class Button:
    def __init__(self, label: str, center: tuple[int, int], size: tuple[int, int], action: Callable[[], None]) -> None:
        self.label = label
        self.base_rect = pygame.Rect(0, 0, *size)
        self.base_rect.center = center
        self.action = action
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
        grow = int(self.hover_amount * 7)
        rect = self.base_rect.inflate(grow, grow)
        panel_color = tuple(min(255, component + int(self.hover_amount * 18)) for component in COLOR_PANEL)
        border = COLOR_ACCENT if self.hover_amount > 0.2 else COLOR_PRIMARY
        pygame.draw.rect(surface, panel_color, rect, border_radius=4)
        pygame.draw.rect(surface, border, rect, 2, border_radius=4)
        pygame.draw.line(surface, border, rect.topleft, (rect.left + 30, rect.top), 4)
        text = font.render(self.label, True, COLOR_TEXT)
        surface.blit(text, text.get_rect(center=rect.center))
