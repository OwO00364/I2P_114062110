import pygame as pg

from src.utils import GameSettings
from src.utils import Logger
from src.sprites import Sprite
from src.scenes.scene import Scene
from src.interface.components import Button
from src.interface.components.switch import Switch
from src.interface.components.text import Text
from src.utils.definition import Stat_Dict
from src.interface.components.monster_display import Monster_display
from src.interface.components.item_display import Item_display
from src.core.services import scene_manager, resource_manager
from src.core import GameManager
from src.utils import Position
from typing import override

class ChangeMonScene(Scene):
    
    game_manager : GameManager
    menuboard: Sprite
    back_button: Button

    monsters_inbag: list[Monster_display]
    monsters_select_switchs: list[Switch]
    selected_mon_index: int = -1
    choose_button: Button
    choose_text: Text

    def __init__(self, game_manager: GameManager):
        super().__init__()
        self.game_manager = game_manager 
        self.menuboard = Sprite("UI/raw/UI_Flat_Frame03a.png", (800, 600))
        self.menuboard.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 - 400, GameSettings.SCREEN_HEIGHT // 2 - 300))
        self.back_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 340, GameSettings.SCREEN_HEIGHT // 2 - 340, 100, 100,
            lambda: self.back()
        )
        self.display()

        self.choose_button = Button("UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
                                 GameSettings.SCREEN_WIDTH // 2 + 185,GameSettings.SCREEN_HEIGHT // 2 + 210,
                                 180, 60, self.use_on_click)
        self.choose_text = Text("Choose","Minecraft.ttf",GameSettings.SCREEN_WIDTH // 2 + 215,GameSettings.SCREEN_HEIGHT // 2 + 225,36)
        pass

    def display(self) -> None:
        # list of monsters for display
        self.monsters_inbag = []
        self.monsters_select_switchs = []
        for i, Monster in enumerate(self.game_manager.bag._monsters_data):
            monster_component = Monster_display(Monster,
                                             GameSettings.SCREEN_WIDTH // 2 - 370 + i%2 * 255,
                                             GameSettings.SCREEN_HEIGHT // 2 - 250 + i//2 * 85,
                                             250,
                                             70)
            self.monsters_inbag.append(monster_component)
            # create select switch for each monster
            monster_select_switch = Switch(None, "UI/raw/UI_Flat_Select01a_1.png",
                GameSettings.SCREEN_WIDTH // 2 - 375 + i%2 * 255,
                GameSettings.SCREEN_HEIGHT // 2 - 255 + i//2 * 85,
                260,80,lambda index=i: self.select_monster(index)
            )
            if i == self.selected_mon_index:
                monster_select_switch.set_state(True)
            self.monsters_select_switchs.append(monster_select_switch)
    
    def back(self):
        scene_manager.overlay("clear")

    def select_monster(self, index: int) -> None:
        self.selected_mon_index = index
        for i, switch in enumerate(self.monsters_select_switchs):
            if i != index:
                switch.set_state(False)

    def use_on_click(self) -> None:
        if self.selected_mon_index == -1:
            Logger.warning("No monster selected!")
            return
        selected_monster = self.game_manager.bag._monsters_data[self.selected_mon_index]
        Logger.info(f"Selected monster: {selected_monster['name']}")
        scene_manager.get_current_scene().change_mon(selected_monster)
        scene_manager.overlay("clear")
    
    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass

    @override
    def update(self, dt: float) -> None:
        self.back_button.update(dt)
        for monster_component in self.monsters_inbag:
            monster_component.update(dt)
        for switch in self.monsters_select_switchs:
            switch.update(dt)
        self.choose_button.update(dt)
        pass

    @override
    def draw(self, screen: pg.Surface) -> None:
        dim = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        dim.fill((0, 0, 0, 128))
        screen.blit(dim, (0, 0))
        self.menuboard.draw(screen)
        self.back_button.draw(screen)
        for monster_component in self.monsters_inbag:
            monster_component.draw(screen)
        for switch in self.monsters_select_switchs:
            switch.draw(screen)
        self.choose_button.draw(screen)
        self.choose_text.draw(screen)
        pass