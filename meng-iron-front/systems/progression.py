"""Data-driven XP/level progression and upgrade system (Stage 5)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum, auto

from entities.player import Player
from game.settings import (
    UPG_DAMAGE_PCT,
    UPG_DAMAGE_REDUCTION_CAP,
    UPG_DAMAGE_REDUCTION_FLAT,
    UPG_DAMAGE_REDUCTION_MAX_STACKS,
    UPG_FIRE_RATE_MAX_STACKS,
    UPG_FIRE_RATE_PCT,
    UPG_HEAL_FLAT,
    UPG_MAGNET_RANGE_CAP_MULT,
    UPG_MAGNET_RANGE_MAX_STACKS,
    UPG_MAGNET_RANGE_PCT,
    UPG_MAX_HP_FLAT,
    UPG_MAX_HP_MAX_STACKS,
    UPG_MOVE_SPEED_CAP_MULT,
    UPG_MOVE_SPEED_MAX_STACKS,
    UPG_MOVE_SPEED_PCT,
    UPG_PROJECTILE_SPEED_MAX_STACKS,
    UPG_PROJECTILE_SPEED_PCT,
)
from systems.audio_manager import sfx



class UpgradeType(Enum):
    DAMAGE = auto()
    FIRE_RATE = auto()
    PROJECTILE_SPEED = auto()
    DOUBLE_SHOT = auto()
    MAX_HP = auto()
    HEAL = auto()
    DAMAGE_REDUCTION = auto()
    MOVEMENT_SPEED = auto()
    MAGNET_RANGE = auto()


class Rarity(Enum):
    COMMON = auto()
    RARE = auto()


@dataclass
class Loadout:
    """Mutable weapon/player multipliers produced by chosen upgrades."""

    damage_mult: float = 1.0
    fire_rate_mult: float = 1.0
    projectile_speed_mult: float = 1.0
    shot_count: int = 1
    shot_spread: float = 0.0


class UpgradeDef:
    def __init__(
        self,
        upgrade_type: UpgradeType,
        title: str,
        description: str,
        rarity: Rarity,
        max_stacks: int = -1,
    ) -> None:
        self.upgrade_type = upgrade_type
        self.title = title
        self.description = description
        self.rarity = rarity
        self.max_stacks = max_stacks

    def is_available(self, stacks: int) -> bool:
        if self.max_stacks >= 0 and stacks >= self.max_stacks:
            return False
        return True

    def apply(self, progression: "ProgressionSystem") -> None:
        player = progression.player
        loadout = progression.loadout
        upgrade_type = self.upgrade_type
        if upgrade_type is UpgradeType.DAMAGE:
            loadout.damage_mult += UPG_DAMAGE_PCT
        elif upgrade_type is UpgradeType.FIRE_RATE:
            loadout.fire_rate_mult += UPG_FIRE_RATE_PCT
        elif upgrade_type is UpgradeType.PROJECTILE_SPEED:
            loadout.projectile_speed_mult += UPG_PROJECTILE_SPEED_PCT
        elif upgrade_type is UpgradeType.DOUBLE_SHOT:
            loadout.shot_count = 2
            loadout.shot_spread = 7.0
        elif upgrade_type is UpgradeType.MAX_HP:
            player.max_hp += UPG_MAX_HP_FLAT
            player.hp = min(player.max_hp, player.hp + UPG_MAX_HP_FLAT)
        elif upgrade_type is UpgradeType.HEAL:
            player.hp = min(player.max_hp, player.hp + UPG_HEAL_FLAT)
        elif upgrade_type is UpgradeType.DAMAGE_REDUCTION:
            player.damage_reduction = min(UPG_DAMAGE_REDUCTION_CAP, player.damage_reduction + UPG_DAMAGE_REDUCTION_FLAT)
        elif upgrade_type is UpgradeType.MOVEMENT_SPEED:
            player.move_speed_mult = min(UPG_MOVE_SPEED_CAP_MULT, player.move_speed_mult + UPG_MOVE_SPEED_PCT)
        elif upgrade_type is UpgradeType.MAGNET_RANGE:
            player.magnet_range_mult = min(UPG_MAGNET_RANGE_CAP_MULT, player.magnet_range_mult + UPG_MAGNET_RANGE_PCT)


UPGRADE_REGISTRY: list[UpgradeDef] = [
    UpgradeDef(UpgradeType.DAMAGE, "DAMAGE UP", "+20% shell damage", Rarity.COMMON),
    UpgradeDef(UpgradeType.FIRE_RATE, "FIRE RATE UP", "+15% fire rate", Rarity.COMMON, UPG_FIRE_RATE_MAX_STACKS),
    UpgradeDef(UpgradeType.PROJECTILE_SPEED, "SHELL SPEED", "+15% projectile speed", Rarity.COMMON, UPG_PROJECTILE_SPEED_MAX_STACKS),
    UpgradeDef(UpgradeType.DOUBLE_SHOT, "DOUBLE SHOT", "Fire two parallel shells", Rarity.RARE, 1),
    UpgradeDef(UpgradeType.MAX_HP, "MAX HP UP", "+20 max integrity", Rarity.COMMON, UPG_MAX_HP_MAX_STACKS),
    UpgradeDef(UpgradeType.HEAL, "FIELD REPAIR", "Restore 30 HP now", Rarity.COMMON),
    UpgradeDef(UpgradeType.DAMAGE_REDUCTION, "ARMOR PLATING", "-10% damage taken", Rarity.RARE, UPG_DAMAGE_REDUCTION_MAX_STACKS),
    UpgradeDef(UpgradeType.MOVEMENT_SPEED, "TREADS UP", "+10% move speed", Rarity.COMMON, UPG_MOVE_SPEED_MAX_STACKS),
    UpgradeDef(UpgradeType.MAGNET_RANGE, "MAGNET FIELD", "+30% pickup range", Rarity.COMMON, UPG_MAGNET_RANGE_MAX_STACKS),
]

UPGRADE_BY_TYPE: dict[UpgradeType, UpgradeDef] = {def_.upgrade_type: def_ for def_ in UPGRADE_REGISTRY}


class ProgressionSystem:
    def __init__(self, player: Player) -> None:
        self.player = player
        self.loadout = Loadout()
        self.level = 1
        self.xp = 0.0
        self.xp_to_next = self._threshold(1)
        self.stacks: dict[UpgradeType, int] = {upgrade_type: 0 for upgrade_type in UpgradeType}
        self.pending_level_ups = 0

    @staticmethod
    def _threshold(level: int) -> int:
        # XP required to advance FROM `level` to `level + 1`.
        # Level 1->2: 100, 2->3: 150, 3->4: 220 (gentle, allows many early levels).
        return int(100 + 50 * (level - 1) + 10 * (level - 1) * (level - 2))

    def add_xp(self, amount: float) -> bool:
        if amount <= 0:
            return False
        self.xp += amount
        leveled = False
        while self.xp >= self.xp_to_next:
            self.xp -= self.xp_to_next
            self.level += 1
            self.pending_level_ups += 1
            self.xp_to_next = self._threshold(self.level)
            leveled = True
        if leveled:
            sfx("level_up")
        return leveled

    def available_upgrades(self) -> list[UpgradeDef]:
        return [def_ for def_ in UPGRADE_REGISTRY if def_.is_available(self.stacks[def_.upgrade_type])]

    def roll_options(self, count: int = 3) -> list[UpgradeDef]:
        available = self.available_upgrades()
        if len(available) <= count:
            return list(available)
        return random.sample(available, count)

    def choose(self, upgrade_type: UpgradeType) -> None:
        definition = UPGRADE_BY_TYPE[upgrade_type]
        if not definition.is_available(self.stacks[upgrade_type]):
            return
        definition.apply(self)
        self.stacks[upgrade_type] += 1
        self.pending_level_ups = max(0, self.pending_level_ups - 1)

    def reset(self) -> None:
        self.loadout = Loadout()
        self.level = 1
        self.xp = 0.0
        self.xp_to_next = self._threshold(1)
        self.stacks = {upgrade_type: 0 for upgrade_type in UpgradeType}
        self.pending_level_ups = 0
