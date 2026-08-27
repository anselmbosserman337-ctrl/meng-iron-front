"""Headless Stage 1 acceptance checks."""

import asyncio
import os
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game.constants import GameState
from game.game import Game


class FakeKeys:
    def __init__(self, pressed: set[int]) -> None:
        self.pressed = pressed

    def __getitem__(self, key: int) -> bool:
        return key in self.pressed


def run_checks() -> None:
    game = Game()
    assert game.state.current is GameState.MAIN_MENU
    game.render()
    menu_frame = pygame.image.tobytes(game.logical_surface, "RGB")

    game.main_menu.handle_click(pygame.Vector2(640, 420))
    assert game.state.current is GameState.PLAYING
    game.level_manager.skip()  # Stage 6 adds an intro freeze; skip it so ESCAPE pauses.
    game.render()
    arena_frame = pygame.image.tobytes(game.logical_surface, "RGB")
    assert menu_frame != arena_frame

    with patch("pygame.key.get_pressed", return_value=FakeKeys({pygame.K_w})):
        movement = game.input.movement_vector()
    assert movement == pygame.Vector2(0, -1)

    with patch("pygame.key.get_pressed", return_value=FakeKeys({pygame.K_RIGHT})):
        movement = game.input.movement_vector()
    assert movement == pygame.Vector2(1, 0)

    start = game.player.position.copy()
    game.player.update(0.25, pygame.Vector2(1, 1).normalize(), pygame.Vector2(start.x + 100, start.y), game.arena)
    assert game.player.position.x > start.x and game.player.position.y > start.y
    game.player.update(0.0, pygame.Vector2(), game.player.position + pygame.Vector2(0, -100), game.arena)
    assert game.player.turret_angle == -90.0

    game.player.update(10.0, pygame.Vector2(-1, -1).normalize(), pygame.Vector2(), game.arena)
    assert game.arena.collidepoint(game.player.position)
    assert game.player.position.x >= game.arena.left + game.player.radius
    assert game.player.position.y >= game.arena.top + game.player.radius

    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    game.handle_events()
    assert game.state.current is GameState.PAUSED
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    game.handle_events()
    assert game.state.current is GameState.PLAYING

    debug_before = game.debug_visible
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    game.handle_events()
    assert game.debug_visible is not debug_before

    game.return_to_menu()
    assert game.state.current is GameState.MAIN_MENU
    game.shutdown()
    pygame.quit()

    exit_game = Game()
    pygame.event.post(pygame.event.Event(pygame.QUIT))
    asyncio.run(exit_game.run())
    assert not exit_game.running


if __name__ == "__main__":
    run_checks()
    print("STAGE 1 SMOKE TESTS: PASS")
