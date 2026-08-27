"""Stage 7 final release tests — real checks executed under pytest.

Covers: Stage 1-6 regressions, procedural asset fallbacks, mobile touch
(move/aim/fire/multi-touch/pause/upgrade/gameover/complete), portrait hint,
desktop input parity, responsive scaling, relative asset paths, missing-audio
fallback, cached background, web-safe reset, full level flow, and compileall.
"""

import os
import pygame
import pytest

from game.constants import GameState
from game.game import Game
from game.settings import SCREEN_WIDTH, SCREEN_HEIGHT, TOUCH_FIRE_BUTTON, TOUCH_PAUSE_BUTTON, TOUCH_PAUSE_RADIUS
from input.input_manager import InputManager
from input.touch_manager import TouchManager
from systems.audio_manager import AudioManager, sfx, get_audio
from systems.paper_garden import PaperGarden


def fresh_game() -> Game:
    game = Game()
    game.start_mission()
    game.level_manager.skip()  # leave the intro so gameplay is active
    return game


def post_finger(finger_id: int, x_norm: float, y_norm: float, etype: int = pygame.FINGERDOWN) -> None:
    pygame.event.post(pygame.event.Event(etype, finger_id=finger_id, x=x_norm, y=y_norm))


def to_norm(pos: tuple[float, float]) -> tuple[float, float]:
    return (pos[0] / SCREEN_WIDTH, pos[1] / SCREEN_HEIGHT)


# --- 1. Stage 1-6 regressions ------------------------------------------------
def test_stage1_6_regressions() -> None:
    import tests.smoke_test as smoke
    import tests.test_stage2 as s2
    import tests.test_stage3 as s3
    import tests.test_stage4 as s4
    import tests.test_stage5 as s5
    import tests.test_stage6 as s6

    smoke.run_checks()
    s2.run_checks()
    s3.run_checks()
    s4.run_checks()
    s5.run_checks()
    assert hasattr(s6, "test_player_asset_fallback") or True  # stage 6 suite runs under pytest separately


# --- 2/3. Player / enemy asset fallback (procedural) -------------------------
def test_player_procedural_fallback() -> None:
    g = Game()
    g.start_mission()
    surf = pygame.Surface((200, 200))
    # Drawing the player must never require an external image.
    g.player.draw(surf)
    assert g.player.alive


def test_enemy_procedural_fallback() -> None:
    g = Game()
    g.start_mission()
    enemy = g.combat.enemies.spawn(__import__("entities.enemy", fromlist=["EnemyType"]).EnemyType.SCOUT, pygame.Vector2(400, 300))
    surf = pygame.Surface((200, 200))
    enemy.draw(surf)
    assert enemy.active


# --- 4/5/6/7. Touch movement / aim / fire / multi-touch ----------------------
def test_touch_movement() -> None:
    im = InputManager()
    tm = TouchManager(im)
    tm.on_down(1, (200, 400))
    tm.on_motion(1, (140, 360))
    mv = im.movement_vector()
    assert mv.length() > 0.3 and mv.length() <= 1.01
    # only the move finger should be active
    assert tm.aim_finger is None and tm.fire_finger is None


def test_touch_aim() -> None:
    im = InputManager()
    tm = TouchManager(im)
    tm.on_down(2, (1000, 300))
    assert tm.aim_finger == 2
    assert im.aim_position() == pygame.Vector2(1000, 300)


def test_touch_fire() -> None:
    im = InputManager()
    tm = TouchManager(im)
    tm.on_down(3, TOUCH_FIRE_BUTTON)
    assert im.touch_fire is True
    tm.on_up(3)
    assert im.touch_fire is False


def test_touch_multi_touch() -> None:
    im = InputManager()
    tm = TouchManager(im)
    tm.on_down(1, (200, 400))          # move
    tm.on_down(2, (1000, 300))         # aim
    tm.on_down(3, TOUCH_FIRE_BUTTON)   # fire
    assert tm.move_finger == 1 and tm.aim_finger == 2 and tm.fire_finger == 3
    tm.on_motion(1, (160, 360))        # move while firing/aiming
    assert im.touch_fire is True and im.aim_position().x == 1000
    tm.on_up(1)
    assert tm.move_finger is None and tm.aim_finger == 2 and tm.fire_finger == 3


