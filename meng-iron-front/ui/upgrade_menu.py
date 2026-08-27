"""Level-up upgrade selection overlay (Stage 5).

Renders three scrapbook-style upgrade cards over a frozen arena. The player
chooses one with the mouse or the 1 / 2 / 3 keys; the chosen upgrade type is
forwarded through ``choose_action`` so the caller can apply it.
"""

from collections.abc import Callable

import math

import pygame

from game.settings import (
    COLOR_ACCENT,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_STICKER_WHITE,
    COLOR_TEXT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from systems.progression import Rarity, UpgradeDef, UpgradeType

_CARD_WIDTH = 300
_CARD_HEIGHT = 360
_CARD_GAP = 36
_CARD_TOP = 250
_TITLE_COLOR = (255, 246, 222)
_RARITY_COLORS = {
    Rarity.COMMON: (150, 230, 190),
    Rarity.RARE: (255, 196, 120),
}


class UpgradeMenu:
    def __init__(self, choose_action: Callable[[UpgradeType], None]) -> None:
        self.choose_action = choose_action
        self.title_font = pygame.font.Font(None, 80)
        self.card_title_font = pygame.font.Font(None, 33)
        self.card_desc_font = pygame.font.Font(None, 21)
        self.hint_font = pygame.font.Font(None, 22)
        self.small_font = pygame.font.Font(None, 20)
        self.options: list[UpgradeDef] = []
        self.card_rects: list[pygame.Rect] = []
        self.hover_amounts: list[float] = []
        self.pending_count = 1

    def open(self, options: list[UpgradeDef], pending_count: int = 1) -> None:
        self.options = list(options)
        self.pending_count = max(1, pending_count)
        self._layout_cards()

    def _layout_cards(self) -> None:
        count = len(self.options)
        total_width = count * _CARD_WIDTH + max(0, count - 1) * _CARD_GAP
        start_left = (SCREEN_WIDTH - total_width) / 2
        self.card_rects = []
        self.hover_amounts = []
        for index in range(count):
            left = start_left + index * (_CARD_WIDTH + _CARD_GAP)
            rect = pygame.Rect(int(left), _CARD_TOP, _CARD_WIDTH, _CARD_HEIGHT)
            self.card_rects.append(rect)
            self.hover_amounts.append(0.0)

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        for index, rect in enumerate(self.card_rects):
            target = 1.0 if rect.collidepoint(mouse_position) else 0.0
            self.hover_amounts[index] += (target - self.hover_amounts[index]) * min(1.0, dt * 12)

    def select(self, index: int) -> bool:
        if 0 <= index < len(self.options):
            self.choose_action(self.options[index].upgrade_type)
            return True
        return False

    def handle_click(self, mouse_position: pygame.Vector2) -> bool:
        for index, rect in enumerate(self.card_rects):
            if rect.collidepoint(mouse_position):
                return self.select(index)
        return False

    @staticmethod
    def _draw_star(surface: pygame.Surface, center: tuple[float, float], radius: float, color: tuple[int, int, int]) -> None:
        points = []
        for index in range(10):
            angle = -math.pi / 2 + index * math.pi / 5
            point_radius = radius if index % 2 == 0 else radius * 0.45
            points.append((center[0] + math.cos(angle) * point_radius, center[1] + math.sin(angle) * point_radius))
        pygame.draw.polygon(surface, color, points)

    def draw(self, surface: pygame.Surface) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 5, 15, 226))
        surface.blit(overlay, (0, 0))

        title = self.title_font.render("LEVEL UP!", True, _TITLE_COLOR)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 118)))
        banner = self.small_font.render("CHOOSE AN UPGRADE  //  PRESS 1 / 2 / 3 OR CLICK", True, COLOR_MUTED)
        surface.blit(banner, banner.get_rect(center=(SCREEN_WIDTH // 2, 174)))
        if self.pending_count > 1:
            more = self.small_font.render(f"{self.pending_count} LEVEL-UPS READY", True, COLOR_ACCENT)
            surface.blit(more, more.get_rect(center=(SCREEN_WIDTH // 2, 200)))

        for index, option in enumerate(self.options):
            self._draw_card(surface, index, option)

    def _draw_card(self, surface: pygame.Surface, index: int, option: UpgradeDef) -> None:
        rect = self.card_rects[index]
        hover = self.hover_amounts[index]
        grow = int(hover * 8)
        draw_rect = rect.inflate(grow, grow)
        rarity_color = _RARITY_COLORS[option.rarity]
        panel_color = tuple(min(255, component + int(hover * 26)) for component in (14, 21, 42))
        border = tuple(min(255, component + int(hover * 70)) for component in rarity_color)

        pygame.draw.rect(surface, panel_color, draw_rect, border_radius=14)
        pygame.draw.rect(surface, border, draw_rect, 3, border_radius=14)
        # corner star sticker for rarity flavor
        self._draw_star(surface, (draw_rect.right - 30, draw_rect.top + 30), 13, rarity_color)

        title = self.card_title_font.render(option.title, True, COLOR_TEXT)
        surface.blit(title, title.get_rect(center=(draw_rect.centerx, draw_rect.top + 56)))

        rarity_label = self.small_font.render(option.rarity.name, True, rarity_color)
        surface.blit(rarity_label, rarity_label.get_rect(center=(draw_rect.centerx, draw_rect.top + 96)))

        lines = self._wrap(option.description, self.card_desc_font, draw_rect.width - 44)
        for line_index, line in enumerate(lines):
            text = self.card_desc_font.render(line, True, COLOR_STICKER_WHITE)
            surface.blit(text, text.get_rect(center=(draw_rect.centerx, draw_rect.top + 150 + line_index * 28)))

        hint = self.hint_font.render(f"[{index + 1}]", True, COLOR_PRIMARY)
        surface.blit(hint, hint.get_rect(center=(draw_rect.centerx, draw_rect.bottom - 36)))

    @staticmethod
    def _wrap(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.size(candidate)[0] <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
