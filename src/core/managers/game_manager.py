from __future__ import annotations
from src.utils import Logger, GameSettings, Position, Teleport
from src.utils.definition import Dest_Spawn_Dict
import json, os
import pygame as pg
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.maps.map import Map
    from src.entities.player import Player
    from src.entities.enemy_trainer import EnemyTrainer
    from src.entities.shop_keeper import ShopKeeper
    from src.data.bag import Bag

class GameManager:
    # Entities
    player: Player | None
    enemy_trainers: dict[str, list[EnemyTrainer]]
    shop_keepers: dict[str, list[ShopKeeper]]
    bag: "Bag"
    battle_name: str | None = None
    
    # Map properties
    current_map_key: str
    maps: dict[str, Map]
    
    # Changing Scene properties
    should_change_scene: bool
    next_map: str
    
    def __init__(self, maps: dict[str, Map], start_map: str, 
                 player: Player | None,
                 enemy_trainers: dict[str, list[EnemyTrainer]], 
                 shop_keepers: dict[str, list[ShopKeeper]],
                 bag: Bag | None = None):
                     
        from src.data.bag import Bag
        # Game Properties
        self.maps = maps
        self.current_map_key = start_map
        self.player = player
        self.enemy_trainers = enemy_trainers
        self.shop_keepers = shop_keepers
        self.bag = bag if bag is not None else Bag([], [])
        
        # Check If you should change scene
        self.should_change_scene = False
        self.next_map = ""
        
    @property
    def current_map(self) -> Map:
        return self.maps[self.current_map_key]
        
    @property
    def current_enemy_trainers(self) -> list[EnemyTrainer]:
        return self.enemy_trainers[self.current_map_key]
    
    @property
    def current_shop_keepers(self) -> list[ShopKeeper]:
        return self.shop_keepers[self.current_map_key]
        
    @property
    def current_teleporter(self) -> list[Teleport]:
        return self.maps[self.current_map_key].teleporters
    
    def switch_map(self, target: str) -> None:
        if target not in self.maps:
            Logger.warning(f"Map '{target}' not loaded; cannot switch.")
            return
        
        self.next_map = target
        self.should_change_scene = True
            
    def try_switch_map(self) -> None:
        if self.should_change_scene:
            d = Dest_Spawn_Dict[self.current_map_key][self.next_map]
            spawn = Position(d["x"] * GameSettings.TILE_SIZE, d["y"] * GameSettings.TILE_SIZE)
            self.current_map_key = self.next_map
            self.next_map = ""
            self.should_change_scene = False
            if self.player:
                self.player.position = spawn
            
    def check_collision(self, rect: pg.Rect) -> bool:
        if self.maps[self.current_map_key].check_collision(rect):
            return True
        for trainer in self.enemy_trainers[self.current_map_key]:
            if rect.colliderect(trainer.animation.rect):
                return True
        for keeper in self.shop_keepers[self.current_map_key]:
            if rect.colliderect(keeper.animation.rect):
                return True
        
        return False
    
    def check_bush(self, rect: pg.Rect) -> bool:
        return self.maps[self.current_map_key].check_bush(rect)
        
    def save(self, path: str) -> None:
        try:
            with open(path, "w") as f:
                json.dump(self.to_dict(), f, indent=2)
            Logger.info(f"Game saved to {path}")
        except Exception as e:
            Logger.warning(f"Failed to save game: {e}")
             
    @classmethod
    def load(cls, path: str) -> "GameManager | None":
        if not os.path.exists(path):
            Logger.error(f"No file found: {path}, ignoring load function")
            return None

        with open(path, "r") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def to_dict(self) -> dict[str, object]:
        map_blocks: list[dict[str, object]] = []
        for k, m in self.maps.items():
            block = m.to_dict()
            block["enemy_trainers"] = [et.to_dict() for et in self.enemy_trainers.get(k, [])]
            block["shop_keepers"] = [sk.to_dict() for sk in self.shop_keepers.get(k, [])]
            map_blocks.append(block)
        return {
            "map": map_blocks,
            "current_map": self.current_map_key,
            "player": self.player.to_dict() if self.player is not None else None,
            "bag": self.bag.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "GameManager":
        from src.maps.map import Map
        from src.entities.player import Player
        from src.entities.enemy_trainer import EnemyTrainer
        from src.entities.shop_keeper import ShopKeeper
        from src.data.bag import Bag
        
        Logger.info("Loading maps")
        maps_data = data.get("map", [])
        if not isinstance(maps_data, list):
            raise TypeError(f"Expected 'map' to be a list, got {type(maps_data).__name__}")
        
        maps: dict[str, Map] = {}
        trainers: dict[str, list[EnemyTrainer]] = {}
        keepers: dict[str, list[ShopKeeper]] = {}

        for entry in maps_data:
            path = entry["path"]
            maps[path] = Map.from_dict(entry)

        current_map = str(data["current_map"])
        gm = cls(
            maps, current_map,
            None,  # Player
            trainers,
            keepers,
            bag=None
        )
        gm.current_map_key = current_map
        
        Logger.info("Loading enemy trainers")
        for m in maps_data:
            raw_data = m.get("enemy_trainers", [])
            gm.enemy_trainers[m["path"]] = [EnemyTrainer.from_dict(t, gm) for t in raw_data]

        Logger.info("Loading shop keepers")
        for m in maps_data:
            raw_data = m.get("shop_keepers", [])
            gm.shop_keepers[m["path"]] = [ShopKeeper.from_dict(t, gm) for t in raw_data]
        
        Logger.info("Loading Player")
        if data.get("player"):
            gm.player = Player.from_dict(data["player"], gm)
        
        Logger.info("Loading bag")
        gm.bag = Bag.from_dict(data.get("bag", {})) if data.get("bag") else Bag([], [])

        return gm