"""Mobile touch input — virtual joystick, aim and fire.

Feeds the shared :class:`input.input_manager.InputManager` so the Player never
needs to know whether movement/aim/fire came from a keyboard, a mouse or a
finger. Each finger is tracked independently (move / aim / fire) so left-thumb
movement and right-thumb aim+fire can happen at the same time (multi-touch
safe). All coordinates are supplied already in the game's logical 1280x720
space by the caller.
"""

import pygame

from game.settings import (
    TOUCH_FIRE_BUTTON,
    TOUCH_FIRE_RADIUS,
    TOUCH_JOYSTICK_DEAD_ZONE,
    TOUCH_JOYSTICK_MAX_RADIUS,
    TOUCH_MOVE_ZONE_WIDTH,
)
from input.input_manager import InputManager


class TouchManager:
    def __init__(self, input_manager: InputManager) -> None:
        self.input = input_manager
        self.move_finger = None
        self.aim_finger = None
        self.fire_finger = None
        self.joy_origin = None
        self.joy_current = None

    # --- public API used by the game event loop -------------------------------
    def on_down(self, finger_id: int, position: "tuple[float, float]") -> None:
        pos = tuple(position)
        self.input.touch_active = True
        if pos[0] <= TOUCH_MOVE_ZONE_WIDTH:
            if self.move_finger is None:
                self.move_finger = finger_id
                self.joy_origin = pos
                self.joy_current = pos
                self.input.set_touch_movement(pygame.Vector2(0, 0))
            return
        # right side: fire button first, else aim
        fire = TOUCH_FIRE_BUTTON
        if (pos[0] - fire[0]) ** 2 + (pos[1] - fire[1]) ** 2 <= TOUCH_FIRE_RADIUS ** 2:
            if self.fire_finger is None:
                self.fire_finger = finger_id
                self.input.set_touch_fire(True)
            return
        if self.aim_finger is None:
            self.aim_finger = finger_id
            self.input.set_touch_aim(pygame.Vector2(pos))

    def on_motion(self, finger_id: int, position: "tuple[float, float]") -> None:
        pos = tuple(position)
        if finger_id == self.move_finger and self.joy_origin is not None:
            self.joy_current = pos
            self._update_joystick()
        elif finger_id == self.aim_finger:
            self.input.set_touch_aim(pygame.Vector2(pos))

    def on_up(self, finger_id: int) -> None:
        if finger_id == self.move_finger:
            self.move_finger = None
            self.joy_origin = None
            self.joy_current = None
            self.input.set_touch_movement(pygame.Vector2(0, 0))
        elif finger_id == self.aim_finger:
            self.aim_finger = None
        elif finger_id == self.fire_finger:
            self.fire_finger = None
            self.input.set_touch_fire(False)
        if self.move_finger is None and self.aim_finger is None and self.fire_finger is None:
            self.input.touch_active = False

    # --- internals ------------------------------------------------------------
    def _update_joystick(self) -> None:
        import pygame

        origin = pygame.Vector2(self.joy_origin)
        current = pygame.Vector2(self.joy_current)
        vector = current - origin
        max_radius = TOUCH_JOYSTICK_MAX_RADIUS
        distance = vector.length()
        if distance < max_radius * TOUCH_JOYSTICK_DEAD_ZONE:
            self.input.set_touch_movement(pygame.Vector2(0, 0))
            return
        if distance > max_radius:
            vector.scale_to_length(max_radius)
        self.input.set_touch_movement(vector / max_radius)

    def reset(self) -> None:
        self.move_finger = None
        self.aim_finger = None
        self.fire_finger = None
        self.joy_origin = None
        self.joy_current = None
        self.input.set_touch_movement(pygame.Vector2(0, 0))
        self.input.set_touch_fire(False)
        self.input.touch_active = False
