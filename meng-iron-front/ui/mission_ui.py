"""Paper Garden mission presentation: intro card, complete screen, and banners.

All visuals are scrapbook-styled (cream paper, tape, stars, pastel accents) and
render fully without any external art so the level stays zero-asset playable.
"""

from collections.abc import Callable

import pygame

from game.settings import (
    COLOR_ACCENT,
    COLOR_CORAL,
    COLOR_CREAM,
    COLOR_HEART,
    COLOR_INK_BROWN,
    COLOR_LAVENDER,
    COLOR_MINT,
    COLOR_MISSION_BANNER,
    COLOR_MISSION_PAPER,
    COLOR_TAPE_BLUE,
    COLOR_MUTED,
    COLOR_PRIMARY,
    COLOR_STAR_DRAW,
    COLOR_STICKER_WHITE,
    COLOR_TEXT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from ui.widgets import Button


class Banner:
    """Transient centered text used for wave announcements and warnings."""

    def __init__(self) -> None:
        self.title = ""
        self.subtitle = ""
        self.remaining = 0.0
        self.duration = 1.0
        self.title_font = pygame.font.Font(None, 76)
        self.subtitle_font = pygame.font.Font(None, 30)
        self._shown = False

    def show(self, title: str, subtitle: str = "", duration: float = 2.0) -> None:
        self.title = title
        self.subtitle = subtitle
        self.duration = max(0.1, duration)
        self.remaining = self.duration
        self._shown = True

    @property
    def active(self) -> bool:
        return self._shown and self.remaining > 0

    def update(self, dt: float) -> None:
        if not self._shown:
            return
        self.remaining = max(0.0, self.remaining - dt)
        if self.remaining <= 0:
            self._shown = False

    def draw(self, surface: pygame.Surface) -> None:
        if not self.active:
            return
        progress = 1.0 - self.remaining / self.duration
        # Fade in quickly, hold, fade out near the end.
        if progress < 0.15:
            alpha = progress / 0.15
        elif progress > 0.8:
            alpha = (1.0 - progress) / 0.2
        else:
            alpha = 1.0
        alpha = max(0.0, min(1.0, alpha))

        title_surface = self.title_font.render(self.title, True, COLOR_MISSION_BANNER)
        title_surface.set_alpha(int(255 * alpha))
        surface.blit(title_surface, title_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 18)))

        if self.subtitle:
            sub_surface = self.subtitle_font.render(self.subtitle, True, COLOR_TEXT)
            sub_surface.set_alpha(int(255 * alpha))
            surface.blit(sub_surface, sub_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 34)))


class MissionIntro:
    """The MENG'S JOURNAL mission card shown before Wave 1."""

    @staticmethod
    def draw(surface: pygame.Surface, progress: float) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 5, 15, 210))
        surface.blit(overlay, (0, 0))

        card_width = 640
        card_height = 400
        card = pygame.Rect(0, 0, card_width, card_height)
        card.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        _draw_paper_card(surface, card, COLOR_MISSION_PAPER)

        # Tape strips on the corners.
        _draw_tape(surface, card.left + 60, card.top - 6, -18)
        _draw_tape(surface, card.right - 60, card.top - 6, 16)
        _draw_tape(surface, card.left + 70, card.bottom + 6, 12)
        _draw_tape(surface, card.right - 70, card.bottom + 6, -14)

        title_font = pygame.font.Font(None, 46)
        head_font = pygame.font.Font(None, 30)
        body_font = pygame.font.Font(None, 26)

        journal = title_font.render("MENG'S JOURNAL", True, COLOR_INK_BROWN)
        surface.blit(journal, journal.get_rect(center=(card.centerx, card.top + 64)))

        mission = head_font.render("MISSION 01", True, COLOR_PRIMARY)
        surface.blit(mission, mission.get_rect(center=(card.centerx, card.top + 122)))

        name = title_font.render("PAPER GARDEN", True, COLOR_CORAL)
        surface.blit(name, name.get_rect(center=(card.centerx, card.top + 174)))

        keep = body_font.render("KEEP THE PAGE SAFE", True, COLOR_MUTED)
        surface.blit(keep, keep.get_rect(center=(card.centerx, card.top + 232)))

        prompt = body_font.render("CLICK or PRESS ANY KEY to begin", True, COLOR_ACCENT)
        surface.blit(prompt, prompt.get_rect(center=(card.centerx, card.top + 300)))

        # Decorative stars.
        for star_x, star_y, star_size in (
            (card.left + 40, card.top + 40, 12),
            (card.right - 40, card.bottom - 40, 14),
            (card.right - 50, card.top + 50, 9),
        ):
            _draw_star(surface, (star_x, star_y), star_size, COLOR_STAR_DRAW)


