from pygame import Rect
from .settings import GameSettings
from dataclasses import dataclass
from enum import Enum
from typing import overload, TypedDict, Protocol

MouseBtn = int
Key = int

Direction = Enum('Direction', ['UP', 'DOWN', 'LEFT', 'RIGHT', 'NONE'])

@dataclass
class Position:
    x: float
    y: float
    
    def copy(self):
        return Position(self.x, self.y)
        
    def distance_to(self, other: "Position") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5
        
@dataclass
class PositionCamera:
    x: int
    y: int
    
    def copy(self):
        return PositionCamera(self.x, self.y)
        
    def to_tuple(self) -> tuple[int, int]:
        return (self.x, self.y)
        
    def transform_position(self, position: Position) -> tuple[int, int]:
        return (int(position.x) - self.x, int(position.y) - self.y)
        
    def transform_position_as_position(self, position: Position) -> Position:
        return Position(int(position.x) - self.x, int(position.y) - self.y)
        
    def transform_rect(self, rect: Rect) -> Rect:
        return Rect(rect.x - self.x, rect.y - self.y, rect.width, rect.height)

@dataclass
class Teleport:
    pos: Position
    destination: str
    
    @overload
    def __init__(self, x: int, y: int, destination: str) -> None: ...
    @overload
    def __init__(self, pos: Position, destination: str) -> None: ...

    def __init__(self, *args, **kwargs):
        if isinstance(args[0], Position):
            self.pos = args[0]
            self.destination = args[1]
        else:
            x, y, dest = args
            self.pos = Position(x, y)
            self.destination = dest
    
    def to_dict(self):
        return {
            "x": self.pos.x // GameSettings.TILE_SIZE,
            "y": self.pos.y // GameSettings.TILE_SIZE,
            "destination": self.destination
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        return cls(data["x"] * GameSettings.TILE_SIZE, data["y"] * GameSettings.TILE_SIZE, data["destination"])
    
class Monster(TypedDict):
    name: str
    hp: int
    level: int
    xp: int
    evolved: bool
    alive: bool
    effects: list[str]

class Item(TypedDict):
    name: str
    count: int
    sprite_path: str
    price: int

def cal(lv: int, base: int, factor: float, ev: bool|None = None) -> int:
    if ev:
        return int((base + lv * factor) * 1.5)
    else:
        return int(base + lv * factor)

Stat_Dict ={
    "Pikachu": {"element":"electric", "max_hp": lambda lv: cal(lv,75,1), "atk": lambda lv,ev: cal(lv,20,0.5,ev), "def": lambda lv,ev: cal(lv,5,0.25,ev),
                "sprite_path":"menu_sprites/menusprite10.png", "ev_sprite_path":"menu_sprites/menusprite11.png"},
    "Charizard": {"element":"fire", "max_hp": lambda lv: cal(lv,75,1.5), "atk": lambda lv,ev: cal(lv,15,0.4,ev), "def": lambda lv,ev: cal(lv,10,0.3,ev),
                  "sprite_path":"menu_sprites/menusprite8.png", "ev_sprite_path":"menu_sprites/menusprite9.png"},
    "Blastoise": {"element":"wind", "max_hp": lambda lv: cal(lv,90,2), "atk": lambda lv,ev: cal(lv,15,0.6,ev), "def": lambda lv,ev: cal(lv,0,0.2,ev),
                  "sprite_path":"menu_sprites/menusprite15.png", "ev_sprite_path":"menu_sprites/menusprite16.png"},
    "Venusaur": {"element":"grass", "max_hp": lambda lv: cal(lv,75,1.2), "atk": lambda lv,ev: cal(lv,10,0.6,ev), "def": lambda lv,ev: cal(lv,7,0.25,ev),
                 "sprite_path":"menu_sprites/menusprite2.png", "ev_sprite_path":"menu_sprites/menusprite3.png"},
    "Gengar": {"element":"water", "max_hp": lambda lv: cal(lv,100,1.5), "atk": lambda lv,ev: cal(lv,25,0.4,ev), "def": lambda lv,ev: cal(lv,5,0.2,ev),
               "sprite_path":"menu_sprites/menusprite13.png", "ev_sprite_path":"menu_sprites/menusprite14.png"},
    "Dragonite": {"element":"dragon", "max_hp": lambda lv: cal(lv,60,1), "atk": lambda lv,ev: cal(lv,20,0.8,ev), "def": lambda lv,ev: cal(lv,10,0.5,ev),
                  "sprite_path":"menu_sprites/menusprite4.png", "ev_sprite_path":"menu_sprites/menusprite6.png"}
}

Element_Dict = {
    "electric": {"strong": ["water","grass"], "weak": ["wind", "dragon"]},
    "fire": {"strong": ["wind","grass"], "weak": ["water", "dragon"]},
    "wind": {"strong": ["fire","dragon"], "weak": ["fire", "grass"]},
    "grass": {"strong": ["water","dragon"], "weak": ["electric","fire"]},
    "water": {"strong": ["electric","fire"], "weak": ["grass", "dragon"]},
    "dragon": {"strong": ["dragon"], "weak": ["fire", "wind", "water"]}
}

Effect_Path_Dict = {
    "strength": "ingame_ui/options5.png",
    "resistance": "ingame_ui/options6.png"
}

Item_dicts = {
    "Coins":             { "sprite_path": "ingame_ui/coin.png",   "price": 1},
    "Pokeball":          { "sprite_path": "ingame_ui/ball.png",   "price": 3},
    "Heal Potion":       { "sprite_path": "ingame_ui/potion.png", "price": 2},
    "Strength Potion":   { "sprite_path": "ingame_ui/potion.png", "price": 2},
    "Resistance Potion": { "sprite_path": "ingame_ui/potion.png", "price": 2}
}


Dest_Spawn_Dict = {
    "map.tmx":   {"gym.tmx": {"x": 12, "y": 12}, "house.tmx": {"x": 5, "y": 9}},
    "gym.tmx":   {"map.tmx": {"x": 24, "y": 25}},
    "house.tmx": {"map.tmx": {"x": 16, "y": 29}}
}