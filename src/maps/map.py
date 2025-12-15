import pygame as pg
import pytmx

from src.utils import load_tmx, Position, GameSettings, PositionCamera, Teleport
from src.utils.definition import Dest_Spawn_Dict

class Map:
    # Map Properties
    path_name: str
    tmxdata: pytmx.TiledMap
    minimap_surface: pg.Surface

    # Position Argument
    spawn: Position
    teleporters: list[Teleport]
    nav_col_map: list[list[int]]

    # Rendering Properties
    _surface: pg.Surface
    _collision_map: list[pg.Rect]
    _bush_map: list[pg.Rect]

    def __init__(self, path: str, tp: list[Teleport], spawn: Position):
        self.path_name = path
        self.tmxdata = load_tmx(path)
        self.spawn = spawn
        self.teleporters = tp

        pixel_w = self.tmxdata.width * GameSettings.TILE_SIZE
        pixel_h = self.tmxdata.height * GameSettings.TILE_SIZE

        # Prebake the map
        self._surface = pg.Surface((pixel_w, pixel_h), pg.SRCALPHA)
        self._render_all_layers(self._surface)

        # Prebake the minimap
        self.minimap_surface = pg.Surface((200, 200), pg.SRCALPHA)
        self.render_minimap()

        # Initialize navigation maps - create independent lists for each row
        self.nav_col_map = [[0] * self.tmxdata.width for _ in range(self.tmxdata.height)]
        self.navigation_maps = {}

        # Prebake the collision and bush map
        self._collision_map = self._create_collision_map()
        self._bush_map = self._create_bush_map()

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pg.Surface, camera: PositionCamera) -> None:
        screen.blit(self._surface, camera.transform_position(Position(0, 0)))
        
        # Draw hitboxes if enabled
        if GameSettings.DRAW_HITBOXES:
            for rect in self._collision_map:
                pg.draw.rect(screen, (255, 0, 0), camera.transform_rect(rect), 1)
            for rect in self._bush_map:
                pg.draw.rect(screen, (0, 255, 0), camera.transform_rect(rect), 1)
        
        # Draw minimap in top-left corner
        minimap_x = 10
        minimap_y = 10
        screen.blit(self.minimap_surface, (minimap_x, minimap_y))

    def check_collision(self, rect: pg.Rect) -> bool:
        for collision_rect in self._collision_map:
            if rect.colliderect(collision_rect):
                return True
        return False
        
    def check_teleport(self, pos: Position) -> Teleport | None:
        for tp in self.teleporters:
            if pos.distance_to(tp.pos) < GameSettings.TILE_SIZE / 2:
                return tp
        return None
    
    def check_bush(self, rect: pg.Rect) -> bool:
        for bush_rect in self._bush_map:
            if rect.colliderect(bush_rect):
                return True
        return False

    def _render_all_layers(self, target: pg.Surface) -> None:
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                self._render_tile_layer(target, layer)
            elif isinstance(layer, pytmx.TiledImageLayer) and layer.image:
                target.blit(layer.image, (layer.x or 0, layer.y or 0))
 
    def _render_tile_layer(self, target: pg.Surface, layer: pytmx.TiledTileLayer) -> None:
        for x, y, gid in layer:
            if gid == 0:
                continue
            image = self.tmxdata.get_tile_image_by_gid(gid)
            if image is None:
                continue

            image = pg.transform.scale(image, (GameSettings.TILE_SIZE, GameSettings.TILE_SIZE))
            target.blit(image, (x * GameSettings.TILE_SIZE, y * GameSettings.TILE_SIZE))

    def render_minimap(self) -> None:
        # Calculate scale to fit width in 200 pixels
        map_pixel_w = self.tmxdata.width * GameSettings.TILE_SIZE
        map_pixel_h = self.tmxdata.height * GameSettings.TILE_SIZE
        
        scale_x = 200 / map_pixel_w
        minimap_w = 200
        minimap_h = int(map_pixel_h * scale_x)
        
        # Clamp minimap height to 200 pixels
        if minimap_h > 200:
            minimap_h = 200
            scale_x = 200 / map_pixel_h
            minimap_w = int(map_pixel_w * scale_x)
        
        self.minimap_surface = pg.Surface((minimap_w, minimap_h), pg.SRCALPHA)
        target = pg.Surface((minimap_w, minimap_h), pg.SRCALPHA)
        
        # Create a slightly larger surface for border and background
        border_padding = 4
        border_surface = pg.Surface((minimap_w + border_padding * 2, minimap_h + border_padding * 2), pg.SRCALPHA)
        border_surface.fill((50, 50, 50, 200))  # Dark semi-transparent background
        pg.draw.rect(border_surface, (255, 255, 255), border_surface.get_rect(), 2)  # White border

        # Render tiles scaled down
        tile_size_scaled = int(GameSettings.TILE_SIZE * scale_x)
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer):
                for x, y, gid in layer:
                    if gid == 0:
                        continue
                    image = self.tmxdata.get_tile_image_by_gid(gid)
                    if image is None:
                        continue

                    image = pg.transform.scale(image, (tile_size_scaled, tile_size_scaled))
                    target.blit(image, (int(x * tile_size_scaled), int(y * tile_size_scaled)))

        # Draw the minimap content on top
        border_surface.blit(target, (border_padding, border_padding))

        # Replace the minimap surface with the bordered version
        self.minimap_surface = border_surface
    
    def _create_collision_map(self) -> list[pg.Rect]:
        rects = []
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and ("collision" in layer.name.lower() or "house" in layer.name.lower()):
                for x, y, gid in layer:
                    if gid != 0:
                        rects.append(pg.Rect(
                            x * GameSettings.TILE_SIZE, 
                            y * GameSettings.TILE_SIZE, 
                            GameSettings.TILE_SIZE, 
                            GameSettings.TILE_SIZE
                        ))
                        self.nav_col_map[y][x] = -1
        return rects
    
    def _create_bush_map(self) -> list[pg.Rect]:
        rects = []
        for layer in self.tmxdata.visible_layers:
            if isinstance(layer, pytmx.TiledTileLayer) and "bush" in layer.name.lower():
                for x, y, gid in layer:
                    if gid != 0:
                        rects.append(pg.Rect(
                            x * GameSettings.TILE_SIZE, 
                            y * GameSettings.TILE_SIZE, 
                            GameSettings.TILE_SIZE, 
                            GameSettings.TILE_SIZE
                        ))
        return rects

    @classmethod
    def from_dict(cls, data: dict) -> "Map":
        tp = [Teleport.from_dict(t) for t in data["teleport"]]
        pos = Position(
            data["player"]["x"] * GameSettings.TILE_SIZE, 
            data["player"]["y"] * GameSettings.TILE_SIZE
        )
        return cls(data["path"], tp, pos)

    def to_dict(self) -> dict[str, object]:
        return {
            "path": self.path_name,
            "teleport": [t.to_dict() for t in self.teleporters],
            "player": {
                "x": self.spawn.x // GameSettings.TILE_SIZE,
                "y": self.spawn.y // GameSettings.TILE_SIZE,
            }
        }
