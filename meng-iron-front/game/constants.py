"""Shared enums and immutable values."""

from enum import Enum, auto


class GameState(Enum):
    MAIN_MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    UPGRADE_SELECT = auto()
    MISSION_COMPLETE = auto()
