from __future__ import annotations
import pygame as pg

from src.sprites import Sprite
from .component import UIComponent
from src.interface.components.bar import Bar
from src.utils.definition import Position, Monster, Stat_Dict, Effect_Path_Dict
from src.core.services import resource_manager
from typing import override

class Monster_display(UIComponent):
    back: Sprite
    hitbox: pg.Rect
    monster_sprite: Sprite
    monster: Monster  # Store reference to the monster data
    hp_bar: Bar
    effects_sprites: list[Sprite]

    def __init__(self, monster: Monster, x: int, y: int, width: int, height: int, 
                 back_path: str = "UI/raw/UI_Flat_Banner03a.png",):
        self.monster = monster  # Keep reference to update HP
        self.back = Sprite(back_path, (width, height))
        self.hitbox = pg.Rect(x, y, width, height)
        self.effects_sprites = []  # Initialize as instance attribute
        
        if monster["evolved"]:
            self.monster_sprite = Sprite(Stat_Dict[monster["name"]]["ev_sprite_path"], (width//5, width//5))
        else:
            self.monster_sprite = Sprite(Stat_Dict[monster["name"]]["sprite_path"], (width//5, width//5))
        hp_percent = 100 * monster["hp"] / max(1, Stat_Dict[monster["name"]]["max_hp"](monster["level"]))  # Avoid division by zero
        self.hp_bar = Bar("UI/raw/UI_Flat_BarFill01a.png", "UI/raw/UI_Flat_Bar13a.png",
                          x + width*27//100, y + height//3, 2*width//3, height//5, hp_percent)
        for i, effect in enumerate(monster["effects"]):
            if effect in Effect_Path_Dict:
                effect_sprite = Sprite(Effect_Path_Dict[effect], (height//4, height//4))
                effect_sprite.update_pos(Position(x + width - (i+1)*(height//4 + 5), y + height - height*2//5))
                self.effects_sprites.append(effect_sprite)

    @override
    def update(self, dt: float) -> None:
        hp_percent = self.monster["hp"] / max(1, Stat_Dict[self.monster["name"]]["max_hp"](self.monster["level"]))
        self.hp_bar.fullness = max(0.0, min(1.0, hp_percent))
        self.hp_bar.update(dt)

    @override
    def draw(self, screen: pg.Surface) -> None:
        screen.blit(self.back.image, self.hitbox)
        screen.blit(self.monster_sprite.image, (self.hitbox.x + self.hitbox.width*3//50, self.hitbox.y))
        self.hp_bar.draw(screen)
        font = resource_manager.get_font("Minecraft.ttf", self.hitbox.width // 10)
        name_surf = font.render(self.monster["name"], True, (0, 0, 0))
        level_surf = font.render(f"Lv. {self.monster['level']}", True, (0, 0, 0))
        screen.blit(name_surf, (self.hitbox.x + self.hitbox.width*3//10, self.hitbox.y + self.hitbox.height//14))
        screen.blit(level_surf, (self.hitbox.x + self.hitbox.width*3//10, self.hitbox.y + self.hitbox.height*4//7))
        for effect_sprite in self.effects_sprites:
            effect_sprite.draw(screen)
        if not self.monster["alive"]:
            dim = pg.Surface((self.hitbox.width, self.hitbox.height))
            dim.set_alpha(150)
            dim.fill((0, 0, 0))
            screen.blit(dim, (self.hitbox.x, self.hitbox.y))
            cross = Sprite("UI/raw/UI_Flat_IconCross01a.png", (self.hitbox.width//5, self.hitbox.width//5))
            screen.blit(cross.image, (self.hitbox.x + self.hitbox.width*3//50, self.hitbox.y))