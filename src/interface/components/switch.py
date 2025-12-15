from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from src.core.services import input_manager
from src.utils import Logger
from typing import Callable, override
from .component import UIComponent

class Switch(UIComponent):
    img_switch: Sprite | None
    switch_state: bool
    img_state_on: Sprite
    img_state_off: Sprite | None
    hitbox: pg.Rect
    on_state: Callable[[], None] | None
    off_state: Callable[[], None] | None

    def __init__(
        self,
        img_off_path: str|None, img_on_path:str,
        x: int, y: int, width: int, height: int,
        on_state: Callable[[], None] | None = None, off_state: Callable[[], None] | None = None
    ):
        if img_off_path is None:
            self.img_state_off = None
        else:
            self.img_state_off = Sprite(img_off_path, (width, height))
        self.hitbox = pg.Rect(x, y, width, height)
        self.img_state_on = Sprite(img_on_path, (width, height))
        self.img_switch = self.img_state_off
        self.switch_state = False
        self.on_state = on_state
        self.off_state = off_state

    def set_state(self, state: bool) -> None:
        self.switch_state = state
        if self.switch_state:
            self.img_switch = self.img_state_on
        else:
            self.img_switch = self.img_state_off

    @override
    def update(self, dt: float) -> None:

        if self.hitbox.collidepoint(input_manager.mouse_pos) and input_manager.mouse_pressed(1):
            if self.switch_state:
                if self.off_state is not None:
                    self.switch_state = False
                    self.off_state()
                    self.img_switch = self.img_state_off
            else:
                if self.on_state is not None:
                    self.switch_state = True
                    self.on_state()
                    self.img_switch = self.img_state_on
    
    @override
    def draw(self, screen: pg.Surface) -> None:
        if self.img_switch is not None:
            _ = screen.blit(self.img_switch.image, self.hitbox)