"""Small state coordinator kept independent from rendering."""

from game.constants import GameState


class StateManager:
    def __init__(self) -> None:
        self.current = GameState.MAIN_MENU
        self.previous = GameState.MAIN_MENU

    def change(self, state: GameState) -> None:
        if state is self.current:
            return
        self.previous = self.current
        self.current = state

    def toggle_pause(self) -> None:
        if self.current is GameState.PLAYING:
            self.change(GameState.PAUSED)
        elif self.current is GameState.PAUSED:
            self.change(GameState.PLAYING)
