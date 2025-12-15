import pygame as pg

from src.utils import GameSettings
from src.utils import Logger
from src.sprites import Sprite
from src.scenes.scene import Scene
from src.interface.components import Button
from src.interface.components.item_display import Item_display
from src.interface.components.switch import Switch
from src.interface.components.text import Text
from src.utils.definition import Item, Item_dicts
from src.core.services import scene_manager
from src.core import GameManager
from src.utils import Position
from typing import override

class ShopScene(Scene):
    
    game_manager : GameManager
    menuboard: Sprite
    line: Sprite
    back_button: Button
    player_items_displays: list[Item_display] = []
    goods: list[Item]
    goods_displays: list[Item_display] = []
    select_switchs: list[Switch] = []
    selected_index: int = -1
    buy_button: Button
    buy_text: Text

    def __init__(self, items: list[Item]):
        super().__init__()
        manager = GameManager.load("saves/autosave.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.menuboard = Sprite("UI/raw/UI_Flat_Frame03a.png", (800, 600))
        self.menuboard.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 - 400, GameSettings.SCREEN_HEIGHT // 2 - 300))
        self.line = Sprite("UI/raw/UI_Flat_BarFill01g.png", (10, 580))
        self.line.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 + 160 , GameSettings.SCREEN_HEIGHT // 2 - 290))
        self.back_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 340, GameSettings.SCREEN_HEIGHT // 2 - 340, 100, 100,
            lambda: self.back()
        )
        self.goods = items  # items that shop sells
        self.sep = len(self.goods)
        self.display()

        self.buy_button = Button("UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
                                 GameSettings.SCREEN_WIDTH // 2 - 35,GameSettings.SCREEN_HEIGHT // 2 + 210,
                                 180, 60, self.buy_item)
        self.buy_text = Text("Buy","Minecraft.ttf",GameSettings.SCREEN_WIDTH // 2 + 10,GameSettings.SCREEN_HEIGHT // 2 + 225,36)
        self.sell_button = Button("UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
                                 GameSettings.SCREEN_WIDTH // 2 + 185,GameSettings.SCREEN_HEIGHT // 2 + 210,
                                 180, 60, self.sell_item)
        self.sell_text = Text("Sell","Minecraft.ttf",GameSettings.SCREEN_WIDTH // 2 + 230,GameSettings.SCREEN_HEIGHT // 2 + 225,36)

    def display(self) -> None:
        self.select_switchs = []
        # Display shop's items
        self.goods_displays = []
        for i, item in enumerate(self.goods):
            # Create item display with price shown
            item_display = Item_display(
                item,
                GameSettings.SCREEN_WIDTH // 2 - 370 + (i // 5) * 255,
                GameSettings.SCREEN_HEIGHT // 2 - 250 + (i % 5) * 95,
                250,75, True
            ) 
            self.goods_displays.append(item_display)
            # create select switch for each item
            item_select_switch = Switch(None, "UI/raw/UI_Flat_Select01a_1.png",
                GameSettings.SCREEN_WIDTH // 2 -365 + (i // 5) * 255,
                GameSettings.SCREEN_HEIGHT // 2 - 250 + i * 95,
                75,75,lambda index=i: self.select_item(index)
                )
            if i == self.selected_index:
                item_select_switch.set_state(True)
            self.select_switchs.append(item_select_switch)

        # Display player's items
        self.player_items_displays = []
        for i, item in enumerate(self.game_manager.bag._items_data):
            # Create item display
            item_display = Item_display(
                item,
                GameSettings.SCREEN_WIDTH // 2 + 175,
                GameSettings.SCREEN_HEIGHT // 2 - 250 + i * 80,
                200,60, True
            )
            self.player_items_displays.append(item_display)
            # create select switch for each item
            item_select_switch = Switch(None, "UI/raw/UI_Flat_Select01a_1.png",
                GameSettings.SCREEN_WIDTH // 2 + 180,
                GameSettings.SCREEN_HEIGHT // 2 - 250 + i * 80,
                60,60,lambda index=i+self.sep: self.select_item(index)
            )
            if i == self.selected_index - self.sep:
                item_select_switch.set_state(True)
            self.select_switchs.append(item_select_switch)

    def back(self) -> None:
        scene_manager.overlay("clear")
        self.game_manager.save("saves/autosave.json")
        scene_manager.change_scene("game") #reload game scene to update player's items

    def select_item(self, index: int) -> None:
        self.selected_index = index
        for i, switch in enumerate(self.select_switchs):
            if i != index:
                switch.set_state(False)

    def buy_item(self) -> None:
        if self.selected_index == -1 or self.selected_index >= self.sep:
            return
        item_to_buy = self.goods[self.selected_index]
        # check if player has enough coins
        coins = next((item for item in self.game_manager.bag._items_data if item["name"] == "Coins"), None)
        if coins is None or coins["count"] < Item_dicts[item_to_buy["name"]]["price"]:
            Logger.info("Not enough coins to buy this item.")
            return
        # deduct coins
        coins["count"] -= Item_dicts[item_to_buy["name"]]["price"]
        # add item to player's bag
        existing_item = next((item for item in self.game_manager.bag._items_data if item["name"] == item_to_buy["name"]), None)
        if existing_item:
            existing_item["count"] += 1
        else:
            self.game_manager.bag._items_data.append({
                "name": item_to_buy["name"],
                "count": 1,
                "sprite_path": Item_dicts[item_to_buy["name"]]["sprite_path"],
                "price": Item_dicts[item_to_buy["name"]]["price"]
            })
        Logger.info(f"Bought 1 {item_to_buy['name']}.")
        # refresh item displays
        self.display()

    def sell_item(self) -> None:
        if self.selected_index < self.sep:
            return
        item_to_sell = self.game_manager.bag._items_data[self.selected_index - self.sep]
        # add coins to player
        coins = next((item for item in self.game_manager.bag._items_data if item["name"] == "Coins"), None)
        if coins is None:
            self.game_manager.bag._items_data.append({
                "name": "Coins",
                "count": Item_dicts[item_to_sell["name"]]["price"],
                "sprite_path": Item_dicts["Coins"]["sprite_path"],
                "price": 1
            })
        else:
            coins["count"] += Item_dicts[item_to_sell["name"]]["price"]
        # remove item from player's bag
        item_to_sell["count"] -= 1
        if item_to_sell["count"] <= 0:
            self.game_manager.bag._items_data.remove(item_to_sell)
        Logger.info(f"Sold 1 {item_to_sell['name']}.")
        # refresh item displays
        self.display()

    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass

    @override
    def update(self, dt: float) -> None:
        self.back_button.update(dt)
        for switch in self.select_switchs:
            switch.update(dt)
        self.buy_button.update(dt)
        self.sell_button.update(dt)
        pass

    @override
    def draw(self, screen: pg.Surface) -> None:
        dim = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        dim.fill((0, 0, 0, 128))
        screen.blit(dim, (0, 0))
        self.menuboard.draw(screen)
        self.line.draw(screen)
        self.back_button.draw(screen)
        for item_display in self.goods_displays:
            item_display.draw(screen)
        for item_display in self.player_items_displays:
            item_display.draw(screen)
        for switch in self.select_switchs:
            switch.draw(screen)
        self.buy_button.draw(screen)
        self.buy_text.draw(screen)
        self.sell_button.draw(screen)
        self.sell_text.draw(screen)
        pass