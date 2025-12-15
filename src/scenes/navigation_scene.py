import pygame as pg

from src.sprites import Sprite
from src.scenes.scene import Scene
from src.core import GameManager
from src.interface.components import Button
from src.interface.components.switch import Switch
from src.interface.components.text import Text
from src.core.services import scene_manager
from src.utils import Position, GameSettings
from src.utils.definition import Dest_Spawn_Dict
from typing import override

class NavigationScene(Scene):
    menuboard: Sprite
    back_button: Button
    go_button: Button
    go_text: Text
    game_manager: GameManager
    destinations: list[str]
    dest_texts: list[Text]
    dest_switches: list[Switch]
    dest_selected: str

    def __init__(self, game_manager: GameManager):
        super().__init__()
        self.game_manager = game_manager
        self.dest_selected = ""  # Initialize before use
        
        self.menuboard = Sprite("UI/raw/UI_Flat_Frame03a.png", (800, 600))
        self.menuboard.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 - 400, GameSettings.SCREEN_HEIGHT // 2 - 300))

        # Back Button
        self.back_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 340, GameSettings.SCREEN_HEIGHT // 2 - 340, 100, 100,
            lambda: scene_manager.overlay("clear")
        )                    

        # Get available destinations for current map
        self.destinations = []
        for dest in Dest_Spawn_Dict:
            if self.game_manager.current_map.path_name in Dest_Spawn_Dict[dest]:
                self.destinations.append(dest)
        
        # Create text and switch UI for each destination
        self.dest_texts = []
        self.dest_switches = []
        for i, dest in enumerate(self.destinations):
            txt = Text(dest, "Minecraft.ttf", GameSettings.SCREEN_WIDTH // 2 - 300, GameSettings.SCREEN_HEIGHT // 2 - 200 + i * 70, 48)
            self.dest_texts.append(txt)

            switch = Switch(
                "UI/raw/UI_Flat_ToggleRightOff01a.png", "UI/raw/UI_Flat_ToggleRightOn01a.png",
                GameSettings.SCREEN_WIDTH // 2 - 350, GameSettings.SCREEN_HEIGHT // 2 - 190 + i * 70,
                30, 30,
                lambda index=i: self.select_destination(index), None
            )
            self.dest_switches.append(switch)

        # Go button
        self.go_button = Button(
            "UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
            GameSettings.SCREEN_WIDTH // 2 + 185, GameSettings.SCREEN_HEIGHT // 2 + 135,
            180, 120, 
            lambda: self.navigate()
        )
        self.go_text = Text("GO", "Minecraft.ttf", GameSettings.SCREEN_WIDTH // 2 + 230, GameSettings.SCREEN_HEIGHT // 2 + 180, 48)
            
    def select_destination(self, i: int) -> None:
        self.dest_selected = self.destinations[i]
        for index, switch in enumerate(self.dest_switches):
            switch.set_state(index == i)

    def navigate(self) -> None:
        if not self.dest_selected:
            return
        current_scene = scene_manager._current_scene
        if hasattr(current_scene, 'navigate_to'):
            current_scene.navigate_to(self.dest_selected)

    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass

    @override
    def update(self, dt: float) -> None:
        self.back_button.update(dt)
        for switch in self.dest_switches:
            switch.update(dt)
        self.go_button.update(dt)

    @override
    def draw(self, screen: pg.Surface) -> None:
        dim = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        dim.fill((0, 0, 0, 128))
        screen.blit(dim, (0, 0))
        self.menuboard.draw(screen)
        self.back_button.draw(screen)
        for txt in self.dest_texts:
            txt.draw(screen)
        for switch in self.dest_switches:
            switch.draw(screen)
        self.go_button.draw(screen)
        self.go_text.draw(screen)