"""Central project settings."""

from typing import Final

SCREEN_WIDTH: Final = 1280
SCREEN_HEIGHT: Final = 720
FPS: Final = 60
TITLE: Final = "MENG: IRON FRONT"
PLAYER_SPEED: Final = 310.0
DEBUG: Final = True

COLOR_BG: Final = (5, 8, 18)
COLOR_PANEL: Final = (11, 17, 34)
COLOR_GRID: Final = (24, 34, 66)
COLOR_PRIMARY: Final = (89, 110, 255)
COLOR_ACCENT: Final = (126, 78, 255)
COLOR_TEXT: Final = (225, 232, 255)
COLOR_MUTED: Final = (126, 140, 178)
COLOR_WARNING: Final = (255, 73, 100)

ARENA_MARGIN: Final = 48
ARENA_RECT: Final = (ARENA_MARGIN, 100, SCREEN_WIDTH - ARENA_MARGIN * 2, SCREEN_HEIGHT - 148)
