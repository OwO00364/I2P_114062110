from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from src.core.services import input_manager
from src.utils import Logger
from typing import override
from .component import UIComponent

class Bar(UIComponent):
    img_filler: Sprite
    img_empty_bar: Sprite
    bar_rect: pg.Rect
    fullness: float = 1.0
    img_filler_path: str
    height: int

    def __init__(
        self,
        img_filler_path: str, img_empty_bar_path:str,
        x: int, y: int, width: int, height: int, initial_fullness: float
    ):
        # for updating the filler size
        self.img_filler_path = img_filler_path
        self.height = height
        
        # initialize sprites and rect
        self.img_empty_bar = Sprite(img_empty_bar_path, (width, height))
        self.img_filler = Sprite(img_filler_path, (width, height))
        self.bar_rect = pg.Rect(x, y, width, height)
        self.fullness = max(0.0, min(1.0, initial_fullness))

    @override
    def update(self, dt: float) -> None:
        self.img_filler = Sprite(self.img_filler_path, (int(self.bar_rect.width * self.fullness), self.height))
        pass
    
    @override
    def draw(self, screen: pg.Surface) -> None:
        _ = screen.blit(self.img_empty_bar.image, self.bar_rect)
        _ = screen.blit(self.img_filler.image, self.bar_rect)
        pass
