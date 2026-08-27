"""Keyboard/mouse input abstraction with touch hooks for mobile/web."""

import pygame


class InputManager:
    def __init__(self) -> None:
        self.mouse_position = pygame.Vector2()
        self.touch_move = pygame.Vector2()
        self.touch_aim = pygame.Vector2()
        self.touch_fire = False
        # True once any FINGER event has been seen; drives mobile UI visibility.
        self.touch_active = False

    def update_pointer(self, logical_position: tuple[float, float]) -> None:
        self.mouse_position.update(logical_position)

    def movement_vector(self) -> pygame.Vector2:
        keys = pygame.key.get_pressed()
        x_axis = int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT])
        y_axis = int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])
        movement = pygame.Vector2(x_axis, y_axis) + self.touch_move
        if movement.length_squared() > 1:
            movement.normalize_ip()
        return movement

    def set_touch_movement(self, direction: pygame.Vector2) -> None:
        """Virtual joystick -> normalized movement vector."""
        self.touch_move = direction.copy()

    def set_touch_aim(self, position: pygame.Vector2) -> None:
        """Right-side touch -> turret aim target in logical coordinates."""
        self.touch_aim.update(position)
        self.touch_active = True

    def aim_position(self) -> pygame.Vector2:
        """Aim source: touch pointer when a touch device is active, else mouse."""
        return self.touch_aim if self.touch_active else self.mouse_position

    def firing(self) -> bool:
        return bool(pygame.mouse.get_pressed(num_buttons=3)[0]) or self.touch_fire

    def set_touch_fire(self, active: bool) -> None:
        """Mobile fire button -> continuous firing while held."""
        self.touch_fire = active
