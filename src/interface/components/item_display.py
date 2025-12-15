from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from .component import UIComponent
from src.interface.components.text import Text
from src.utils.definition import Position, Item, Item_dicts
from src.core.services import resource_manager
from typing import override

class Item_display(UIComponent):
    hitbox: pg.Rect
    item_sprite: Sprite
    name_text: Text
    quantity_text: Text
    price_text: Text | None
    item: Item  # Store reference for dynamic updates
    show_price: bool

    def __init__(self, item: Item, x: int, y: int, width: int, height: int, show_price: bool = False):
        self.item = item
        self.hitbox = pg.Rect(x, y, width, height)
        self.show_price = show_price
        
        # Item sprite
        self.item_sprite = Sprite(Item_dicts[item["name"]]["sprite_path"], (width//4, width//4))
        self.item_sprite.update_pos(Position(x + 10, y + (height - width//4)//2))

        self.name_text = Text(item["name"], "Minecraft.ttf", x + width//3, y, min( 280//len(item["name"]) , 20 ) )
        self.quantity_text = Text(f"x{item['count']}", "Minecraft.ttf", x + width//3, y + 30, 20)
        
        # Price text (optional)
        if show_price:
            self.price_text = Text(f"${Item_dicts[item['name']]["price"]}", "Minecraft.ttf", x + width - 60, y + 30, 20)
        else:
            self.price_text = None

    @override
    def update(self, dt: float) -> None:
        # Update quantity text if item count changes
        self.quantity_text.update_text(f"x{self.item['count']}")

    @override
    def draw(self, screen: pg.Surface) -> None:
        self.item_sprite.draw(screen)
        self.name_text.draw(screen)
        self.quantity_text.draw(screen)
        if self.show_price and self.price_text:
            self.price_text.draw(screen)
