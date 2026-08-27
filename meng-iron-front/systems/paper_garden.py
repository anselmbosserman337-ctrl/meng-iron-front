"""Paper Garden background — a cartoon scrapbook page rendered procedurally.

Pre-renders a static cream-paper surface (grid, pastel accents, doodles) so the
arena reads as a giant journal page rather than a military grid. Used as a
zero-asset fallback; if real map art is later added it can replace this surface.
"""

import math

import pygame

from game.settings import (
    COLOR_CORAL,
    COLOR_DOODLE_FLOWER,
    COLOR_DOODLE_FLOWER_CENTER,
    COLOR_DOODLE_LEAF,
    COLOR_INK_BROWN,
    COLOR_PAPER,
    COLOR_PAPER_EDGE,
    COLOR_PAPER_GRID,
    COLOR_PAPER_GRID_PINK,
    COLOR_PAPER_MARGIN,
    COLOR_PENCIL_BODY,
    COLOR_PENCIL_TIP,
    COLOR_STAR_DRAW,
    COLOR_STICKER_WHITE,
    COLOR_TAPE,
    COLOR_TAPE_BLUE,
)


class PaperGarden:
    def __init__(self, width: int, height: int, arena: pygame.Rect) -> None:
        self.width = width
        self.height = height
        self.arena = arena
        self.surface = self._build()

    def _build(self) -> pygame.Surface:
        surface = pygame.Surface((self.width, self.height))
        # Soft paper margin outside the arena.
        surface.fill(COLOR_PAPER_MARGIN)
        self._draw_margin_decor(surface)

        # Cream paper playfield.
        pygame.draw.rect(surface, COLOR_PAPER, self.arena)
        pygame.draw.rect(surface, COLOR_PAPER_EDGE, self.arena.inflate(-6, -6), 2)

        self._draw_grid(surface)
        self._draw_arena_doodles(surface)

        # Hand-drawn scrapbook border.
        pygame.draw.rect(surface, COLOR_CORAL, self.arena, 5, border_radius=8)
        pygame.draw.rect(surface, COLOR_INK_BROWN, self.arena, 2, border_radius=8)
        return surface

    def _draw_grid(self, surface: pygame.Surface) -> None:
        step = 48
        for x_pos in range(self.arena.left, self.arena.right, step):
            color = COLOR_PAPER_GRID_PINK if ((x_pos - self.arena.left) // step) % 4 == 0 else COLOR_PAPER_GRID
            pygame.draw.line(surface, color, (x_pos, self.arena.top), (x_pos, self.arena.bottom))
        for y_pos in range(self.arena.top, self.arena.bottom, step):
            color = COLOR_PAPER_GRID_PINK if ((y_pos - self.arena.top) // step) % 4 == 0 else COLOR_PAPER_GRID
            pygame.draw.line(surface, color, (self.arena.left, y_pos), (self.arena.right, y_pos))

    def _draw_arena_doodles(self, surface: pygame.Surface) -> None:
        # A few sparse, low-contrast doodles so the page feels hand-made without
        # competing with the tanks. Kept near the edges of the playfield.
        corners = [
            (self.arena.left + 70, self.arena.top + 60),
            (self.arena.right - 70, self.arena.top + 60),
            (self.arena.left + 70, self.arena.bottom - 60),
            (self.arena.right - 70, self.arena.bottom - 60),
        ]
        for corner in corners:
            self._flower(surface, corner, 16)
        stars = [
            (self.arena.left + 160, self.arena.top + 40),
            (self.arena.right - 160, self.arena.top + 40),
            (self.arena.centerx, self.arena.bottom - 34),
        ]
        for star in stars:
            self._star(surface, star, 11, COLOR_STAR_DRAW)

    def _draw_margin_decor(self, surface: pygame.Surface) -> None:
        # Tape strips in the outer corners.
        tape_spots = [
            (40, 30, -12),
            (self.width - 40, 30, 12),
            (40, self.height - 30, 10),
            (self.width - 40, self.height - 30, -10),
        ]
        for x_pos, y_pos, angle in tape_spots:
            self._tape(surface, x_pos, y_pos, angle)
        # A pencil resting along the bottom margin.
        self._pencil(surface, self.width // 2, self.height - 26)
        # Faint dotted texture in the margins.
        for x_pos in range(0, self.width, 26):
            for y_pos in range(0, self.height, 26):
                if self.arena.collidepoint(x_pos, y_pos):
                    continue
                pygame.draw.circle(surface, (0, 0, 0, 12) if False else (210, 205, 188), (x_pos, y_pos), 1)

    @staticmethod
    def _flower(surface: pygame.Surface, center: tuple[float, float], radius: float) -> None:
        for index in range(5):
            angle = index * 72
            petal = pygame.Vector2(center) + pygame.Vector2(1, 0).rotate(angle) * radius
            pygame.draw.circle(surface, COLOR_DOODLE_FLOWER, (int(petal.x), int(petal.y)), int(radius // 2 + 2))
        pygame.draw.circle(surface, COLOR_DOODLE_FLOWER_CENTER, center, int(radius // 2 + 1))

    @staticmethod
    def _star(surface: pygame.Surface, center: tuple[float, float], radius: float, color: tuple[int, int, int]) -> None:
        points = []
        for index in range(10):
            angle = -math.pi / 2 + index * math.pi / 5
            point_radius = radius if index % 2 == 0 else radius * 0.45
            points.append((center[0] + math.cos(angle) * point_radius, center[1] + math.sin(angle) * point_radius))
        pygame.draw.polygon(surface, color, points)

    @staticmethod
    def _tape(surface: pygame.Surface, x: int, y: int, angle: float) -> None:
        tape = pygame.Surface((110, 34), pygame.SRCALPHA)
        pygame.draw.rect(tape, COLOR_TAPE, (0, 0, 110, 34))
        pygame.draw.rect(tape, COLOR_TAPE_BLUE, (0, 22, 110, 12))
        rotated = pygame.transform.rotate(tape, angle)
        surface.blit(rotated, (x - rotated.get_width() // 2, y - rotated.get_height() // 2))

    @staticmethod
    def _pencil(surface: pygame.Surface, x: int, y: int) -> None:
        body = pygame.Rect(x - 90, y - 7, 180, 14)
        pygame.draw.rect(surface, COLOR_PENCIL_BODY, body, border_radius=4)
        pygame.draw.rect(surface, COLOR_INK_BROWN, body, 2, border_radius=4)
        tip_points = [(body.right, body.top), (body.right + 22, y), (body.right, body.bottom)]
        pygame.draw.polygon(surface, COLOR_PENCIL_TIP, tip_points)
        pygame.draw.polygon(surface, COLOR_STICKER_WHITE, [(body.right + 14, y - 4), (body.right + 22, y), (body.right + 14, y + 4)])
