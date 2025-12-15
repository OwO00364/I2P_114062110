import pygame as pg
import threading
import time

from src.scenes.scene import Scene
from src.core import GameManager, OnlineManager
from src.utils import Logger, PositionCamera, GameSettings, Position
from src.core.services import sound_manager , scene_manager, input_manager
from src.scenes.backpack_scene import BackpackScene
from src.scenes.navigation_scene import NavigationScene
from src.utils.definition import Dest_Spawn_Dict, Direction
from src.sprites import Sprite
from typing import override, Dict, Tuple
from src.interface.components import Button
from src.interface.components.text import Text
from src.interface.components.chat_overlay import ChatOverlay  
from src.entities.entity import Entity

class GameScene(Scene):
    game_manager: GameManager
    online_manager: OnlineManager | None
    other_players: Dict[int, Entity|None] = {} # key: player id, value: Entity instance
    
    
    def __init__(self):
        super().__init__()
        # Game Manager
        manager = GameManager.load("saves/game0.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.game_manager.save("saves/autosave.json")

        # Online Manager
        if GameSettings.IS_ONLINE:
            self.online_manager = OnlineManager()
            self.online_manager.start()
            self._chat_overlay = ChatOverlay(
                send_callback=self.online_manager.send_chat,
                get_messages=self.online_manager.get_recent_chat,
                font_path="assets/fonts/Minecraft.ttf"
            )
        else:
            self.online_manager = None
        self._chat_bubbles: Dict[int, Tuple[str, float]] = {}
        self._last_chat_id_seen = 0

        # buttons
        px, py = GameSettings.SCREEN_WIDTH - 75 , 25
        self.backpack_button = Button(
            "UI/button_backpack.png", "UI/button_backpack_hover.png",
            px - 75, py, 50, 50,
            lambda: self.overlay_backpack()
        )
        self.setting_button = Button(
            "UI/button_setting.png", "UI/button_setting_hover.png",
            px, py, 50, 50,
            lambda: self.overlay_setting()
        )
        self.navigation_button = Button(
            "UI/button_play.png", "UI/button_play_hover.png",
            px - 150, py, 50, 50,
            lambda: self.overlay_navigation()
        )

    def get_manager(self) -> GameManager:
        return self.game_manager

    def overlay_backpack(self,) -> None:
        scene_manager.register_overlay_scene("backpack", BackpackScene(self.game_manager)) #update backpack scene's game manager
        scene_manager.overlay("backpack")
    
    def overlay_setting(self,) -> None:
        self.game_manager.save("saves/autosave.json")
        scene_manager.overlay("setting")

    def overlay_navigation(self,) -> None:
        scene_manager.register_overlay_scene("navigation", NavigationScene(self.game_manager)) #update navigation scene's game manager
        scene_manager.overlay("navigation")

    def navigate_to(self, dest: str) -> None:
        if dest == "":
            return
        nav_map = self.create_nav_map(dest)
        if nav_map is not None and self.game_manager.player is not None:
            self.game_manager.player.navigation_map = nav_map
            self.game_manager.player.end_nav = False
            scene_manager.overlay("clear")
        
    def create_nav_map(self, dest: str) -> list[list[int]] | None:
        if dest in Dest_Spawn_Dict and self.game_manager.current_map.path_name in Dest_Spawn_Dict[dest]:
            nd = Dest_Spawn_Dict[dest][self.game_manager.current_map.path_name]
            ndx, ndy = nd["x"], nd["y"]
            w, h = self.game_manager.current_map.tmxdata.width, self.game_manager.current_map.tmxdata.height
            
            # Create deep copy of nav_col_map to avoid corrupting the original
            nav_map = [row[:] for row in self.game_manager.current_map.nav_col_map]
            
            # Mark enemy positions as blocked
            for enemy in self.game_manager.current_enemy_trainers:
                ex = int(enemy.position.x // GameSettings.TILE_SIZE)
                ey = int(enemy.position.y // GameSettings.TILE_SIZE)
                if 0 <= ey < h and 0 <= ex < w:
                    nav_map[ey][ex] = -1
            
            # Mark shop keeper positions as blocked
            for keeper in self.game_manager.current_shop_keepers:
                kx = int(keeper.position.x // GameSettings.TILE_SIZE)
                ky = int(keeper.position.y // GameSettings.TILE_SIZE)
                if 0 <= ky < h and 0 <= kx < w:
                    nav_map[ky][kx] = -1
            
            # Mark teleporter positions as blocked
            for tp in self.game_manager.current_teleporter:
                tx = int(tp.pos.x // GameSettings.TILE_SIZE)
                ty = int(tp.pos.y // GameSettings.TILE_SIZE)
                if ty >= 0 and ty < h and tx >= 0 and tx < w:
                    nav_map[ty][tx] = -1

            nav_map[ndy][ndx] = 1  # destination point
            self.mark(ndx, ndy, w, h, nav_map)
            
            # Flood fill from destination outward
            changed = True
            while changed:
                changed = False
                for j in range(h):
                    for i in range(w):
                        if nav_map[j][i] > 0:
                            before = sum(row.count(0) for row in nav_map)
                            self.mark(i, j, w, h, nav_map)
                            after = sum(row.count(0) for row in nav_map)
                            if before != after:
                                changed = True

            return nav_map
        return None

    def mark(self,x, y, w, h, l: list[list[int]]) -> None:
        if x > 0 and l[y][x-1] == 0:
            l[y][x-1] = l[y][x] + 1
        if x < w-1 and l[y][x+1] == 0:
            l[y][x+1] = l[y][x] + 1
        if y > 0 and l[y-1][x] == 0:
            l[y-1][x] = l[y][x] + 1
        if y < h-1 and l[y+1][x] == 0:
            l[y+1][x] = l[y][x] + 1

    def check_multiplayer_collision(self, rect: pg.Rect) -> bool:
        if not self.online_manager:
            return False
        for pid in self.other_players.keys():
            if pid == self.online_manager.player_id:
                continue
            player = self.other_players[pid]
            if not player:
                continue
            px = player.position.x
            py = player.position.y
            other_rect = pg.Rect(px, py, GameSettings.TILE_SIZE, GameSettings.TILE_SIZE)
            if rect.colliderect(other_rect):
                return True
        return False
        
    @override
    def enter(self) -> None:
        manager = GameManager.load("saves/autosave.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        sound_manager.play_bgm("RBY 103 Pallet Town.ogg")
        if sound_manager.is_muted and sound_manager.current_bgm:
            sound_manager.current_bgm.set_volume(0.0)
        if self.online_manager:
            self.online_manager.enter()

    def enter_game1(self) -> None:
        manager = GameManager.load("saves/game1.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.game_manager.save("saves/autosave.json")
        sound_manager.play_bgm("RBY 103 Pallet Town.ogg")
        if sound_manager.is_muted and sound_manager.current_bgm:
            sound_manager.current_bgm.set_volume(0.0)
        if self.online_manager:
            self.online_manager.enter()
        
    @override
    def exit(self) -> None:
        if self.online_manager:
            self.online_manager.exit()
        
    @override
    def update(self, dt: float) -> None:
        # Check if there is assigned next scene
        self.game_manager.try_switch_map()
        
        # Update player and other data
        if self.game_manager.player:
            self.game_manager.player.update(dt)
        for enemy in self.game_manager.current_enemy_trainers:
            enemy.update(dt)
        for keeper in self.game_manager.current_shop_keepers:
            keeper.update(dt)

        # Update buttons
        self.backpack_button.update(dt)
        self.setting_button.update(dt)
        self.navigation_button.update(dt)
        
        self.game_manager.bag.update(dt)

        # Update other online players
        if self.online_manager and self.online_manager.get_list_players():
            list_online = self.online_manager.get_list_players()
            for player in list_online:
                pid = player["id"]
                if pid == self.online_manager.player_id:
                    continue
                if pid not in self.other_players:
                    # Create new Entity for this player
                    self.other_players[pid] = Entity(
                        player["x"], player["y"], self.game_manager
                    )
                else:
                    dir = Direction[player["dir"].upper()] if player["dir"].upper() in Direction.__members__ else Direction.DOWN

                    # Update existing Entity's position and state
                    entity = self.other_players[pid]
                    if entity is None:
                        continue
                    entity.position.x = player["x"]
                    entity.position.y = player["y"]
                    entity.direction = dir
                    entity.is_moving = player["moving"]
                    entity.update(dt)

            # Remove players that are no longer in the server list (disconnected/quit)
            for pid in self.other_players.keys():
                for p in list_online:
                    if p["id"] == pid:
                        break
                else:
                    self.other_players[pid] = None

        if self._chat_overlay:
            if input_manager.key_pressed(pg.K_t):
                self._chat_overlay.open()
            self._chat_overlay.update(dt)
        # Update chat bubbles from recent messages

        # This part's for the chatting feature, we've made it for you.
        if self.online_manager:
            try:
                msgs = self.online_manager.get_recent_chat(50)
                max_id = self._last_chat_id_seen
                now = time.monotonic()
                for m in msgs:
                    mid = int(m.get("id", 0))
                    if mid <= self._last_chat_id_seen:
                        continue
                    sender = int(m.get("from", -1))
                    text = str(m.get("text", ""))
                    if sender >= 0 and text:
                        self._chat_bubbles[sender] = (text, now + 5.0)
                    if mid > max_id:
                        max_id = mid
                self._last_chat_id_seen = max_id
            except Exception:
                pass

        # Update online manager with player position
        if self.game_manager.player is not None and self.online_manager is not None:
            _ = self.online_manager.update(self.game_manager)
        
        
    @override
    def draw(self, screen: pg.Surface) -> None:        
        if self.game_manager.player:
            player = self.game_manager.player
            player_center_x = player.position.x + GameSettings.TILE_SIZE / 2
            player_center_y = player.position.y + GameSettings.TILE_SIZE / 2
            cam_x = int(player_center_x - GameSettings.SCREEN_WIDTH / 2)
            cam_y = int(player_center_y - GameSettings.SCREEN_HEIGHT / 2)
            
            map_w = self.game_manager.current_map.tmxdata.width * GameSettings.TILE_SIZE
            map_h = self.game_manager.current_map.tmxdata.height * GameSettings.TILE_SIZE
            max_x = max(0, map_w - GameSettings.SCREEN_WIDTH)
            max_y = max(0, map_h - GameSettings.SCREEN_HEIGHT)
            cam_x = max(0, min(cam_x, max_x))
            cam_y = max(0, min(cam_y, max_y))

            if map_w < GameSettings.SCREEN_WIDTH:
                cam_x = map_w // 2 - GameSettings.SCREEN_WIDTH // 2
            if map_h < GameSettings.SCREEN_HEIGHT:
                cam_y = map_h // 2 - GameSettings.SCREEN_HEIGHT // 2
            
            camera = PositionCamera(cam_x, cam_y)

            self.game_manager.current_map.draw(screen, camera)
            self.game_manager.player.draw(screen, camera)
        else:
            camera = PositionCamera(0, 0)
            self.game_manager.current_map.draw(screen, camera)
            
        for enemy in self.game_manager.current_enemy_trainers:
            enemy.draw(screen, camera)
        for keeper in self.game_manager.current_shop_keepers:
            keeper.draw(screen, camera)

        self.backpack_button.draw(screen)
        self.setting_button.draw(screen)
        self.navigation_button.draw(screen)

        self.game_manager.bag.draw(screen)

        if self._chat_overlay:
           self._chat_overlay.draw(screen)
        
        if self.online_manager and self.game_manager.player:
            for player in self.other_players.values():
                if player:
                    player.draw(screen, camera)
            try:
                self._draw_chat_bubbles(screen, camera)
            except Exception:
                pass
        

        # Render minimap
        self.game_manager.current_map.render_minimap()
        # Draw player dot on minimap
        minimap_w, minimap_h = self.game_manager.current_map.minimap_surface.get_size()
        map_w = self.game_manager.current_map.tmxdata.width * GameSettings.TILE_SIZE
        map_h = self.game_manager.current_map.tmxdata.height * GameSettings.TILE_SIZE
        
        if self.game_manager.player:
            self._draw_minimap_dot(self.game_manager.player.position, minimap_w, minimap_h, map_w, map_h, (255, 0, 0))

        for _, player in self.other_players.items():
            if player:
                self._draw_minimap_dot(player.position, minimap_w, minimap_h, map_w, map_h, (0, 0, 255))
        
        for enemy in self.game_manager.current_enemy_trainers:
            self._draw_minimap_dot(enemy.position, minimap_w, minimap_h, map_w, map_h, (0, 255, 0))
        
        for keeper in self.game_manager.current_shop_keepers:
            self._draw_minimap_dot(keeper.position, minimap_w, minimap_h, map_w, map_h, (0, 255, 0))
    
    def _draw_minimap_dot(self, position: Position, minimap_w: int, minimap_h: int, map_w: int, map_h: int, color: tuple) -> None:
        entity_x = position.x + GameSettings.TILE_SIZE / 2
        entity_y = position.y + GameSettings.TILE_SIZE / 2
        dot_x = int((entity_x / map_w) * minimap_w)
        dot_y = int((entity_y / map_h) * minimap_h)
        pg.draw.circle(self.game_manager.current_map.minimap_surface, color, (dot_x, dot_y), 3)

    def _draw_chat_bubbles(self, screen: pg.Surface, camera: PositionCamera) -> None:
        
        if not self.online_manager:
            return
        # REMOVE EXPIRED BUBBLES
        now = time.monotonic()
        expired = [pid for pid, (_, ts) in self._chat_bubbles.items() if ts <= now]
        for pid in expired:
            self._chat_bubbles.pop(pid, None)
        if not self._chat_bubbles:
            return

        # DRAW LOCAL PLAYER'S BUBBLE
        local_pid = self.online_manager.player_id
        if self.game_manager.player and local_pid in self._chat_bubbles:
            text, _ = self._chat_bubbles[local_pid]
            self._draw_bubble_for_pos(screen, camera, Position(self.game_manager.player.position.x, self.game_manager.player.position.y), text, pg.font.Font("assets/fonts/Minecraft.ttf", 16))

        # DRAW OTHER PLAYERS' BUBBLES
        for pid, (text, _) in self._chat_bubbles.items():
            if pid == local_pid:
                continue
            player = self.other_players.get(pid, None)
            if not player:
                continue
            px, py = player.position.x, player.position.y
            self._draw_bubble_for_pos(screen, camera, Position(px, py), text, pg.font.Font("assets/fonts/Minecraft.ttf", 16))


    def _draw_bubble_for_pos(self, screen: pg.Surface, camera: PositionCamera, world_pos: Position, text: str, font: pg.font.Font):
        # Convert world position to screen position
        screen_pos = camera.transform_position(Position(world_pos.x, world_pos.y))
        screen_x, screen_y = screen_pos

        # Position the bubble slightly above the player's head
        bubble_y = screen_y - GameSettings.TILE_SIZE // 2

        # Render the text
        text_surface = font.render(text, True, (255, 255, 255))
        text_width, text_height = text_surface.get_size()

        # Add padding around the text
        padding = 5
        bubble_width = text_width + 2 * padding
        bubble_height = text_height + 2 * padding

        # Draw the bubble background
        bubble_rect = pg.Rect(screen_x + GameSettings.TILE_SIZE//2 - bubble_width // 2, bubble_y - bubble_height, bubble_width, bubble_height)
        pg.draw.rect(screen, (0, 0, 0), bubble_rect, border_radius=5)

        # Draw the text inside the bubble
        screen.blit(text_surface, (bubble_rect.x + padding, bubble_rect.y + padding))
