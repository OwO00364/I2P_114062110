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

class BackpackScene(Scene):
    
    game_manager : GameManager
    menuboard: Sprite
    line: Sprite
    back_button: Button

    monsters_inbag: list[Monster_display]
    monsters_select_switchs: list[Switch]
    selected_mon_index: int = -1
    items_inbag: list[Item_display]
    items_select_switchs: list[Switch]
    selected_item_index: int = -1
    use_item_button: Button
    use_item_text: Text

    def __init__(self, game_manager: GameManager):
        super().__init__()
        self.game_manager = game_manager 
        self.menuboard = Sprite("UI/raw/UI_Flat_Frame03a.png", (800, 600))
        self.menuboard.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 - 400, GameSettings.SCREEN_HEIGHT // 2 - 300))
        self.line = Sprite("UI/raw/UI_Flat_BarFill01g.png", (10, 580))
        self.line.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 + 160 , GameSettings.SCREEN_HEIGHT // 2 - 290))
        self.back_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 340, GameSettings.SCREEN_HEIGHT // 2 - 340, 100, 100,
            lambda: self.back()
        )
        self.display()

        self.use_item_button = Button("UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
                                 GameSettings.SCREEN_WIDTH // 2 + 185,GameSettings.SCREEN_HEIGHT // 2 + 135,
                                 180, 60, self.use_on_click)
        self.use_item_text = Text("Use","Minecraft.ttf",GameSettings.SCREEN_WIDTH // 2 + 230,GameSettings.SCREEN_HEIGHT // 2 + 150,36)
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

        # list of items for display
        self.items_inbag = []
        self.items_select_switchs = []
        for i, Item in enumerate(self.game_manager.bag._items_data):
            item_component = Item_display(Item,
                                       GameSettings.SCREEN_WIDTH // 2 + 175,
                                       GameSettings.SCREEN_HEIGHT // 2 - 250 + i * 80,
                                       200,
                                       60)
            self.items_inbag.append(item_component)
            # create select switch for each item
            item_select_switch = Switch(None, "UI/raw/UI_Flat_Select01a_1.png",
                GameSettings.SCREEN_WIDTH // 2 + 180,
                GameSettings.SCREEN_HEIGHT // 2 - 250 + i * 80,
                60,60,lambda index=i: self.select_item(index)
            )
            if i == self.selected_item_index:
                item_select_switch.set_state(True)
            self.items_select_switchs.append(item_select_switch)
    
    def back(self):
        scene_manager.overlay("clear")
        if scene_manager.get_current_scene().__class__.__name__ == "BattleScene":
            print("Resuming battle...")
            self.game_manager.save("saves/inbattle_save.json")
            scene_manager.change_scene("battle")

    def select_monster(self, index: int) -> None:
        self.selected_mon_index = index
        for i, switch in enumerate(self.monsters_select_switchs):
            if i != index:
                switch.set_state(False)

    def select_item(self, index: int) -> None:
        self.selected_item_index = index
        for i, switch in enumerate(self.items_select_switchs):
            if i != index:
                switch.set_state(False)

    def use_on_click(self) -> None:
        d = {"Heal Potion": self.use_heal_potion,
            "Strength Potion": self.use_strength_potion, 
            "Resistance Potion": self.use_resistance_potion, 
            "Pokeball": self.use_pokeball}
        
        if self.selected_item_index == -1:
            Logger.info("No item selected to use.")
            return
        item = self.game_manager.bag._items_data[self.selected_item_index]
        if item["name"] in d:
            d[item["name"]]()  # call the corresponding use function
        else:
            Logger.info(f"Item {item['name']} cannot be used right now.")
        pass

    def use_heal_potion(self) -> None:
        if self.selected_mon_index == -1:
            Logger.info("No monster selected to use Heal Potion on.")
            return
        monster = self.game_manager.bag._monsters_data[self.selected_mon_index]
        if monster["alive"]:
            max = Stat_Dict[monster["name"]]["max_hp"](monster["level"])
            if monster["hp"] < max:
                self.game_manager.bag.use_item("Heal Potion")
                heal_amount = min(50, max - monster["hp"])
                monster["hp"] += heal_amount
                if scene_manager.get_currrent_scene_name() == "battle":
                    s = scene_manager.get_current_scene()
                    s.add_log(f"Used Heal Potion on {monster['name']}, healed {heal_amount} HP!")
                self.display()  # refresh display to update
            else:
                Logger.info(f"{monster['name']} is already at full health.")
        else:
            Logger.info(f"Cannot use Heal Potion on {monster['name']} because it is fainted.")
        pass

    def use_strength_potion(self) -> None:
        if self.selected_mon_index == -1:
            Logger.info("No monster selected to use Strength Potion on.")
            return
        monster = self.game_manager.bag._monsters_data[self.selected_mon_index]
        if monster["alive"]:
            if "strength" not in monster["effects"]:
                self.game_manager.bag.use_item("Strength Potion")
                monster["effects"].append("strength")
                s = scene_manager.get_current_scene()
                if scene_manager.get_currrent_scene_name() == "battle":
                    s = scene_manager.get_current_scene()
                    s.add_log(f"Used Strength Potion on {monster['name']}, attack increased!")
                self.display()  # refresh display to update
            else:
                Logger.info(f"{monster['name']} already has Strength effect.")
        else:
            Logger.info(f"Cannot use Strength Potion on {monster['name']} because it is fainted.")
        pass

    def use_resistance_potion(self) -> None:
        if self.selected_mon_index == -1:
            Logger.info("No monster selected to use Resistance Potion on.")
            return
        monster = self.game_manager.bag._monsters_data[self.selected_mon_index]
        if monster["alive"]:
            if "resistance" not in monster["effects"]:
                self.game_manager.bag.use_item("Resistance Potion")
                monster["effects"].append("resistance")
                s = scene_manager.get_current_scene()
                if scene_manager.get_currrent_scene_name() == "battle":
                    s = scene_manager.get_current_scene()
                    s.add_log(f"Used Resistance Potion on {monster['name']}, defense increased!")
                self.display()  # refresh display to update
            else:
                Logger.info(f"{monster['name']} already has Resistance effect.")
        else:
            Logger.info(f"Cannot use Resistance Potion on {monster['name']} because it is fainted.")
        pass

    def use_pokeball(self) -> None:
        if scene_manager.get_current_scene().__class__.__name__ == "BattleScene":
            battle_scene = scene_manager.get_current_scene()
            monster = battle_scene.__getattribute__("opponent")
            if battle_scene.__getattribute__("wild_battle"):
                if monster["alive"]:
                    self.game_manager.bag.use_item("Pokeball")
                    self.game_manager.bag.add_monster(monster)
                    monster["alive"] = False  # remove monster from battle
                    battle_scene.add_log(f"Used pokeball on {monster['name']}, caught successfully!")
                    scene_manager.overlay("clear")
                else:
                    Logger.info(f"Cannot use pokeball on {monster['name']} because it is fainted.")
            else:
                Logger.info("Cannot use pokeball in a trainer battle.")
        else:
            Logger.info("Cannot use pokeball outside battle")
        pass
    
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
        for item_component in self.items_inbag:
            item_component.update(dt)
        for switch in self.monsters_select_switchs:
            switch.update(dt)
        for switch in self.items_select_switchs:
            switch.update(dt)
        self.use_item_button.update(dt)
        pass

    @override
    def draw(self, screen: pg.Surface) -> None:
        dim = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        dim.fill((0, 0, 0, 128))
        screen.blit(dim, (0, 0))
        self.menuboard.draw(screen)
        self.line.draw(screen)
        self.back_button.draw(screen)
        font = resource_manager.get_font("Minecraft.ttf", 96)
        bag_font = font.render("BAG", True, (0, 0, 0))
        _ = screen.blit(bag_font, (GameSettings.SCREEN_WIDTH // 2 + 280 - bag_font.get_width() // 2,
                                   GameSettings.SCREEN_HEIGHT // 2 + 250 - bag_font.get_height() // 2))
        for monster_component in self.monsters_inbag:
            monster_component.draw(screen)
        for item_component in self.items_inbag:
            item_component.draw(screen)
        for switch in self.monsters_select_switchs:
            switch.draw(screen)
        for switch in self.items_select_switchs:
            switch.draw(screen)
        self.use_item_button.draw(screen)
        self.use_item_text.draw(screen)
        pass