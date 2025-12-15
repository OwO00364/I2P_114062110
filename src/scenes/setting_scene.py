import pygame as pg

from src.sprites import Sprite
from src.scenes.scene import Scene
from src.core import GameManager
from src.utils import Logger
from src.interface.components import Button
from src.interface.components.switch import Switch
from src.interface.components.slider import Slider
from src.core.services import sound_manager, resource_manager, scene_manager
from src.utils import Position, GameSettings
from typing import override

class SettingScene(Scene):
    menuboard: Sprite
    back_button: Button
    save_button: Button
    load_button: Button
    quit_button: Button
    volume_slider: Slider
    mute_switch: Switch

    def __init__(self):
        super().__init__()
        manager = GameManager.load("saves/game0.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.menuboard = Sprite("UI/raw/UI_Flat_Frame03a.png", (800, 600))
        self.menuboard.update_pos(Position(GameSettings.SCREEN_WIDTH // 2 - 400, GameSettings.SCREEN_HEIGHT // 2 - 300))

        # Back Button
        self.back_button = Button(
            "UI/button_x.png", "UI/button_x_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 340, GameSettings.SCREEN_HEIGHT // 2 - 340, 100, 100,
            lambda: scene_manager.overlay("clear")
        )
        
        # Save Button
        self.save_button = Button(
            "UI/button_save.png", "UI/button_save_hover.png",
            GameSettings.SCREEN_WIDTH // 2 - 250, GameSettings.SCREEN_HEIGHT // 2 + 150, 100, 100,
            lambda: self.save()
        )

        # Load Button
        self.load_button = Button(
            "UI/button_load.png", "UI/button_load_hover.png",
            GameSettings.SCREEN_WIDTH // 2 - 50, GameSettings.SCREEN_HEIGHT // 2 + 150, 100, 100,
            lambda: self.load()
        )

        # Quit Button
        self.quit_button = Button(
            "UI/button_back.png", "UI/button_back_hover.png",
            GameSettings.SCREEN_WIDTH // 2 + 150, GameSettings.SCREEN_HEIGHT // 2 + 150, 100, 100,
            lambda: self.quit()
        )

        # Volume Slider
        self.volume_slider = Slider(
            "UI/raw/UI_Flat_Bar01a.png", "UI/raw/UI_Flat_Bar05a.png",
            "UI/raw/UI_Flat_Button02a_4.png", "UI/raw/UI_Flat_Button02a_1.png",
            GameSettings.SCREEN_WIDTH // 2 - 350, GameSettings.SCREEN_HEIGHT // 2 - 100, 500, 100,
            initial_fullness = GameSettings.AUDIO_VOLUME * 100.0,
            on_value_change = self.change_volume
        )
        # mute switch
        self.mute_switch = Switch(
            "UI/raw/UI_Flat_ToggleRightOff01a.png", "UI/raw/UI_Flat_ToggleRightOn01a.png",
            GameSettings.SCREEN_WIDTH // 2 + 200, GameSettings.SCREEN_HEIGHT // 2 - 150, 50, 50,
            on_state= lambda: self.mute(),
            off_state= lambda: self.unmute()
        )

    def save(self) -> None:
        scene_manager.overlay("clear")
        self.game_manager.save("saves/game1.json")

    def load(self) -> None:
        scene_manager.overlay("clear")
        manager = GameManager.load("saves/game1.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        self.game_manager.save("saves/autosave.json")
        if scene_manager._scenes.get("game"):
            scene_manager.change_scene("game")
        else:
            Logger.error("Game scene not found")
            exit(1)

    def quit(self) -> None:
        if scene_manager.get_current_scene() == scene_manager.get_scene("menu"):
            pg.quit()
        elif scene_manager.get_current_scene() == scene_manager.get_scene("game"):
            scene_manager.overlay("clear")
            scene_manager.change_scene("menu")
        elif scene_manager.get_current_scene() == scene_manager.get_scene("battle"):
            scene_manager.overlay("clear")
            scene_manager.change_scene("game")

    def change_volume(self, volume: float) -> None:
        GameSettings.AUDIO_VOLUME = volume
        if sound_manager.current_bgm:
            sound_manager.current_bgm.set_volume(volume)
        pass

    def mute(self) -> None:
        sound_manager.is_muted = True
        if sound_manager.current_bgm:
            sound_manager.current_bgm.set_volume(0.0)
        pass

    def unmute(self) -> None:
        sound_manager.is_muted = False
        self.change_volume(GameSettings.AUDIO_VOLUME)
        pass

    @override
    def enter(self) -> None:
        manager = GameManager.load("saves/autosave.json")
        if manager is None:
            Logger.error("Failed to load game manager")
            exit(1)
        self.game_manager = manager
        if sound_manager.is_muted:
            self.mute_switch.set_state(True)
        else:
            self.mute_switch.set_state(False)
        pass

    @override
    def exit(self) -> None:
        pass

    @override
    def update(self, dt: float) -> None:
        self.back_button.update(dt)
        if not GameSettings.IS_ONLINE: # disable save/load in online mode
            self.save_button.update(dt)
            self.load_button.update(dt)
        self.quit_button.update(dt)
        self.mute_switch.update(dt)
        if not sound_manager.is_muted:
            self.volume_slider.update(dt)
        pass

    @override
    def draw(self, screen: pg.Surface) -> None:
        dim = pg.Surface((GameSettings.SCREEN_WIDTH, GameSettings.SCREEN_HEIGHT), pg.SRCALPHA)
        dim.fill((0, 0, 0, 128))
        screen.blit(dim, (0, 0))
        self.menuboard.draw(screen)
        self.back_button.draw(screen)
        if not GameSettings.IS_ONLINE:
            self.save_button.draw(screen)
            self.load_button.draw(screen)
        self.quit_button.draw(screen)
        self.volume_slider.draw(screen)
        self.mute_switch.draw(screen)
        font = resource_manager.get_font("Minecraft.ttf", 30)
        volume_label = font.render("Volume", True, (255, 255, 255))
        screen.blit(volume_label, (GameSettings.SCREEN_WIDTH // 2 - 350, GameSettings.SCREEN_HEIGHT // 2 - 150))
        current_volume_label = font.render(str(int(self.volume_slider.track.fullness * 100)), True, (255, 255, 255))
        screen.blit(current_volume_label, (GameSettings.SCREEN_WIDTH // 2 + 150, GameSettings.SCREEN_HEIGHT // 2 - 150))