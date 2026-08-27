"""Main menu presentation and interaction — Paper Garden scrapbook style.

Three screens share one visual language: the title menu, a HOW TO PLAY card,
and a small SETTINGS panel (audio only, web-safe). All buttons route through
:class:`ui.widgets.Button` so desktop mouse and mobile touch taps both work
(the game translates pointer/touch into logical coordinates before calling
``handle_click``).
"""

import math
from collections.abc import Callable

import pygame

from game.settings import (
    COLOR_BTN_CORAL,
    COLOR_BTN_INK,
    COLOR_BTN_MINT,
    COLOR_MUTED,
    COLOR_PAPER,
    COLOR_PAPER_GRID,
    COLOR_PAPER_GRID_PINK,
    COLOR_PENCIL_BODY,
    COLOR_PENCIL_TIP,
    COLOR_STAR_DRAW,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from systems.audio_manager import get_audio
from ui.mission_ui import _draw_flower, _draw_star, _draw_tape
from ui.widgets import Button


class MainMenu:
    def __init__(self, start_action: Callable[[], None], exit_action: Callable[[], None]) -> None:
        self.screen = "menu"
        self.time = 0.0
        self.start_action = start_action
        self.exit_action = exit_action
        self.title_font = pygame.font.Font(None, 96)
        self.subtitle_font = pygame.font.Font(None, 34)
        self.button_font = pygame.font.Font(None, 28)
        self.small_font = pygame.font.Font(None, 21)
        self.howto_font = pygame.font.Font(None, 26)

        self.menu_buttons = [
            Button("START MISSION", (SCREEN_WIDTH // 2, 408), (360, 64), self._start, COLOR_BTN_CORAL),
            Button("HOW TO PLAY", (SCREEN_WIDTH // 2, 486), (360, 60), self._howto, COLOR_BTN_MINT),
            Button("SETTINGS", (SCREEN_WIDTH // 2, 560), (360, 60), self._settings),
        ]
        self.back_button = Button("BACK", (SCREEN_WIDTH // 2, 650), (240, 56), self._to_menu)

        audio = get_audio()
        self.btn_sfx = Button("", (470, 410), (260, 62), self._toggle_sfx)
        self.btn_music = Button("", (810, 410), (260, 62), self._toggle_music)
        self.btn_sfx_down = Button("SFX -", (380, 500), (130, 58), lambda: self._volume("sfx", -0.1))
        self.btn_sfx_up = Button("SFX +", (560, 500), (130, 58), lambda: self._volume("sfx", 0.1))
        self.btn_music_down = Button("MUSIC -", (720, 500), (130, 58), lambda: self._volume("music", -0.1))
        self.btn_music_up = Button("MUSIC +", (900, 500), (130, 58), lambda: self._volume("music", 0.1))
        self._refresh_settings_labels()

    # --- screen transitions ---------------------------------------------------
    def _start(self) -> None:
        self.start_action()

    def _howto(self) -> None:
        self.screen = "howto"

    def _settings(self) -> None:
        self.screen = "settings"

    def _to_menu(self) -> None:
        self.screen = "menu"

    def _refresh_settings_labels(self) -> None:
        audio = get_audio()
        self.btn_sfx.label = f"SFX: {'ON' if audio.enabled else 'OFF'}"
        self.btn_music.label = f"MUSIC: {'ON' if audio.music_enabled else 'OFF'}"

    def _toggle_sfx(self) -> None:
        get_audio().toggle_sfx()
        self._refresh_settings_labels()

    def _toggle_music(self) -> None:
        get_audio().toggle_music()
        self._refresh_settings_labels()

    def _volume(self, kind: str, delta: float) -> None:
        audio = get_audio()
        if kind == "sfx":
            audio.set_sfx_volume(audio.sfx_volume + delta)
        else:
            audio.set_music_volume(audio.music_volume + delta)

    # --- update / input -------------------------------------------------------
    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        self.time += dt
        buttons = self._active_buttons()
        for button in buttons:
            button.update(dt, mouse_position)

    def _active_buttons(self):
        if self.screen == "menu":
            return self.menu_buttons
        if self.screen == "howto":
            return [self.back_button]
        return [self.btn_sfx, self.btn_music, self.btn_sfx_down, self.btn_sfx_up, self.btn_music_down, self.btn_music_up, self.back_button]

    def handle_click(self, mouse_position: pygame.Vector2) -> None:
        for button in self._active_buttons():
            if button.handle_click(mouse_position):
                break

    # --- drawing ---------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        self._draw_paper(surface)
        if self.screen == "menu":
            self._draw_menu(surface)
        elif self.screen == "howto":
            self._draw_howto(surface)
        else:
            self._draw_settings(surface)

    def _draw_paper(self, surface: pygame.Surface) -> None:
        surface.fill(COLOR_PAPER)
        # hand-drawn grid with pink accents every 4th line
        for x_pos in range(0, SCREEN_WIDTH, 64):
            color = COLOR_PAPER_GRID_PINK if (x_pos // 64) % 4 == 0 else COLOR_PAPER_GRID
            pygame.draw.line(surface, color, (x_pos, 0), (x_pos, SCREEN_HEIGHT), 1)
        for y_pos in range(0, SCREEN_HEIGHT, 64):
            color = COLOR_PAPER_GRID_PINK if (y_pos // 64) % 4 == 0 else COLOR_PAPER_GRID
            pygame.draw.line(surface, color, (0, y_pos), (SCREEN_WIDTH, y_pos), 1)
        # corner doodles
        _draw_flower(surface, (120, 120), 34)
        _draw_flower(surface, (SCREEN_WIDTH - 120, SCREEN_HEIGHT - 120), 30)
        _draw_star(surface, (200, SCREEN_HEIGHT - 150), 16, COLOR_STAR_DRAW)
        _draw_star(surface, (SCREEN_WIDTH - 200, 150), 13, COLOR_STAR_DRAW)
        # a pencil doodle on the right
        self._draw_pencil(surface, (SCREEN_WIDTH - 90, 250))
        # tape strips
        _draw_tape(surface, SCREEN_WIDTH // 2 - 230, 150, -8)
        _draw_tape(surface, SCREEN_WIDTH // 2 + 130, 150, 8)

    def _draw_menu(self, surface: pygame.Surface) -> None:
        pulse = (math.sin(self.time * 2.0) + 1.0) * 0.5
        title_col = (
            int(COLOR_BTN_CORAL[0] + (255 - COLOR_BTN_CORAL[0]) * 0.0),
            COLOR_BTN_CORAL[1],
            COLOR_BTN_CORAL[2],
        )
        title = self.title_font.render("MENG: IRON FRONT", True, title_col)
        subtitle = self.subtitle_font.render("PAPER GARDEN", True, COLOR_BTN_INK)
        journal = self.small_font.render("MENG'S JOURNAL", True, COLOR_MUTED)
        surface.blit(title, title.get_rect(center=(SCREEN_WIDTH // 2, 210)))
        surface.blit(subtitle, subtitle.get_rect(center=(SCREEN_WIDTH // 2, 282)))
        surface.blit(journal, journal.get_rect(center=(SCREEN_WIDTH // 2, 320)))
        for button in self.menu_buttons:
            button.draw(surface, self.button_font)

    def _draw_howto(self, surface: pygame.Surface) -> None:
        card = pygame.Rect(0, 0, 720, 440)
        card.center = (SCREEN_WIDTH // 2, 320)
        pygame.draw.rect(surface, (255, 248, 232), card, border_radius=14)
        pygame.draw.rect(surface, COLOR_BTN_INK, card, 2, border_radius=14)
        _draw_tape(surface, card.centerx - 110, card.top, -6)
        heading = self.subtitle_font.render("HOW TO PLAY", True, COLOR_BTN_CORAL)
        surface.blit(heading, heading.get_rect(center=(card.centerx, card.top + 38)))
        lines = [
            "DESKTOP",
            "WASD / ARROWS  -  MOVE",
            "MOUSE  -  AIM",
            "LEFT CLICK  -  FIRE",
            "ESC  -  PAUSE      F3  -  DEBUG",
            "",
            "MOBILE (LANDSCAPE)",
            "LEFT STICK  -  MOVE",
            "RIGHT SIDE  -  AIM",
            "FIRE BUTTON  -  SHOOT",
            "TOP-RIGHT  -  PAUSE",
        ]
        y = card.top + 86
        for line in lines:
            is_head = line in ("DESKTOP", "MOBILE (LANDSCAPE)")
            font = self.subtitle_font if is_head else self.howto_font
            col = COLOR_BTN_MINT if is_head else COLOR_BTN_INK
            rendered = font.render(line, True, col)
            surface.blit(rendered, rendered.get_rect(center=(card.centerx, y)))
            y += 34 if is_head else 30
        self.back_button.draw(surface, self.button_font)

    def _draw_settings(self, surface: pygame.Surface) -> None:
        card = pygame.Rect(0, 0, 760, 380)
        card.center = (SCREEN_WIDTH // 2, 320)
        pygame.draw.rect(surface, (255, 248, 232), card, border_radius=14)
        pygame.draw.rect(surface, COLOR_BTN_INK, card, 2, border_radius=14)
        _draw_tape(surface, card.centerx - 110, card.top, -6)
        heading = self.subtitle_font.render("SETTINGS", True, COLOR_BTN_CORAL)
        surface.blit(heading, heading.get_rect(center=(card.centerx, card.top + 38)))
        note = self.small_font.render("Audio is synthesized in-code (no files) and web-safe.", True, COLOR_MUTED)
        surface.blit(note, note.get_rect(center=(card.centerx, card.top + 74)))
        for button in (self.btn_sfx, self.btn_music, self.btn_sfx_down, self.btn_sfx_up, self.btn_music_down, self.btn_music_up):
            button.draw(surface, self.button_font)
        self.back_button.draw(surface, self.button_font)

    def _draw_pencil(self, surface: pygame.Surface, topleft: tuple[int, int]) -> None:
        x, y = topleft
        pygame.draw.rect(surface, COLOR_PENCIL_BODY, (x, y, 16, 150), border_radius=4)
        pygame.draw.polygon(surface, COLOR_PENCIL_TIP, [(x, y + 150), (x + 16, y + 150), (x + 8, y + 170)])
        pygame.draw.rect(surface, (250, 240, 210), pygame.Rect(x, y - 26, 16, 22), border_radius=4)
