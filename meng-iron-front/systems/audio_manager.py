"""Lightweight, web-safe audio for MENG: IRON FRONT.

All SFX are synthesized in memory as WAV buffers (no external files, so the
pygbag web build needs zero audio assets and never crashes on a missing file).
If the mixer cannot initialise (headless CI, blocked autoplay) every call is a
silent no-op — the game stays fully playable without sound.

Web autoplay policy is respected by initialising the mixer lazily, only after
the first user interaction reaches :meth:`ensure_init`.
"""

from __future__ import annotations

import array
import io
import math
import random
import wave

import pygame

from game.settings import (
    AUDIO_ENABLED_DEFAULT,
    AUDIO_MUSIC_VOLUME,
    AUDIO_SFX_VOLUME,
    SFX_NAMES,
)

# name -> (frequency Hz, duration s, wave shape, gain 0..1)
_SFX_SPECS: dict[str, tuple[float, float, str, float]] = {
    "ui_click": (520.0, 0.05, "square", 0.40),
    "player_fire": (720.0, 0.06, "square", 0.32),
    "enemy_fire": (300.0, 0.06, "sawtooth", 0.26),
    "hit": (540.0, 0.04, "triangle", 0.34),
    "explosion": (110.0, 0.28, "noise", 0.50),
    "pickup": (880.0, 0.09, "sine", 0.34),
    "level_up": (990.0, 0.22, "sine", 0.40),
    "wave_start": (560.0, 0.14, "sine", 0.38),
    "boss_warning": (180.0, 0.45, "sawtooth", 0.42),
    "boss_defeated": (330.0, 0.70, "sine", 0.50),
    "mission_complete": (660.0, 0.90, "sine", 0.50),
}

_WAVE_RATE = 22050


class AudioManager:
    def __init__(self) -> None:
        self.enabled = AUDIO_ENABLED_DEFAULT
        self.sfx_volume = AUDIO_SFX_VOLUME
        self.music_volume = AUDIO_MUSIC_VOLUME
        self.music_enabled = True
        self._initialized = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}

    # --- lifecycle -----------------------------------------------------------
    def ensure_init(self) -> None:
        """Initialise the mixer once, after a user gesture (web autoplay safe)."""
        if self._initialized or not self.enabled:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=_WAVE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(24)
            self._initialized = True
        except Exception:
            # Headless / blocked: stay silent, never crash.
            self.enabled = False
            self._initialized = True

    # --- synthesis -----------------------------------------------------------
    def _build_wav(self, freq: float, duration: float, shape: str, gain: float) -> io.BytesIO:
        n = max(1, int(_WAVE_RATE * duration))
        samples = array.array("h")
        for i in range(n):
            t = i / _WAVE_RATE
            phase = freq * t
            if shape == "sine":
                value = math.sin(2.0 * math.pi * phase)
            elif shape == "square":
                value = 1.0 if math.sin(2.0 * math.pi * phase) >= 0 else -1.0
            elif shape == "triangle":
                frac = phase % 1.0
                value = 4.0 * abs(frac - 0.5) - 1.0
            elif shape == "sawtooth":
                frac = phase % 1.0
                value = 2.0 * frac - 1.0
            elif shape == "noise":
                value = random.uniform(-1.0, 1.0)
            else:
                value = 0.0
            # short attack, linear decay envelope to avoid clicks
            env = min(1.0, t / 0.005) * max(0.0, 1.0 - t / max(0.001, duration))
            samples.append(int(32767 * gain * value * env))
        out = io.BytesIO()
        with wave.open(out, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(_WAVE_RATE)
            wf.writeframes(samples.tobytes())
        out.seek(0)
        return out

    def _get_sound(self, name: str) -> pygame.mixer.Sound | None:
        if name in self._sounds:
            return self._sounds[name]
        spec = _SFX_SPECS.get(name)
        if spec is None:
            return None
        try:
            sound = pygame.mixer.Sound(self._build_wav(*spec))
            sound.set_volume(self.sfx_volume)
            self._sounds[name] = sound
            return sound
        except Exception:
            return None

    # --- public API ----------------------------------------------------------
    def play(self, name: str) -> None:
        if name not in SFX_NAMES:
            return
        self.ensure_init()
        if not self.enabled or not self._initialized:
            return
        try:
            sound = self._get_sound(name)
            if sound is not None:
                sound.play()
        except Exception:
            # Never let audio break gameplay.
            pass

    def set_sfx_volume(self, volume: float) -> None:
        self.sfx_volume = max(0.0, min(1.0, volume))
        for sound in self._sounds.values():
            try:
                sound.set_volume(self.sfx_volume)
            except Exception:
                pass

    def set_music_volume(self, volume: float) -> None:
        self.music_volume = max(0.0, min(1.0, volume))

    def toggle_sfx(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def toggle_music(self) -> bool:
        self.music_enabled = not self.music_enabled
        return self.music_enabled

    def play_music(self) -> None:
        """Hook for background music. SFX-only build: intentionally silent."""
        return None

    def stop_music(self) -> None:
        return None


# --- module-level singleton -------------------------------------------------
# Any system (combat, progression, level manager, menus) can emit SFX through
# :func:`sfx` without holding a reference to the manager. This keeps audio
# decoupled and fully web-safe: if the mixer never inits (headless / blocked
# autoplay) every call is a silent no-op.
_MANAGER: AudioManager | None = None


def get_audio() -> AudioManager:
    global _MANAGER
    if _MANAGER is None:
        _MANAGER = AudioManager()
    return _MANAGER


def init_audio() -> AudioManager:
    return get_audio()


def sfx(name: str) -> None:
    """Play a sound effect. Safe no-op if audio is disabled or unavailable."""
    try:
        get_audio().play(name)
    except Exception:
        pass


def set_sfx_volume(volume: float) -> None:
    get_audio().set_sfx_volume(volume)


def set_music_volume(volume: float) -> None:
    get_audio().set_music_volume(volume)


def toggle_sfx() -> bool:
    return get_audio().toggle_sfx()


def toggle_music() -> bool:
    return get_audio().toggle_music()
