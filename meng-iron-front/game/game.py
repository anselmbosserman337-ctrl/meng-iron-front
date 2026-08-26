"""Main controller for MENG: IRON FRONT."""

import asyncio

import pygame

from effects.particles import AmbientParticles
from entities.player import Player
from game.constants import GameState
from game.settings import (
    ARENA_RECT,
    COLOR_BG,
    COLOR_GRID,
    COLOR_PRIMARY,
    FPS,
    PROJECTILE_BOUNDS_PADDING,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TITLE,
)
from game.state_manager import StateManager
from input.input_manager import InputManager
from systems.combat_system import CombatSystem
from ui.hud import Hud
from ui.main_menu import MainMenu
from ui.pause_menu import PauseMenu


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.window = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
        self.logical_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.world_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.debug_visible = True
        self.state = StateManager()
        self.input = InputManager()
        self.arena = pygame.Rect(ARENA_RECT)
        self.player = Player(self.arena.center)
        self.projectile_bounds = self.arena.inflate(PROJECTILE_BOUNDS_PADDING * 2, PROJECTILE_BOUNDS_PADDING * 2)
        self.combat = CombatSystem(self.projectile_bounds, self.arena)
        self.hud = Hud()
        self.particles = AmbientParticles()
        self.main_menu = MainMenu(self.start_mission, self.shutdown)
        self.pause_menu = PauseMenu(self.resume_mission, self.return_to_menu)

    async def run(self) -> None:
        try:
            while self.running:
                dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
                self.handle_events()
                self.update(dt)
                self.render()
                await asyncio.sleep(0)
        finally:
            pygame.quit()

    def handle_events(self) -> None:
        mouse_position = pygame.Vector2(self.window_to_logical(pygame.mouse.get_pos()))
        self.input.update_pointer(mouse_position)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.shutdown()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F3:
                    self.debug_visible = not self.debug_visible
                elif event.key == pygame.K_ESCAPE:
                    if self.state.current in (GameState.PLAYING, GameState.PAUSED):
                        self.state.toggle_pause()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state.current is GameState.MAIN_MENU:
                    self.main_menu.handle_click(mouse_position)
                elif self.state.current is GameState.PAUSED:
                    self.pause_menu.handle_click(mouse_position)

    def update(self, dt: float) -> None:
        mouse_position = pygame.Vector2(self.window_to_logical(pygame.mouse.get_pos()))
        self.input.update_pointer(mouse_position)
        self.particles.update(dt)

        if self.state.current is GameState.MAIN_MENU:
            self.main_menu.update(dt, mouse_position)
        elif self.state.current is GameState.PLAYING:
            self.player.update(dt, self.input.movement_vector(), self.input.mouse_position, self.arena)
            self.combat.update(dt, self.input.firing(), self.player)
        elif self.state.current is GameState.PAUSED:
            self.pause_menu.update(dt, mouse_position)

    def render(self) -> None:
        self.logical_surface.fill(COLOR_BG)
        if self.state.current is GameState.MAIN_MENU:
            self.particles.draw(self.logical_surface)
            self.main_menu.draw(self.logical_surface)
        else:
            self.draw_arena_world()
            camera_offset = self.combat.camera.offset
            self.logical_surface.blit(self.world_surface, (round(camera_offset.x), round(camera_offset.y)))
            self.hud.draw_arena_labels(
                self.logical_surface,
                self.arena,
                self.combat.score.score,
                self.combat.score.kills,
            )
            if self.debug_visible:
                enemy_counts = self.combat.enemies.counts()
                self.hud.draw_debug(
                    self.logical_surface,
                    self.clock.get_fps(),
                    self.state.current.name,
                    self.player.position,
                    self.combat.projectiles.active_count,
                    self.combat.projectiles.size,
                    self.combat.weapon.cooldown,
                    self.player.turret_angle,
                    self.combat.enemies.active_count,
                    self.combat.enemies.pool.size,
                    self.combat.enemies.spawn_system.cooldown,
                    enemy_counts,
                    self.combat.collisions.checks_last_frame,
                )
            if self.state.current is GameState.PAUSED:
                self.pause_menu.draw(self.logical_surface)

        self.present_scaled()

    def draw_arena_world(self) -> None:
        self.world_surface.fill(COLOR_BG)
        pygame.draw.rect(self.world_surface, (8, 13, 25), self.arena)
        for x_pos in range(self.arena.left, self.arena.right, 48):
            pygame.draw.line(self.world_surface, COLOR_GRID, (x_pos, self.arena.top), (x_pos, self.arena.bottom))
        for y_pos in range(self.arena.top, self.arena.bottom, 48):
            pygame.draw.line(self.world_surface, COLOR_GRID, (self.arena.left, y_pos), (self.arena.right, y_pos))
        pygame.draw.rect(self.world_surface, (76, 89, 129), self.arena, 10)
        pygame.draw.rect(self.world_surface, COLOR_PRIMARY, self.arena, 2)
        self.combat.draw_enemies(self.world_surface)
        self.player.draw(self.world_surface)
        self.combat.draw(self.world_surface)

    def present_scaled(self) -> None:
        window_width, window_height = self.window.get_size()
        scale = min(window_width / SCREEN_WIDTH, window_height / SCREEN_HEIGHT)
        target_size = (max(1, int(SCREEN_WIDTH * scale)), max(1, int(SCREEN_HEIGHT * scale)))
        offset = ((window_width - target_size[0]) // 2, (window_height - target_size[1]) // 2)
        self.window.fill((1, 2, 7))
        scaled = pygame.transform.smoothscale(self.logical_surface, target_size)
        self.window.blit(scaled, offset)
        pygame.display.flip()

    def window_to_logical(self, position: tuple[int, int]) -> tuple[float, float]:
        window_width, window_height = self.window.get_size()
        scale = min(window_width / SCREEN_WIDTH, window_height / SCREEN_HEIGHT)
        drawn_width = SCREEN_WIDTH * scale
        drawn_height = SCREEN_HEIGHT * scale
        offset_x = (window_width - drawn_width) / 2
        offset_y = (window_height - drawn_height) / 2
        return ((position[0] - offset_x) / scale, (position[1] - offset_y) / scale)

    def start_mission(self) -> None:
        self.player.reset(self.arena.center)
        self.reset_combat()
        self.state.change(GameState.PLAYING)

    def resume_mission(self) -> None:
        self.state.change(GameState.PLAYING)

    def return_to_menu(self) -> None:
        self.reset_combat()
        self.state.change(GameState.MAIN_MENU)

    def reset_combat(self) -> None:
        self.combat.reset()

    def shutdown(self) -> None:
        self.running = False
