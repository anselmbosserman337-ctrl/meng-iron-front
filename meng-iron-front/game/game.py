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
    PLAYER_DEATH_DELAY,
    PORTRAIT_ASPECT_THRESHOLD,
    PROJECTILE_BOUNDS_PADDING,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TITLE,
    TOUCH_FIRE_BUTTON,
    TOUCH_FIRE_RADIUS,
    TOUCH_PAUSE_BUTTON,
    TOUCH_PAUSE_RADIUS,
)
from game.state_manager import StateManager
from input.input_manager import InputManager
from input.touch_manager import TouchManager
from systems.audio_manager import sfx
from systems.combat_system import CombatSystem
from systems.level_manager import LevelManager, LevelState
from systems.paper_garden import PaperGarden
from systems.progression import UpgradeType
from ui.game_over_menu import GameOverMenu
from ui.hud import Hud
from ui.main_menu import MainMenu
from ui.mission_ui import MissionComplete, MissionIntro
from ui.pause_menu import PauseMenu
from ui.upgrade_menu import UpgradeMenu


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
        self.death_timer = 0.0
        self.final_score = 0
        self.final_kills = 0
        self.final_damage = 0
        self.state = StateManager()
        self.input = InputManager()
        self.touch = TouchManager(self.input)
        self.arena = pygame.Rect(ARENA_RECT)
        self.player = Player(self.arena.center)
        self.projectile_bounds = self.arena.inflate(PROJECTILE_BOUNDS_PADDING * 2, PROJECTILE_BOUNDS_PADDING * 2)
        self.combat = CombatSystem(self.projectile_bounds, self.arena, self.player)
        self.level_manager = LevelManager(self.combat, self.arena)
        self.paper_garden = PaperGarden(SCREEN_WIDTH, SCREEN_HEIGHT, self.arena)
        self.hud = Hud()
        self.particles = AmbientParticles()
        self.main_menu = MainMenu(self.start_mission, self.shutdown)
        self.pause_menu = PauseMenu(self.resume_mission, self.return_to_menu)
        self.game_over_menu = GameOverMenu(self.start_mission, self.return_to_menu)
        self.upgrade_menu = UpgradeMenu(self._apply_upgrade)
        self.mission_complete_screen = MissionComplete(self.start_mission, self.return_to_menu)
        self.touch_font = pygame.font.Font(None, 28)
        self.level_time = 0.0
        self.upgrades_collected = 0
        self.final_level = 1
        self.final_upgrades = 0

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
                elif self.state.current is GameState.PLAYING and self.level_manager.state in (LevelState.INTRO, LevelState.BOSS_WARNING):
                    self.level_manager.skip()
                elif self.state.current is GameState.UPGRADE_SELECT:
                    if event.key in (pygame.K_1, pygame.K_KP1):
                        self.upgrade_menu.select(0)
                    elif event.key in (pygame.K_2, pygame.K_KP2):
                        self.upgrade_menu.select(1)
                    elif event.key in (pygame.K_3, pygame.K_KP3):
                        self.upgrade_menu.select(2)
                elif event.key == pygame.K_ESCAPE:
                    if self.state.current in (GameState.PLAYING, GameState.PAUSED):
                        self.state.toggle_pause()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state.current in (
                    GameState.MAIN_MENU,
                    GameState.PAUSED,
                    GameState.GAME_OVER,
                    GameState.UPGRADE_SELECT,
                    GameState.MISSION_COMPLETE,
                ):
                    sfx("ui_click")
                if self.state.current is GameState.MAIN_MENU:
                    self.main_menu.handle_click(mouse_position)
                elif self.state.current is GameState.PAUSED:
                    self.pause_menu.handle_click(mouse_position)
                elif self.state.current is GameState.GAME_OVER:
                    self.game_over_menu.handle_click(mouse_position)
                elif self.state.current is GameState.UPGRADE_SELECT:
                    self.upgrade_menu.handle_click(mouse_position)
                elif self.state.current is GameState.MISSION_COMPLETE:
                    self.mission_complete_screen.handle_click(mouse_position)
                elif self.state.current is GameState.PLAYING and self.level_manager.state in (LevelState.INTRO, LevelState.BOSS_WARNING):
                    self.level_manager.skip()
            elif event.type == pygame.FINGERDOWN:
                pos = self._finger_to_logical(event)
                self.input.touch_active = True
                if self.state.current is GameState.PLAYING and self.level_manager.state not in (LevelState.INTRO, LevelState.BOSS_WARNING):
                    if (pos[0] - TOUCH_PAUSE_BUTTON[0]) ** 2 + (pos[1] - TOUCH_PAUSE_BUTTON[1]) ** 2 <= TOUCH_PAUSE_RADIUS ** 2:
                        self.state.toggle_pause()
                        continue
                if self.state.current is GameState.PLAYING and self.level_manager.state in (LevelState.INTRO, LevelState.BOSS_WARNING):
                    self.level_manager.skip()
                elif self.state.current in (
                    GameState.MAIN_MENU,
                    GameState.PAUSED,
                    GameState.GAME_OVER,
                    GameState.UPGRADE_SELECT,
                    GameState.MISSION_COMPLETE,
                ):
                    sfx("ui_click")
                    if self.state.current is GameState.MAIN_MENU:
                        self.main_menu.handle_click(pos)
                    elif self.state.current is GameState.PAUSED:
                        self.pause_menu.handle_click(pos)
                    elif self.state.current is GameState.GAME_OVER:
                        self.game_over_menu.handle_click(pos)
                    elif self.state.current is GameState.UPGRADE_SELECT:
                        self.upgrade_menu.handle_click(pos)
                    elif self.state.current is GameState.MISSION_COMPLETE:
                        self.mission_complete_screen.handle_click(pos)
                else:
                    self.touch.on_down(event.finger_id, pos)
            elif event.type == pygame.FINGERMOTION:
                self.touch.on_motion(event.finger_id, self._finger_to_logical(event))
            elif event.type == pygame.FINGERUP:
                self.touch.on_up(event.finger_id)

    def _finger_to_logical(self, event) -> tuple[float, float]:
        window_width, window_height = self.window.get_size()
        return self.window_to_logical((event.x * window_width, event.y * window_height))

    def update(self, dt: float) -> None:
        mouse_position = pygame.Vector2(self.window_to_logical(pygame.mouse.get_pos()))
        self.input.update_pointer(mouse_position)
        self.particles.update(dt)

        if self.state.current is GameState.MAIN_MENU:
            self.main_menu.update(dt, mouse_position)
        elif self.state.current is GameState.PLAYING:
            if self.level_manager.state is LevelState.INTRO:
                # Mission card shown; gameplay (player + combat) frozen.
                self.level_manager.update(dt, self.player)
            elif self.level_manager.state is LevelState.LEVEL_COMPLETE:
                pass
            else:
                if self.player.alive:
                    self.player.update(dt, self.input.movement_vector(), self.input.mouse_position, self.arena)
                    self.combat.update(dt, self.input.firing(), self.player)
                    if self.level_manager.combat_active:
                        self.level_time += dt
                    if not self.player.alive:
                        self.death_timer = 0.0
                    elif self.combat.progression.pending_level_ups > 0:
                        self._enter_upgrade_select()
                        return
                else:
                    self.death_timer += dt
                    self.combat.update_post_death(dt, self.player)
                    if self.death_timer >= PLAYER_DEATH_DELAY:
                        self._enter_game_over()
                        return
                self.level_manager.update(dt, self.player)
                if self.level_manager.level_complete and self.state.current is GameState.PLAYING:
                    self._enter_mission_complete()
        elif self.state.current is GameState.UPGRADE_SELECT:
            self.upgrade_menu.update(dt, mouse_position)
        elif self.state.current is GameState.PAUSED:
            self.pause_menu.update(dt, mouse_position)
        elif self.state.current is GameState.GAME_OVER:
            self.game_over_menu.update(dt, mouse_position)

    def render(self) -> None:
        self.logical_surface.fill(COLOR_BG)
        if self.state.current is GameState.MAIN_MENU:
            self.particles.draw(self.logical_surface)
            self.main_menu.draw(self.logical_surface)
        elif self.state.current is GameState.MISSION_COMPLETE:
            self.draw_arena_world()
            camera_offset = self.combat.camera.offset
            self.logical_surface.blit(self.world_surface, (round(camera_offset.x), round(camera_offset.y)))
            self.hud.draw_arena_labels(
                self.logical_surface,
                self.arena,
                self.combat.score.score,
                self.combat.score.kills,
            )
            self.mission_complete_screen.draw(
                self.logical_surface,
                self.final_score,
                self.final_kills,
                self._format_time(self.level_time),
                self.final_damage,
                self.final_level,
                self.final_upgrades,
            )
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
            hud_visible = self.state.current in (GameState.PLAYING, GameState.PAUSED, GameState.UPGRADE_SELECT)
            intro_active = self.level_manager.state is LevelState.INTRO
            if hud_visible and not intro_active:
                self.hud.draw_hp_bar(self.logical_surface, self.player.hp, self.player.max_hp, (self.arena.left, 78))
            if self.state.current in (GameState.PLAYING, GameState.PAUSED) and not intro_active:
                self.hud.draw_xp_bar(
                    self.logical_surface,
                    self.combat.progression.level,
                    self.combat.progression.xp,
                    self.combat.progression.xp_to_next,
                    (self.arena.left, 110),
                )
                if self.level_manager.state in (LevelState.WAVE_ACTIVE, LevelState.WAVE_CLEAR):
                    self.hud.draw_wave_info(
                        self.logical_surface,
                        self.level_manager.wave_number,
                        self.level_manager.total_waves,
                        self.level_manager.wave_subtitle,
                        self.level_manager.enemies_left,
                        (self.arena.right, 78),
                    )
                if self.level_manager.boss_active:
                    self.hud.draw_boss_hp_bar(
                        self.logical_surface,
                        "THE ERASER KING",
                        self.level_manager.boss_hp_ratio,
                        (self.arena.centerx, 150),
                    )
            if self.state.current is GameState.UPGRADE_SELECT:
                self.upgrade_menu.draw(self.logical_surface)
                # Keep the HUD readable above the dim overlay.
                self.hud.draw_hp_bar(self.logical_surface, self.player.hp, self.player.max_hp, (self.arena.left, 78))
                self.hud.draw_xp_bar(
                    self.logical_surface,
                    self.combat.progression.level,
                    self.combat.progression.xp,
                    self.combat.progression.xp_to_next,
                    (self.arena.left, 110),
                )
            elif self.state.current is GameState.GAME_OVER:
                self.game_over_menu.draw(
                    self.logical_surface,
                    self.final_score,
                    self.final_kills,
                    self.final_damage,
                )
            elif self.state.current is GameState.PLAYING and self.level_manager.state is LevelState.INTRO:
                MissionIntro.draw(self.logical_surface, 0.0)
            elif self.debug_visible:
                enemy_counts = self.combat.enemies.counts()
                active_enemy_projectiles = sum(
                    1 for projectile in self.combat.projectiles.projectiles if projectile.active and projectile.owner == "ENEMY"
                )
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
                    self.player.hp,
                    self.player.invulnerable,
                    active_enemy_projectiles,
                    self.combat.enemy_shots_fired,
                    round(self.player.damage_taken),
                    self.combat.contact_events_last_frame,
                )
            if self.state.current in (GameState.PLAYING, GameState.PAUSED):
                if self.level_manager.banner.active:
                    self.level_manager.banner.draw(self.logical_surface)
            if self.state.current is GameState.PAUSED:
                self.pause_menu.draw(self.logical_surface)

        if self.input.touch_active and self.state.current in (GameState.PLAYING, GameState.PAUSED):
            self._draw_touch_ui(self.logical_surface)
        self._draw_portrait_hint(self.logical_surface)

        self.present_scaled()

    def _draw_touch_ui(self, surface: pygame.Surface) -> None:
        from game.settings import (
            COLOR_FIRE_BTN,
            COLOR_FIRE_BTN_CORE,
            COLOR_PAUSE_BTN,
            TOUCH_JOYSTICK_RADIUS,
        )

        # left virtual joystick
        if self.touch.joy_origin is not None:
            origin = self.touch.joy_origin
            knob = self.touch.joy_current or origin
            pygame.draw.circle(surface, (255, 250, 235, 140), origin, TOUCH_JOYSTICK_RADIUS)
            pygame.draw.circle(surface, (91, 65, 70), origin, TOUCH_JOYSTICK_RADIUS, 3)
            pygame.draw.circle(surface, COLOR_PAUSE_BTN, knob, 34)
            pygame.draw.circle(surface, (91, 65, 70), knob, 34, 3)
        # right fire button
        pygame.draw.circle(surface, COLOR_FIRE_BTN, TOUCH_FIRE_BUTTON, TOUCH_FIRE_RADIUS)
        pygame.draw.circle(surface, (91, 65, 70), TOUCH_FIRE_BUTTON, TOUCH_FIRE_RADIUS, 3)
        pygame.draw.circle(surface, COLOR_FIRE_BTN_CORE, TOUCH_FIRE_BUTTON, TOUCH_FIRE_RADIUS - 26)
        fire_text = self.touch_font.render("FIRE", True, (91, 65, 70))
        surface.blit(fire_text, fire_text.get_rect(center=TOUCH_FIRE_BUTTON))
        # pause button (top-right)
        px, py = TOUCH_PAUSE_BUTTON
        pygame.draw.circle(surface, COLOR_PAUSE_BTN, (px, py), TOUCH_PAUSE_RADIUS)
        pygame.draw.circle(surface, (91, 65, 70), (px, py), TOUCH_PAUSE_RADIUS, 3)
        bar = 7
        pygame.draw.rect(surface, (91, 65, 70), (px - 9, py - 12, bar, 24), border_radius=2)
        pygame.draw.rect(surface, (91, 65, 70), (px + 2, py - 12, bar, 24), border_radius=2)

    def _draw_portrait_hint(self, surface: pygame.Surface) -> None:
        window_width, window_height = self.window.get_size()
        if window_width <= 0 or window_height <= 0:
            return
        if window_height / window_width <= PORTRAIT_ASPECT_THRESHOLD:
            return
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((20, 16, 22, 210))
        surface.blit(overlay, (0, 0))
        title = pygame.font.Font(None, 60).render("ROTATE YOUR DEVICE", True, (255, 248, 232))
        sub = pygame.font.Font(None, 30).render("Please play in landscape (横屏)", True, (255, 224, 150))
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 20)))
        surface.blit(sub, sub.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 36)))
        # simple rotate glyph
        cx, cy = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 120
        pygame.draw.polygon(
            surface,
            (255, 224, 150),
            [(cx, cy - 34), (cx + 30, cy + 10), (cx + 12, cy + 10), (cx + 12, cy + 34), (cx - 12, cy + 34), (cx - 12, cy + 10), (cx - 30, cy + 10)],
        )

    def draw_arena_world(self) -> None:
        self.world_surface.fill(COLOR_BG)
        self.world_surface.blit(self.paper_garden.surface, (0, 0))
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
        self.level_manager.start()
        self.level_time = 0.0
        self.upgrades_collected = 0
        self.death_timer = 0.0
        self.touch.reset()
        self.state.change(GameState.PLAYING)

    def resume_mission(self) -> None:
        self.state.change(GameState.PLAYING)

    def return_to_menu(self) -> None:
        self.reset_combat()
        self.level_manager.reset()
        self.death_timer = 0.0
        self.level_time = 0.0
        self.touch.reset()
        self.state.change(GameState.MAIN_MENU)

    def _enter_game_over(self) -> None:
        self.touch.reset()
        self.final_score = self.combat.score.score
        self.final_kills = self.combat.score.kills
        self.final_damage = round(self.player.damage_taken)
        self.state.change(GameState.GAME_OVER)

    def _enter_upgrade_select(self) -> None:
        options = self.combat.progression.roll_options(3)
        self.upgrade_menu.open(options, self.combat.progression.pending_level_ups)
        self.state.change(GameState.UPGRADE_SELECT)

    def _apply_upgrade(self, upgrade_type: UpgradeType) -> None:
        self.combat.progression.choose(upgrade_type)
        self.upgrades_collected += 1
        if self.combat.progression.pending_level_ups > 0:
            options = self.combat.progression.roll_options(3)
            self.upgrade_menu.open(options, self.combat.progression.pending_level_ups)
        else:
            self.state.change(GameState.PLAYING)

    def _enter_mission_complete(self) -> None:
        sfx("mission_complete")
        self.touch.reset()
        self.final_score = self.combat.score.score
        self.final_kills = self.combat.score.kills
        self.final_damage = round(self.player.damage_taken)
        self.final_level = self.combat.progression.level
        self.final_upgrades = self.upgrades_collected
        self.state.change(GameState.MISSION_COMPLETE)

    @staticmethod
    def _format_time(seconds: float) -> str:
        total = int(seconds)
        minutes = total // 60
        secs = total % 60
        return f"{minutes:02d}:{secs:02d}"

    def reset_combat(self) -> None:
        self.combat.reset()

    def shutdown(self) -> None:
        self.running = False
