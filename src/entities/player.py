from __future__ import annotations
import pygame as pg
import random
from .entity import Entity
from src.sprites import Sprite
from src.core.services import input_manager, scene_manager
from src.scenes.battle_scene import BattleScene
from src.utils import Position, PositionCamera, GameSettings, Logger
from src.utils.definition import Stat_Dict
from src.utils import Direction, Teleport
from src.core import GameManager
import math
from typing import override

class Player(Entity):
    speed: float = 4.0 * GameSettings.TILE_SIZE
    game_manager: GameManager
    
    # bush properties
    in_bush: bool = False
    warning_sign: Sprite

    # navigation properties
    navigation_map: list[list[int]] | None = None
    end_nav: bool = True
    dest: tuple[int, int] = (0, 0)

    def __init__(self, x: float, y: float, game_manager: GameManager) -> None:
        super().__init__(x, y, game_manager)
        self.warning_sign = Sprite("exclamation.png", (GameSettings.TILE_SIZE // 2, GameSettings.TILE_SIZE // 2))
        self.warning_sign.update_pos(Position(x + GameSettings.TILE_SIZE // 4, y - GameSettings.TILE_SIZE // 2))

    def out_from_stuck(self):
        # Try to move the player out of stuck position by checking adjacent tiles
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1,-1), (1, -1), (1, 1), (-1, 1)]  # check eight directions
        for dx, dy in directions:
            new_x = self.position.x + dx * GameSettings.TILE_SIZE
            new_y = self.position.y + dy * GameSettings.TILE_SIZE
            rect = pg.Rect(new_x, new_y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
            if not self.game_manager.check_collision(rect):
                self.position.x = new_x
                self.position.y = new_y
                return
        else:
            Logger.warning("Unable to move player out of stuck position.")

    def navigate(self):
        if self.navigation_map is None:
            self.end_nav = True
            return (0, 0)
        
        nav_map = self.navigation_map
        cur_x = int((self.position.x) // GameSettings.TILE_SIZE)
        cur_y = int((self.position.y) // GameSettings.TILE_SIZE)

        if cur_y < 0 or cur_y >= len(nav_map) or cur_x < 0 or cur_x >= len(nav_map[0]):
            self.end_nav = True
            self.navigation_map = None
            return (0, 0)
        
        ct = nav_map[cur_y][cur_x]
        if ct == 1:
            self.end_nav = True
            return (cur_x, cur_y)
        if cur_y > 0 and nav_map[cur_y - 1][cur_x] == ct - 1:
            return (cur_x, cur_y - 1)
        elif cur_y < len(nav_map) - 1 and nav_map[cur_y + 1][cur_x] == ct - 1:
            return (cur_x, cur_y + 1)
        elif cur_x > 0 and nav_map[cur_y][cur_x - 1] == ct - 1:
            return (cur_x - 1, cur_y)
        elif cur_x < len(nav_map[0]) - 1 and nav_map[cur_y][cur_x + 1] == ct - 1:
            return (cur_x + 1, cur_y)
        else:
            self.end_nav = True
            self.navigation_map = None
            return (0, 0)
            
    def walk_to(self, x, y, dt) -> bool:
        x = x * GameSettings.TILE_SIZE
        y = y * GameSettings.TILE_SIZE
        if self.position.x == x and self.position.y == y:
            return True
        dis = Position(0, 0)
        if self.position.x > x:
            dis.x -= self.speed * dt
            self.direction = Direction.LEFT
        if self.position.x < x:
            dis.x += self.speed * dt
            self.direction = Direction.RIGHT
        if self.position.y > y:
            dis.y -= self.speed * dt
            self.direction = Direction.UP
        if self.position.y < y:
            dis.y += self.speed * dt
            self.direction = Direction.DOWN
        
        if dis.x != 0 and dis.y != 0:
            dis.x /= math.sqrt(2)
            dis.y /= math.sqrt(2)

        newpos = self.position.copy()
        
        newpos.x += dis.x
        rect = pg.Rect(newpos.x, self.position.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
        if (abs(self.position.x - x) < abs(dis.x) or self.game_manager.check_collision(rect)):
            self.position.x = self._snap_to_grid(self.position.x)
        elif not scene_manager.get_scene("game").check_multiplayer_collision(rect):
            self.position.x = newpos.x
        
        newpos.y += dis.y
        rect = pg.Rect(self.position.x, newpos.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
        if abs(self.position.y - y) < abs(dis.y) or self.game_manager.check_collision(rect):
            self.position.y = self._snap_to_grid(self.position.y)
        elif not scene_manager.get_scene("game").check_multiplayer_collision(rect):
            self.position.y = newpos.y

        

        return False
    
    def walk_along_nav(self, dt: float) -> None:
        if self.navigation_map is None:
            return
        
        next_pos = self.navigate()
        if next_pos == (0, 0):
            return
        
        arrived = self.walk_to(next_pos[0], next_pos[1], dt)

        if self.end_nav:
            if arrived:
                self.navigation_map = None
        else:
            if arrived:
                if self.navigation_map is None:
                    self.dest = (next_pos[0], next_pos[1])
                    self.end_nav = False

    @override
    def update(self, dt: float) -> None:

        # Navigation
        if input_manager.key_pressed(pg.K_q):
            self.end_nav = True
            self.navigation_map = None
            self.is_moving = False
        if not self.end_nav or self.navigation_map is not None:
            self.walk_along_nav(dt)
            self.is_moving = True
        else:
            # Normal movement
            dis = Position(0, 0)
            if input_manager.key_down(pg.K_LEFT) or input_manager.key_down(pg.K_a):
                dis.x -= self.speed * dt
                self.direction = Direction.LEFT
            if input_manager.key_down(pg.K_RIGHT) or input_manager.key_down(pg.K_d):
                dis.x += self.speed * dt
                self.direction = Direction.RIGHT
            if input_manager.key_down(pg.K_UP) or input_manager.key_down(pg.K_w):
                dis.y -= self.speed * dt
                self.direction = Direction.UP
            if input_manager.key_down(pg.K_DOWN) or input_manager.key_down(pg.K_s):
                dis.y += self.speed * dt
                self.direction = Direction.DOWN

            if input_manager._down_keys & {pg.K_LEFT, pg.K_a, pg.K_RIGHT, pg.K_d, pg.K_UP, pg.K_w, pg.K_DOWN, pg.K_s}:
                self.is_moving = True
            else:
                self.is_moving = False

            if dis.x != 0 and dis.y != 0:
                dis.x /= math.sqrt(2)
                dis.y /= math.sqrt(2)
            
            newpos = self.position.copy()
            newpos.x += dis.x
            rect = pg.Rect(newpos.x, self.position.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
            if self.game_manager.check_collision(rect):
                self.position.x = self._snap_to_grid(self.position.x)
            elif not scene_manager.get_scene("game").check_multiplayer_collision(rect):
                self.position.x = newpos.x
            newpos.y += dis.y
            rect = pg.Rect(self.position.x, newpos.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
            if self.game_manager.check_collision(rect):
                self.position.y = self._snap_to_grid(self.position.y)
            elif not scene_manager.get_scene("game").check_multiplayer_collision(rect):
                self.position.y = newpos.y

        # get out from stuck
        rect = pg.Rect(self.position.x, self.position.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
        if (self.game_manager.check_collision(rect) or scene_manager.get_scene("game").check_multiplayer_collision(rect)) and input_manager.key_pressed(pg.K_q):
            self.out_from_stuck()
        
        # Check teleportation
        tp = self.game_manager.current_map.check_teleport(self.position)
        if tp:
            self.game_manager.save("saves/autosave.json")  # autosave before switching map
            dest = tp.destination
            self.game_manager.switch_map(dest)
                
        super().update(dt)

        # Check bush
        if self.game_manager.current_map.check_bush(pg.Rect(self.position.x, self.position.y, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)):
            self.in_bush = True
            self.warning_sign.update_pos(Position(self.position.x + GameSettings.TILE_SIZE // 4, self.position.y - GameSettings.TILE_SIZE // 2))
        else:
            self.in_bush = False

        # Trigger bush event
        if self.in_bush and input_manager.key_pressed(pg.K_b):
            Logger.info("Player triggered bush event.")
            self.game_manager.save("saves/autosave.json")  # autosave before battle

            scene_manager.register_scene("battle",BattleScene([wild_monster for wild_monster in self._generate_wild_monsters()]))
            battle_scene = scene_manager.get_scene("battle")
            if isinstance(battle_scene, BattleScene):
                battle_scene.wild_battle = True
            scene_manager.change_scene("battle")
    
    def _generate_wild_monsters(self) -> list:
        # For simplicity, generate two random wild monster from player's bag
        wild_monsters = []
        for _ in range(2):
            wild_monster = random.choice(self.game_manager.bag._monsters_data)
            wild_monster["alive"] = True
            wild_monster["effects"] = []
            wild_monster["level"] = random.randint(20, 40)
            wild_monster["evolved"] = random.choice([True, False])
            wild_monster["hp"] = Stat_Dict[wild_monster["name"]]["max_hp"](wild_monster["level"])
            wild_monsters.append(wild_monster)
        return wild_monsters

    @override
    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        if self.in_bush:
            self.warning_sign.draw(screen, camera)
        
    @override
    def to_dict(self) -> dict[str, object]:
        return super().to_dict()
    
    @classmethod
    @override
    def from_dict(cls, data: dict[str, object], game_manager: GameManager) -> Player:
        return cls(data["x"] * GameSettings.TILE_SIZE, data["y"] * GameSettings.TILE_SIZE, game_manager)

