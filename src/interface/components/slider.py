from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from src.core.services import input_manager
from src.utils import Logger
from typing import Callable, override
from .component import UIComponent
from src.interface.components.button import Button
from src.interface.components.bar import Bar

class Slider(UIComponent):
    thumb: Button
    track: Bar
    hitbox: pg.Rect
    on_value_change: Callable[[float], None] | None

    def __init__(
            self,
            bar_filler_img_path: str,
            bar_empty_img_path: str,
            thumb_img_path: str,
            thumb_img_hovered_path: str,
            x: int,
            y: int,
            width: int,
            height: int,
            initial_fullness: float,
            on_value_change: Callable[[float], None] | None = None
    ):
        init_ratio = max(0.0, min(1.0, initial_fullness / 100.0))

        # Initialize track bar
        self.track = Bar(bar_filler_img_path, bar_empty_img_path, x, y + 10, width, height - 20, initial_fullness)
        self.track.fullness = init_ratio
        self.hitbox = pg.Rect(x, y, width, height)
        
        # Initialize thumb button
        self.thumb = Button(thumb_img_path, thumb_img_hovered_path, x, y - 5, height // 2, height, self.drag_thumb)
        self.thumb.hitbox.x = x + int((width - self.thumb.hitbox.width) * init_ratio)
        self.thumb.can_hold = True

        # determine slider function
        self.on_value_change = on_value_change

    def drag_thumb(self) -> None:
        mouse_x, _ = input_manager.mouse_pos
        raw_offset = mouse_x - self.hitbox.x - (self.thumb.hitbox.width // 2)
        max_offset = self.hitbox.width - self.thumb.hitbox.width
        relative_x = max(0, min(max_offset, raw_offset))

        fullness_ratio = relative_x / max(1, max_offset)
        self.track.fullness = fullness_ratio
        self.thumb.hitbox.x = self.hitbox.x + relative_x
        
        if self.on_value_change is not None:
            self.on_value_change(self.track.fullness)

    @override
    def update(self, dt: float) -> None:
        self.thumb.update(dt)
        self.track.update(dt)

    @override
    def draw(self, screen: pg.Surface) -> None:
        self.track.draw(screen)
        self.thumb.draw(screen)