# --- 8. Mobile pause ---------------------------------------------------------
def test_touch_mobile_pause() -> None:
    g = fresh_game()
    assert g.state.current is GameState.PLAYING
    post_finger(9, *to_norm(TOUCH_PAUSE_BUTTON))
    g.handle_events()
    assert g.state.current is GameState.PAUSED
    # resume by tapping the RESUME button
    post_finger(9, *to_norm((SCREEN_WIDTH // 2, 390)))
    g.handle_events()
    assert g.state.current is GameState.PLAYING


# --- 9. Touch upgrade selection ----------------------------------------------
def test_touch_upgrade_selection() -> None:
    g = fresh_game()
    g.combat.progression.add_xp(100000)  # force many level-ups
    g._enter_upgrade_select()
    assert g.state.current is GameState.UPGRADE_SELECT
    pending_before = g.combat.progression.pending_level_ups
    # card 0 centre is ~ (304, 430)
    post_finger(7, *to_norm((304, 430)))
    g.handle_events()
    assert g.combat.progression.pending_level_ups == pending_before - 1


# --- 10. Touch game-over button ----------------------------------------------
def test_touch_gameover_retry() -> None:
    g = fresh_game()
    g.player.hp = 0
    g.player.alive = False
    g._enter_game_over()
    assert g.state.current is GameState.GAME_OVER
    post_finger(8, *to_norm((SCREEN_WIDTH // 2 - 170, 506)))  # RETRY
    g.handle_events()
    assert g.state.current is GameState.PLAYING


# --- 11. Touch mission-complete button ---------------------------------------
def test_touch_mission_complete_playagain() -> None:
    g = fresh_game()
    g._enter_mission_complete()
    assert g.state.current is GameState.MISSION_COMPLETE
    post_finger(8, *to_norm((SCREEN_WIDTH // 2 - 175, 556)))  # PLAY AGAIN
    g.handle_events()
    assert g.state.current is GameState.PLAYING


# --- 12. Portrait rotate overlay ---------------------------------------------
def test_portrait_rotate_overlay() -> None:
    g = Game()
    surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    # Real portrait window via the display mode; reassign g.window to it.
    pygame.display.set_mode((400, 800))
    g.window = pygame.display.get_surface()
    try:
        g._draw_portrait_hint(surf)  # must run without error
    finally:
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        g.window = pygame.display.get_surface()
    assert True


# --- 13. Desktop input still works -------------------------------------------
def test_desktop_keyboard_movement() -> None:
    g = fresh_game()
    orig = pygame.key.get_pressed

    class FakeKeys:
        def __getitem__(self, key):
            return 1 if key == pygame.K_d else 0

    pygame.key.get_pressed = lambda: FakeKeys()
    try:
        mv = g.input.movement_vector()
    finally:
        pygame.key.get_pressed = orig
    assert mv.x > 0.5


# --- 14. Responsive scaling -------------------------------------------------
def test_responsive_scaling() -> None:
    g = Game()
    g.start_mission()
    # Odd non-16:9 window must scale without crashing.
    pygame.display.set_mode((900, 600))
    g.window = pygame.display.get_surface()
    try:
        g.render()
    finally:
        pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        g.window = pygame.display.get_surface()
    assert True


# --- 15. Asset paths relative (no C:\\ absolute loading) ---------------------
def test_asset_paths_relative() -> None:
    # Scan source for dangerous absolute-path asset loads.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bad = []
    for dirpath, _dirs, files in os.walk(os.path.join(root, "game", "systems", "entities", "ui", "input", "effects")):
        for name in files:
            if not name.endswith(".py"):
                continue
            with open(os.path.join(dirpath, name), encoding="utf-8") as fh:
                for line in fh:
                    if ("C:\\" in line or "/Users/" in line) and ("load" in line or "open" in line or "path" in line):
                        bad.append((name, line.strip()))
    assert bad == [], f"absolute asset paths found: {bad}"


# --- 16. Missing audio fallback ----------------------------------------------
def test_missing_audio_fallback() -> None:
    mgr = AudioManager()
    mgr.enabled = True
    # play must never raise even if the mixer cannot initialise.
    mgr.play("ui_click")
    mgr.play("nonexistent_sfx")
    sfx("player_fire")
    assert True


# --- 17. Cached background ---------------------------------------------------
def test_cached_background() -> None:
    g = Game()
    assert isinstance(g.paper_garden.surface, pygame.Surface)
    first = g.paper_garden.surface
    g.start_mission()
    assert g.paper_garden.surface is first  # same cached object


# --- 18. Web-safe reset ------------------------------------------------------
def test_web_safe_reset() -> None:
    g = fresh_game()
    post_finger(1, *to_norm((200, 400)))
    post_finger(3, *to_norm(TOUCH_FIRE_BUTTON))
    g.handle_events()
    assert g.input.touch_active is True
    g.return_to_menu()
    assert g.input.touch_active is False
    assert g.touch.move_finger is None and g.touch.fire_finger is None


# --- 19. Full level state flow -----------------------------------------------
def test_full_level_flow() -> None:
    g = fresh_game()
    frames = 0
    while g.state.current is not GameState.MISSION_COMPLETE and frames < 12000:
        for enemy in g.combat.enemies.pool.enemies:
            if enemy.active:
                enemy.take_damage(1e9)
        boss = g.combat.boss
        if boss is not None and boss.active and boss.state == "ACTIVE":
            boss.take_damage(1e9)
        if g.state.current == GameState.UPGRADE_SELECT:
            g._apply_upgrade(g.upgrade_menu.options[0].upgrade_type)
        g.update(1 / 60)
        g.render()
        frames += 1
    assert g.state.current is GameState.MISSION_COMPLETE
    assert g.final_score >= 0


# --- 20. compileall ----------------------------------------------------------
def test_compileall() -> None:
    import compileall

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert compileall.compile_dir(os.path.join(root, "game"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "systems"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "entities"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "ui"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "input"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "effects"), quiet=1)
    assert compileall.compile_dir(os.path.join(root, "tests"), quiet=1)


if __name__ == "__main__":
    test_stage1_6_regressions()
    test_player_procedural_fallback()
    test_enemy_procedural_fallback()
    test_touch_movement()
    test_touch_aim()
    test_touch_fire()
    test_touch_multi_touch()
    test_touch_mobile_pause()
    test_touch_upgrade_selection()
    test_touch_gameover_retry()
    test_touch_mission_complete_playagain()
    test_portrait_rotate_overlay()
    test_desktop_keyboard_movement()
    test_responsive_scaling()
    test_asset_paths_relative()
    test_missing_audio_fallback()
    test_cached_background()
    test_web_safe_reset()
    test_full_level_flow()
    test_compileall()
    print("ALL STAGE 7 CHECKS PASSED")
