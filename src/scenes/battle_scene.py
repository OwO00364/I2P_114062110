import pygame as pg
import random

from src.scenes.scene import Scene
from src.core import GameManager, OnlineManager
from src.utils import Logger, GameSettings, Position
from src.core.services import scene_manager
from typing import Callable
from src.scenes.backpack_scene import BackpackScene
from src.scenes.change_mon_scene import ChangeMonScene
from src.sprites import Sprite, BackgroundSprite
from src.interface.components import Button
from src.interface.components.text import Text
from src.utils.definition import Monster, Item, Stat_Dict, Element_Dict
from src.interface.components.monster_display import Monster_display
from typing import override

class BattleScene(Scene):
    # scene components
    background: BackgroundSprite
    game_manager: GameManager
    backpack_button: Button
    setting_button: Button
    textbox: Sprite
    log: list[Text] = []
    cur_mon_stats: list[Text] = []
    opponent_stats: list[Text] = []

    monsters: list[Monster]
    i:int # track initial monster count
    items: list[Item]
    enemies: list[Monster]
    trainer_name: str | None = None
    wild_battle: bool = False

    ic: int = 0  # index of current monster in monsters list
    cur_monster: Monster | None = None
    cur_monster_display: Monster_display
    io: int = 0  # index of opponent in enemies list
    opponent: Monster | None = None
    opponent_display: Monster_display

    can_act: bool = True
    attack_button: Button
    item_button: Button
    change_button: Button
    skip_button: Button
    can_end: bool = False


    def __init__(self, enemies: list[Monster] | None = None , trainer_name: str | None = None) -> None:
        self.background = BackgroundSprite("backgrounds/background1.png")
        super().__init__()
        manager = GameManager.load("saves/autosave.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.game_manager.save("saves/inbattle_save.json")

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
        self.textbox = Sprite("UI/raw/UI_Flat_Frame01a.png",(GameSettings.SCREEN_WIDTH - 100, 300))
        self.textbox.update_pos(Position(50, GameSettings.SCREEN_HEIGHT - 350))
        self.log = []
        for i in range(4):
            log_text = Text("","Minecraft.ttf",GameSettings.SCREEN_WIDTH//2 - 210,GameSettings.SCREEN_HEIGHT - 310 + i*35,28)
            self.log.append(log_text)
        self.add_log("Bumped into battle!")

        if enemies is not None:
            self.enemies = enemies
        self.i = len(self.game_manager.bag._monsters_data)
        if trainer_name is not None:
            self.trainer_name = trainer_name

    def overlay_backpack(self,) -> None:
        scene_manager.register_overlay_scene("backpack", BackpackScene(self.game_manager)) #update backpack scene's game manager
        scene_manager.overlay("backpack")
    
    def overlay_setting(self,) -> None:
        scene_manager.overlay("setting")


#..........................................................................................
    # turns and battle management

    def start_turn(self) -> None:
        self.can_act = True
        self.monsters = self.game_manager.bag._monsters_data
        self.items = self.game_manager.bag._items_data
        if self.cur_monster is None or not self.cur_monster["alive"]:
            for i in range(len(self.monsters)):
                monster = self.monsters[i]
                if monster["alive"]:
                    self.cur_monster = monster
                    self.ic = i
                    break
        for i in range(len(self.enemies)):
            enemy = self.enemies[i]
            if enemy["alive"]:
                self.opponent = enemy
                self.io = i
                break
        self.attack_button = self.init_option_buttons(1, lambda: self.attack_option())
        self.item_button = self.init_option_buttons(2, lambda: self.item_option())
        self.change_button = self.init_option_buttons(3, lambda: self.change_option())
        self.skip_button = self.init_option_buttons(4, lambda: self.enemy_turn())
        self.attack_button_text = self.init_option_texts(1, "Attack")
        self.item_button_text = self.init_option_texts(2, "Item")
        self.change_button_text = self.init_option_texts(3, "Change")
        self.skip_button_text = self.init_option_texts(4, "Next")
        self.update_monster_stats()

    def update_monster_stats(self) -> None:
        if self.cur_monster is not None:
            self.cur_monster = self.monsters[self.ic]
            self.cur_monster_display = Monster_display(self.cur_monster, 100, 250, 400, 112)
        if self.opponent is not None:
            self.opponent = self.enemies[self.io]
            self.opponent_display = Monster_display(self.opponent, GameSettings.SCREEN_WIDTH - 500, 250, 400, 112)
        self.cur_mon_stats = []
        self.opponent_stats = []
        if self.cur_monster is not None:
            name_text = Text(f"{self.cur_monster['name']} Lv.{self.cur_monster['level']}", "Minecraft.ttf", 120, 400, 30)
            hp_text = Text(f"HP: {self.cur_monster['hp']}/{Stat_Dict[self.cur_monster['name']]['max_hp'](self.cur_monster['level'])}", "Minecraft.ttf", 120, 440, 24)
            atk_text = Text(f"ATK: {Stat_Dict[self.cur_monster['name']]['atk'](self.cur_monster['level'],self.cur_monster['evolved'])}", "Minecraft.ttf", 120, 480, 24)
            def_text = Text(f"DEF: {Stat_Dict[self.cur_monster['name']]['def'](self.cur_monster['level'],self.cur_monster['evolved'])}", "Minecraft.ttf", 120, 520, 24)
            self.cur_mon_stats.append(name_text)
            self.cur_mon_stats.append(hp_text)
            self.cur_mon_stats.append(atk_text)
            self.cur_mon_stats.append(def_text)
        if self.opponent is not None:
            name_text = Text(f"{self.opponent['name']} Lv.{self.opponent['level']}", "Minecraft.ttf", GameSettings.SCREEN_WIDTH - 360, 400, 30)
            hp_text = Text(f"HP: {self.opponent['hp']}/{Stat_Dict[self.opponent['name']]['max_hp'](self.opponent['level'])}", "Minecraft.ttf", GameSettings.SCREEN_WIDTH - 360, 440, 24)
            atk_text = Text(f"ATK: {Stat_Dict[self.opponent['name']]['atk'](self.opponent['level'],self.opponent['evolved'])}", "Minecraft.ttf", GameSettings.SCREEN_WIDTH - 360, 480, 24)
            def_text = Text(f"DEF: {Stat_Dict[self.opponent['name']]['def'](self.opponent['level'],self.opponent['evolved'])}", "Minecraft.ttf", GameSettings.SCREEN_WIDTH - 360, 520, 24)
            self.opponent_stats.append(name_text)
            self.opponent_stats.append(hp_text)
            self.opponent_stats.append(atk_text)
            self.opponent_stats.append(def_text)
    
    def init_option_buttons(self, i: int, f: Callable[[], None]) -> Button:
        return Button(
            "UI/raw/UI_Flat_Button01a_4.png", "UI/raw/UI_Flat_Button01a_1.png",
            (GameSettings.SCREEN_WIDTH-100)*i//5-50, GameSettings.SCREEN_HEIGHT - 150, 200, 75, f
        )
    def init_option_texts(self, i: int, text:str) -> Text:
        return Text(
            text, "Minecraft.ttf", (GameSettings.SCREEN_WIDTH-100)*i//5-20, GameSettings.SCREEN_HEIGHT - 130, 36
        )
        

    def attack(self,attacker,defender) -> None:
        a_name = attacker["name"]
        d_name = defender["name"]
        a_element = Stat_Dict[a_name]["element"]
        d_element = Stat_Dict[d_name]["element"]
        atk = Stat_Dict[a_name]["atk"](attacker["level"],attacker["evolved"])
        dfs = Stat_Dict[d_name]["def"](defender["level"],defender["evolved"])

        if "strength" in attacker["effects"]:
            atk *= 1.5

        self.add_log(f"{a_name} attacks {d_name}")
        damage = atk

        if a_element in Element_Dict[d_element]["weak"]:
            self.add_log("attack bypassed defense !")
        else:
            damage -= dfs
        if d_element in Element_Dict[a_element]["strong"]:
            self.add_log("it's super effective !")
            damage *= 1.5
        
        if "resistance" in defender["effects"]:
            damage *= 0.5
        
        if damage < 5:
            self.add_log("dealt minimum damage...")
            damage = 5 # minimum damage
        else:
            damage = int(damage)
        self.add_log(f"{d_name} is damaged by {damage} !")
        defender["hp"] -= damage
        if defender["hp"] <= 0:
            defender["hp"] = 0
            defender["alive"] = False
            self.add_log(f"{d_name} has fainted !")
        
    def attack_option(self) -> None:
        self.attack(self.cur_monster, self.opponent)
        if self.opponent is not None and self.cur_monster is not None:
            if self.opponent["alive"] == False:
                dropped_xp = int(self.opponent["level"] * 1.2) # gain xp for defeating enemy, for testing purpose it's now very high
                self.cur_monster["xp"] += dropped_xp 
                self.add_log(f"{self.cur_monster['name']} gained {dropped_xp} XP !")
                if self.cur_monster["xp"] >= self.cur_monster["level"]:
                    self.cur_monster["xp"] -= self.cur_monster["level"]
                    self.cur_monster["level"] += 1
                    if self.cur_monster["level"] > 40:
                        self.cur_monster["level"] = 40  # cap level at 40
                        if self.cur_monster["evolved"] == False:
                            self.cur_monster["evolved"] = True
                            self.add_log(f"{self.cur_monster['name']} has evolved !")
                        else:
                            self.add_log(f"{self.cur_monster['name']} already reached max level !")
                    else:
                        self.add_log(f"{self.cur_monster['name']} leveled up to level {self.cur_monster['level']} !")
                    # update stats upon level up
                    name = self.cur_monster["name"]
                    self.cur_monster["hp"] = Stat_Dict[name]["max_hp"](self.cur_monster["level"])
        self.update_monster_stats()
        self.can_act = False
    
    def item_option(self) -> None:
        self.overlay_backpack()
    
    def change_option(self) -> None:
        scene_manager.register_overlay_scene("change_mon", ChangeMonScene(self.game_manager)) #update change monster scene's game manager
        scene_manager.overlay("change_mon")

    def change_mon(self, new_monster: Monster) -> None:
        if new_monster["alive"] == False:
            self.add_log(f"Cannot switch to {new_monster['name']} because it is fainted.")
            return
        if self.cur_monster and new_monster["name"] == self.cur_monster["name"]:
            self.add_log(f"{new_monster['name']} is already on battle.")
            return
        self.add_log(f"Switched to {new_monster['name']}.")
        self.ic = self.monsters.index(new_monster)
        self.update_monster_stats()

    def enemy_turn(self) -> None:
        if self.can_end:
            self.end_battle()
            return
        if self.opponent is not None and self.opponent["alive"]:
            self.attack(self.opponent, self.cur_monster)
        self.end_turn()
        
    def end_turn(self) -> None:
        # update monsters and enemies data
        if self.cur_monster is not None:
            self.monsters[self.ic] = self.cur_monster
        if self.opponent is not None:
            self.enemies[self.io] = self.opponent
        # check for victory or defeat
        for monster in self.monsters:
            if monster["alive"]:
                break
        else:
            self.add_log("All your monsters have fainted. You lose !")
            self.can_end = True
            return
        for enemy in self.enemies:
            if enemy["alive"]:
                break
        else:
            # victory
            self.add_log("All enemies defeated. You win !")

            if self.game_manager.bag:
                earned = 0
                for enemy in self.enemies:
                    earned += random.randint(1,3)
                self.game_manager.bag.add_item_by_name("Coins", earned)
                self.add_log(f"You earned {earned} coins.")
                

            if len(self.game_manager.bag._monsters_data) > self.i:
                self.add_log("A new monster has joined your team !")

            self.can_end = True
            return
        # save progress and start next turn
        self.game_manager.save("saves/inbattle_save.json")
        scene_manager.change_scene("battle")  #reload battle scene for next turn

    def end_battle(self) -> None:

        for trainer in self.game_manager.enemy_trainers[self.game_manager.current_map_key]:
            if self.trainer_name and trainer.name == self.trainer_name:
                trainer.lose = True
                break

        for monster in self.monsters:
            monster["effects"] = []  # clear all effects after battle

        if len(self.game_manager.bag._monsters_data) > self.i:
            for monster in self.game_manager.bag._monsters_data[self.i:]:
                monster["alive"] = True

        self.game_manager.save("saves/inbattle_save.json")
        self.game_manager.save("saves/autosave.json")
        scene_manager.change_scene("game")



    def add_log(self, message: str) -> None:
        for i in range(len(self.log)-1):
            t = self.log[i+1].get_text()
            self.log[i].update_text(t)
            self.log[i].update_size(min(840//max(len(t),1), 28))
        self.log[-1].update_text(message)
        self.log[-1].update_size(min(840//max(len(message),1), 28))

    @override
    def enter(self) -> None:
        manager = GameManager.load("saves/inbattle_save.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.start_turn()
        pass
        
    @override
    def exit(self) -> None:
        self.game_manager.save("saves/inbattle_save.json")
        pass
        
    @override
    def update(self, dt: float):
        self.backpack_button.update(dt)
        self.setting_button.update(dt)
        self.cur_monster_display.update(dt)
        self.opponent_display.update(dt)
        if self.can_act:
            self.attack_button.update(dt)
            self.item_button.update(dt)
            self.change_button.update(dt)
        self.skip_button.update(dt)
        pass
        
    @override
    def draw(self, screen: pg.Surface):   
        self.background.draw(screen)
        self.textbox.draw(screen)
        for log_text in self.log:
            log_text.draw(screen)
        for stat_text in self.cur_mon_stats:
            stat_text.draw(screen)
        for stat_text in self.opponent_stats:
            stat_text.draw(screen)

        self.backpack_button.draw(screen)
        self.setting_button.draw(screen)  
        self.cur_monster_display.draw(screen)
        self.opponent_display.draw(screen)
        if self.can_act:
            self.attack_button.draw(screen)
            self.attack_button_text.draw(screen)
            self.item_button.draw(screen)
            self.item_button_text.draw(screen)
            self.change_button.draw(screen)
            self.change_button_text.draw(screen)
        self.skip_button.draw(screen)
        self.skip_button_text.draw(screen)

        pass
