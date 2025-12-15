from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from src.core.services import input_manager
from src.utils import Logger
from typing import Callable, override
from .component import UIComponent

class Button(UIComponent):
    img_button: Sprite | None
    img_button_default: Sprite | None
    img_button_hover: Sprite
    hitbox: pg.Rect
    on_click: Callable[[], None] | None
    is_hovered: bool = False
    can_hold: bool = False
    holding: bool = False

    def __init__(
        self,
        img_path: str, img_hovered_path:str,
        x: int, y: int, width: int, height: int,
        on_click: Callable[[], None] | None = None
    ):
        self.img_button_default = Sprite(img_path, (width, height))
        self.hitbox = pg.Rect(x, y, width, height)
        
        self.img_button_hover = Sprite(img_hovered_path, (width, height))
        self.img_button = self.img_button_default
        self.on_click = on_click

    @override
    def update(self, dt: float) -> None:

        if self.hitbox.collidepoint(input_manager.mouse_pos):
            self.is_hovered = True
        else:
            self.is_hovered = False

        # Check if button can be held down
        if self.is_hovered:
            self.img_button = self.img_button_hover
            if input_manager.mouse_pressed(1):
                if self.can_hold:
                    self.holding = True
                else:
                    if self.on_click is not None:
                        self.on_click()
        elif self.holding and self.on_click is not None:
            self.img_button = self.img_button_hover
            if input_manager.mouse_down(1):
                self.on_click()
            else:
                self.holding = False
        else:
            self.img_button = self.img_button_default
                
    
    @override
    def draw(self, screen: pg.Surface) -> None:
        if self.img_button is not None:
            _ = screen.blit(self.img_button.image, self.hitbox)


def main():
    import sys
    import os
    
    pg.init()

    WIDTH, HEIGHT = 800, 800
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    pg.display.set_caption("Button Test")
    clock = pg.time.Clock()
    
    bg_color = (0, 0, 0)
    def on_button_click():
        nonlocal bg_color
        if bg_color == (0, 0, 0):
            bg_color = (255, 255, 255)
        else:
            bg_color = (0, 0, 0)
        
    button = Button(
        img_path="UI/button_play.png",
        img_hovered_path="UI/button_play_hover.png",
        x=WIDTH // 2 - 50,
        y=HEIGHT // 2 - 50,
        width=100,
        height=100,
        on_click=on_button_click
    )
    
    running = True
    dt = 0
    
    while running:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False
            input_manager.handle_events(event)
        
        dt = clock.tick(60) / 1000.0
        button.update(dt)
        
        input_manager.reset()
        
        _ = screen.fill(bg_color)
        
        button.draw(screen)
        
        pg.display.flip()
    
    pg.quit()


if __name__ == "__main__":
    main()
