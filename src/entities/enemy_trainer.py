from __future__ import annotations
import pygame
from enum import Enum
from dataclasses import dataclass
from typing import override

from .entity import Entity
from src.sprites import Sprite
from src.core import GameManager
from src.core.services import input_manager, scene_manager
from src.utils import GameSettings, Direction, Position, PositionCamera
from src.utils.definition import Monster
from src.scenes.battle_scene import BattleScene


class EnemyTrainerClassification(Enum):
    STATIONARY = "stationary"

@dataclass
class IdleMovement:
    def update(self, enemy: "EnemyTrainer", dt: float) -> None:
        return

class EnemyTrainer(Entity):
    
    name : str = "Enemy Trainer0"
    classification: EnemyTrainerClassification
    max_tiles: int | None
    _movement: IdleMovement
    warning_sign: Sprite
    detected: bool
    los_direction: Direction
    monsters: list[Monster]
    lose: bool = False

    @override
    def __init__(
        self,
        name: str,
        x: float,
        y: float,
        game_manager: GameManager,
        classification: EnemyTrainerClassification = EnemyTrainerClassification.STATIONARY,
        max_tiles: int | None = 2,
        facing: Direction | None = None,
        monsters: list[Monster] | None = None, lose: bool = False
    ) -> None:
        super().__init__(x, y, game_manager)
        self.name = name
        self.classification = classification
        self.max_tiles = max_tiles
        if classification == EnemyTrainerClassification.STATIONARY:
            self._movement = IdleMovement()
            if facing is None:
                raise ValueError("Idle EnemyTrainer requires a 'facing' Direction at instantiation")
            self._set_direction(facing)
        else:
            raise ValueError("Invalid classification")
        self.warning_sign = Sprite("exclamation.png", (GameSettings.TILE_SIZE // 2, GameSettings.TILE_SIZE // 2))
        self.warning_sign.update_pos(Position(x + GameSettings.TILE_SIZE // 4, y - GameSettings.TILE_SIZE // 2))
        self.detected = False
        self.monsters = monsters if monsters else []
        self.lose = lose

    @override
    def update(self, dt: float) -> None:
        self._movement.update(self, dt)
        self._has_los_to_player()
        if self.detected and not self.lose and input_manager.key_pressed(pygame.K_SPACE):
            self.game_manager.save("saves/autosave.json")  # autosave before battle
            scene_manager.register_scene("battle",BattleScene(self.monsters, self.name))
            scene_manager.change_scene("battle")
            pass
        self.animation.update_pos(self.position)

    @override
    def draw(self, screen: pygame.Surface, camera: PositionCamera) -> None:
        super().draw(screen, camera)
        if self.detected and not self.lose:
            self.warning_sign.draw(screen, camera)
        if GameSettings.DRAW_HITBOXES:
            los_rect = self._get_los_rect()
            if los_rect is not None:
                pygame.draw.rect(screen, (255, 255, 0), camera.transform_rect(los_rect), 1)

    def _set_direction(self, direction: Direction) -> None:
        self.direction = direction
        if direction == Direction.RIGHT:
            self.animation.switch("right")
        elif direction == Direction.LEFT:
            self.animation.switch("left")
        elif direction == Direction.DOWN:
            self.animation.switch("down")
        else:
            self.animation.switch("up")
        self.los_direction = self.direction

    def _get_los_rect(self) -> pygame.Rect | None:
        if self.los_direction == Direction.UP:
            return pygame.Rect(
                self.position.x, self.position.y - GameSettings.TILE_SIZE * (self.max_tiles or 0),
                GameSettings.TILE_SIZE, GameSettings.TILE_SIZE * (self.max_tiles or 0)
            )
        elif self.los_direction == Direction.DOWN:
            return pygame.Rect(
                self.position.x, self.position.y + GameSettings.TILE_SIZE,
                GameSettings.TILE_SIZE, GameSettings.TILE_SIZE * (self.max_tiles or 0)
            )
        elif self.los_direction == Direction.LEFT:
            return pygame.Rect(
                self.position.x - GameSettings.TILE_SIZE * (self.max_tiles or 0), self.position.y,
                GameSettings.TILE_SIZE * (self.max_tiles or 0), GameSettings.TILE_SIZE
            )
        elif self.los_direction == Direction.RIGHT:
            return pygame.Rect(
                self.position.x + GameSettings.TILE_SIZE, self.position.y,
                GameSettings.TILE_SIZE * (self.max_tiles or 0), GameSettings.TILE_SIZE
            )
        else:
            return None

    def _has_los_to_player(self) -> None:
        player = self.game_manager.player
        if player is None:
            self.detected = False
            return
        los_rect = self._get_los_rect()
        if los_rect is None:
            self.detected = False
            return
        if los_rect.colliderect(player.animation.rect):
            self.detected = True
        else:
            self.detected = False

    @classmethod
    @override
    def from_dict(cls, data: dict, game_manager: GameManager) -> "EnemyTrainer":
        name = data.get("name", "Enemy Trainer0")
        classification = EnemyTrainerClassification(data.get("classification", "stationary"))
        max_tiles = data.get("max_tiles")
        facing_val = data.get("facing")
        facing: Direction | None = None
        if facing_val is not None:
            if isinstance(facing_val, str):
                facing = Direction[facing_val]
            elif isinstance(facing_val, Direction):
                facing = facing_val
        if facing is None and classification == EnemyTrainerClassification.STATIONARY:
            facing = Direction.DOWN
        return cls(
            name,
            data["x"] * GameSettings.TILE_SIZE,
            data["y"] * GameSettings.TILE_SIZE,
            game_manager,
            classification,
            max_tiles,
            facing,
            data.get("monsters"),
            data.get("lose", False)
        )

    @override
    def to_dict(self) -> dict[str, object]:
        base: dict[str, object] = super().to_dict()
        base["name"] = self.name
        base["classification"] = self.classification.value
        base["facing"] = self.direction.name
        base["max_tiles"] = self.max_tiles
        base["monsters"] = self.monsters
        base["lose"] = self.lose
        return base