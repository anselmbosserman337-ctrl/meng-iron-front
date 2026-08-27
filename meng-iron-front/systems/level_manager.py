"""Paper Garden level / wave state machine (Stage 6).

Drives enemy spawning from data (``WaveConfig``) instead of the prototype
auto-spawner, sequences the three waves, the mid-level recovery, the boss
warning, and THE ERASER KING boss fight, and reports completion. The state
machine is explicit (INTRO -> WAVE_ACTIVE -> WAVE_CLEAR -> BOSS_WARNING ->
BOSS_ACTIVE -> LEVEL_COMPLETE) so it never relies on a tangle of booleans.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum, auto

import pygame

from entities.boss import BossEnemy
from entities.enemy import EnemyType
from game.settings import (
    BOSS_DEATH_DURATION,
    BOSS_WARNING_DURATION,
    INTRO_DURATION,
    MID_LEVEL_HEAL_PCT,
    WAVE_CLEAR_DURATION,
)
from systems.spawn_system import SpawnSystem
from systems.audio_manager import sfx
from ui.mission_ui import Banner


class LevelState(Enum):
    INTRO = auto()
    WAVE_ACTIVE = auto()
    WAVE_CLEAR = auto()
    BOSS_WARNING = auto()
    BOSS_ACTIVE = auto()
    LEVEL_COMPLETE = auto()


@dataclass
class WaveConfig:
    name: str
    subtitle: str
    composition: dict[EnemyType, int]
    spawn_interval: float
    max_active: int


# --- Paper Garden — Complete Level 01 -----------------------------------------
WAVE_1 = WaveConfig(
    name="WAVE 1",
    subtitle="FIRST DOODLES",
    composition={EnemyType.SCOUT: 8, EnemyType.STRIKER: 2},
    spawn_interval=1.1,
    max_active=8,
)
WAVE_2 = WaveConfig(
    name="WAVE 2",
    subtitle="STICKER STORM",
    composition={EnemyType.SCOUT: 8, EnemyType.STRIKER: 6, EnemyType.HEAVY: 2},
    spawn_interval=0.85,
    max_active=10,
)
WAVE_3 = WaveConfig(
    name="WAVE 3",
    subtitle="RED INK ATTACK",
    composition={EnemyType.SCOUT: 10, EnemyType.STRIKER: 8, EnemyType.HEAVY: 4},
    spawn_interval=0.7,
    max_active=10,
)

PAPER_GARDEN_WAVES: list[WaveConfig] = [WAVE_1, WAVE_2, WAVE_3]


class LevelManager:
    def __init__(self, combat, arena: pygame.Rect, waves: list[WaveConfig] | None = None, seed: int = 2401) -> None:
        self.combat = combat
        self.arena = arena.copy()
        self.waves = list(waves) if waves is not None else PAPER_GARDEN_WAVES
        self.rng = random.Random(seed)
        self.spawner = SpawnSystem(seed + 7)
        self.banner = Banner()
        self.state = LevelState.INTRO
        self.state_timer = 0.0
        self.current_wave_index = 0
        self.spawn_queue: list[EnemyType] = []
        self.spawn_timer = 0.0
        self.boss_death_timer = 0.0
        self.total_enemies_spawned = 0

    # --- lifecycle ------------------------------------------------------------
    def start(self) -> None:
        self.state = LevelState.INTRO
        self.state_timer = INTRO_DURATION
        self.current_wave_index = 0
        self.spawn_queue.clear()
        self.spawn_timer = 0.0
        self.boss_death_timer = 0.0
        self.total_enemies_spawned = 0
        self.banner = Banner()
        self.combat.clear_boss()
        self._build_queue()

    def reset(self) -> None:
        self.start()

    # --- queries --------------------------------------------------------------
    @property
    def is_intro(self) -> bool:
        return self.state is LevelState.INTRO

    @property
    def combat_active(self) -> bool:
        return self.state in (LevelState.WAVE_ACTIVE, LevelState.BOSS_ACTIVE)

    @property
    def wave_number(self) -> int:
        return self.current_wave_index + 1

    @property
    def total_waves(self) -> int:
        return len(self.waves)

    @property
    def wave_name(self) -> str:
        if 0 <= self.current_wave_index < len(self.waves):
            return self.waves[self.current_wave_index].name
        return ""

    @property
    def wave_subtitle(self) -> str:
        if 0 <= self.current_wave_index < len(self.waves):
            return self.waves[self.current_wave_index].subtitle
        return ""

    @property
    def enemies_left(self) -> int:
        if self.state is LevelState.WAVE_ACTIVE:
            return len(self.spawn_queue) + self.combat.enemies.active_count
        return 0

    @property
    def boss_active(self) -> bool:
        return self.state is LevelState.BOSS_ACTIVE and self.combat.boss is not None and self.combat.boss.active

    @property
    def boss_hp_ratio(self) -> float:
        if self.combat.boss is not None:
            return self.combat.boss.hp_ratio
        return 0.0

    @property
    def level_complete(self) -> bool:
        return self.state is LevelState.LEVEL_COMPLETE

    # --- input ----------------------------------------------------------------
    def skip(self) -> None:
        if self.state is LevelState.INTRO:
            self._enter_wave(0)
        elif self.state is LevelState.BOSS_WARNING:
            self._enter_boss()

    # --- update ---------------------------------------------------------------
    def update(self, dt: float, player) -> None:
        self.banner.update(dt)
        if self.state is LevelState.INTRO:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._enter_wave(0)
        elif self.state is LevelState.WAVE_ACTIVE:
            self._update_wave(dt, player)
        elif self.state is LevelState.WAVE_CLEAR:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._enter_wave(self.current_wave_index + 1)
        elif self.state is LevelState.BOSS_WARNING:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._enter_boss()
        elif self.state is LevelState.BOSS_ACTIVE:
            self._update_boss(dt)

    def _update_wave(self, dt: float, player) -> None:
        config = self.waves[self.current_wave_index]
        self.spawn_timer -= dt
        if self.spawn_queue and self.spawn_timer <= 0:
            if self.combat.enemies.active_count < config.max_active:
                self._spawn_next(player)
                self.spawn_timer = config.spawn_interval
            else:
                self.spawn_timer = 0.2

        if not self.spawn_queue and self.combat.enemies.active_count == 0:
            if self.current_wave_index < len(self.waves) - 1:
                self._enter_wave_clear(player)
            else:
                self._enter_boss_warning()

    def _update_boss(self, dt: float) -> None:
        boss = self.combat.boss
        if boss is None:
            return
        if boss.state == "DEAD" and self.boss_death_timer <= 0:
            self.boss_death_timer = BOSS_DEATH_DURATION
        if self.boss_death_timer > 0:
            self.boss_death_timer -= dt
            if self.boss_death_timer <= 0:
                self.state = LevelState.LEVEL_COMPLETE

    # --- transitions ----------------------------------------------------------
    def _enter_wave(self, index: int) -> None:
        self.current_wave_index = index
        self._build_queue()
        self.spawn_timer = 0.4
        self.state = LevelState.WAVE_ACTIVE
        config = self.waves[index]
        self.banner.show(config.name, config.subtitle, 2.0)
        sfx("wave_start")

    def _enter_wave_clear(self, player) -> None:
        # Mid-level recovery after Wave 2 (index 1): a light HEART STICKER heal.
        if self.current_wave_index == 1 and player.alive:
            player.heal(MID_LEVEL_HEAL_PCT * player.max_hp)
        self.state = LevelState.WAVE_CLEAR
        self.state_timer = WAVE_CLEAR_DURATION
        self.banner.show("WAVE CLEAR!", "", 1.8)

    def _enter_boss_warning(self) -> None:
        self.state = LevelState.BOSS_WARNING
        self.state_timer = BOSS_WARNING_DURATION
        self.banner.show("WARNING!", "A BIG MESS IS COMING...", 2.0)
        sfx("boss_warning")

    def _enter_boss(self) -> None:
        self.combat.spawn_boss(self.arena)
        self.state = LevelState.BOSS_ACTIVE
        self.banner.show("THE ERASER KING", "", 1.4)

    # --- spawning -------------------------------------------------------------
    def _build_queue(self) -> None:
        config = self.waves[self.current_wave_index]
        queue: list[EnemyType] = []
        for enemy_type, count in config.composition.items():
            queue.extend([enemy_type] * count)
        self.rng.shuffle(queue)
        self.spawn_queue = queue

    def _spawn_next(self, player) -> None:
        if not self.spawn_queue:
            return
        enemy_type = self.spawn_queue.pop(0)
        position = self.spawner.safe_edge_position(enemy_type, player.position, self.arena)
        self.combat.spawn_enemy(enemy_type, position)
        self.total_enemies_spawned += 1