class MissionComplete:
    """The end-of-level statistics page with PLAY AGAIN / MAIN MENU options."""

    def __init__(self, play_again: Callable[[], None], main_menu: Callable[[], None]) -> None:
        self.title_font = pygame.font.Font(None, 74)
        self.subtitle_font = pygame.font.Font(None, 32)
        self.stat_font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 20)
        self.buttons = [
            Button("PLAY AGAIN", (SCREEN_WIDTH // 2 - 175, 556), (320, 58), play_again),
            Button("MAIN MENU", (SCREEN_WIDTH // 2 + 175, 556), (320, 58), main_menu),
        ]

    def update(self, dt: float, mouse_position: pygame.Vector2) -> None:
        for button in self.buttons:
            button.update(dt, mouse_position)

    def handle_click(self, mouse_position: pygame.Vector2) -> bool:
        for button in self.buttons:
            if button.handle_click(mouse_position):
                return True
        return False

    def draw(
        self,
        surface: pygame.Surface,
        score: int,
        kills: int,
        time_text: str,
        damage_taken: int,
        level_reached: int,
        upgrades: int,
    ) -> None:
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((3, 5, 15, 226))
        surface.blit(overlay, (0, 0))

        card = pygame.Rect(0, 0, 700, 470)
        card.center = (SCREEN_WIDTH // 2, 300)
        _draw_paper_card(surface, card, COLOR_MISSION_PAPER)
        _draw_tape(surface, card.left + 70, card.top - 6, -16)
        _draw_tape(surface, card.right - 70, card.top - 6, 18)

        title = self.title_font.render("MISSION COMPLETE", True, COLOR_CORAL)
        surface.blit(title, title.get_rect(center=(card.centerx, card.top + 56)))
        sub = self.subtitle_font.render("PAPER GARDEN CLEARED", True, COLOR_PRIMARY)
        surface.blit(sub, sub.get_rect(center=(card.centerx, card.top + 106)))
        commander = self.small_font.render("COMMANDER MENG", True, COLOR_MUTED)
        surface.blit(commander, commander.get_rect(center=(card.centerx, card.top + 134)))

        stats = [
            ("SCORE", f"{score:06d}"),
            ("KILLS", f"{kills:03d}"),
            ("TIME", time_text),
            ("DAMAGE TAKEN", f"{damage_taken:04d}"),
            ("LEVEL REACHED", f"{level_reached:02d}"),
            ("UPGRADES", f"{upgrades:02d}"),
        ]
        for index, (label, value) in enumerate(stats):
            y = card.top + 178 + index * 42
            label_text = self.small_font.render(label, True, COLOR_MUTED)
            value_text = self.stat_font.render(value, True, COLOR_TEXT)
            surface.blit(label_text, label_text.get_rect(midright=(card.centerx - 30, y + 8)))
            surface.blit(value_text, value_text.get_rect(midleft=(card.centerx + 30, y)))

        for button in self.buttons:
            button.draw(surface, self.stat_font)


def _draw_paper_card(surface: pygame.Surface, rect: pygame.Rect, color: tuple[int, int, int]) -> None:
    pygame.draw.rect(surface, color, rect, border_radius=18)
    pygame.draw.rect(surface, COLOR_INK_BROWN, rect, 3, border_radius=18)
    # Hand-drawn inner border.
    inner = rect.inflate(-16, -16)
    pygame.draw.rect(surface, COLOR_CORAL, inner, 2, border_radius=12)
    # Soft corner flowers.
    for corner in ((rect.left + 36, rect.top + 36), (rect.right - 36, rect.bottom - 36)):
        _draw_flower(surface, corner, 13)


def _draw_tape(surface: pygame.Surface, x: int, y: int, angle: float) -> None:
    tape = pygame.Surface((120, 38), pygame.SRCALPHA)
    pygame.draw.rect(tape, COLOR_TAPE_BLUE, (0, 0, 120, 38))
    pygame.draw.rect(tape, (255, 255, 255, 60), (0, 0, 120, 10))
    rotated = pygame.transform.rotate(tape, angle)
    surface.blit(rotated, (x - rotated.get_width() // 2, y - rotated.get_height() // 2))


def _draw_star(surface: pygame.Surface, center: tuple[float, float], radius: float, color: tuple[int, int, int]) -> None:
    import math

    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        point_radius = radius if index % 2 == 0 else radius * 0.45
        points.append((center[0] + math.cos(angle) * point_radius, center[1] + math.sin(angle) * point_radius))
    pygame.draw.polygon(surface, color, points)


def _draw_flower(surface: pygame.Surface, center: tuple[float, float], radius: float) -> None:
    for index in range(5):
        angle = index * 72
        petal = center + pygame.Vector2(1, 0).rotate(angle) * radius
        pygame.draw.circle(surface, COLOR_LAVENDER, (int(petal.x), int(petal.y)), radius // 2 + 2)
    pygame.draw.circle(surface, COLOR_HEART, center, radius // 2 + 1)
