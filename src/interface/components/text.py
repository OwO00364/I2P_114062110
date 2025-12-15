from __future__ import annotations
import pygame as pg

from src.core.services import resource_manager
from typing import override
from .component import UIComponent

class Text(UIComponent):
    
    text: str = ""
    font_path: str = "ttf"
    x: int
    y: int
    size: int
    color: tuple[int, int, int] = (0, 0, 0)
    

    def __init__(
        self,text: str, font_path: str, x: int, y: int, size: int
    ):
        self.text = text
        self.font_path = font_path
        self.x = x
        self.y = y
        self.size = size

    def update_text(self, new_text: str) -> None:
        self.text = new_text
        pass

    def update_size(self, new_size: int) -> None:
        self.size = new_size
        pass

    def update_color(self, new_color: tuple[int, int, int]) -> None:
        self.color = new_color
        pass

    def get_text(self) -> str:
        return self.text

    @override
    def update(self, dt: float) -> None:
        pass
    
    @override
    def draw(self, screen: pg.Surface) -> None:
        font = resource_manager.get_font(self.font_path, self.size)
        text_surface = font.render(self.text, True, self.color)
        screen.blit(text_surface, (self.x, self.y))
        pass
