import pygame as pg

from src.scenes.scene import Scene
from src.utils import Logger

class SceneManager:
    
    _scenes: dict[str, Scene]
    _current_scene: Scene | None = None
    _next_scene: str | None = None

    using_save: str | None = None

    # Overlay scenes
    _overlay_scenes: dict[str, Scene]
    _current_overlay: Scene | None = None
    
    def __init__(self):
        Logger.info("Initializing SceneManager")
        self._scenes = {}
        self._overlay_scenes = {}
        
    def register_scene(self, name: str, scene: Scene) -> None:
        self._scenes[name] = scene

    def remove_scene(self, name: str) -> None:
        if name in self._scenes:
            del self._scenes[name]
        else:
            raise ValueError(f"Scene '{name}' not found")
        
    def get_scene(self, name: str) -> Scene | None:
        return self._scenes.get(name, None)
    
    def get_current_scene(self) -> Scene | None:
        return self._current_scene
    
    def get_currrent_scene_name(self) -> str | None:
        for name, scene in self._scenes.items():
            if scene == self._current_scene:
                return name
        return None

    def register_overlay_scene(self, name: str, scene: Scene) -> None:
        self._overlay_scenes[name] = scene
        
    def change_scene(self, scene_name: str) -> None:
        if scene_name in self._scenes:
            Logger.info(f"Changing scene to '{scene_name}'")
            self._next_scene = scene_name
        else:
            raise ValueError(f"Scene '{scene_name}' not found")
        
    def overlay(self, overlay_name: str) -> None:

        if overlay_name == "clear":
            Logger.info("Removing current overlay")
            self._current_overlay = None
            return
        
        if overlay_name in self._overlay_scenes:
            Logger.info(f"Overlaying scene '{overlay_name}'")
            self._current_overlay = self._overlay_scenes[overlay_name]
            self._current_overlay.enter()
        else:
            raise ValueError(f"Overlay scene '{overlay_name}' not found")
            
    def update(self, dt: float) -> None:
        # Handle scene transition
        if self._next_scene is not None:
            self._perform_scene_switch()

        # Update current overlay
        if self._current_overlay:
            self._current_overlay.update(dt)
        # Update current scene only if no overlay is active
        elif self._current_scene:
            self._current_scene.update(dt)
            
    def draw(self, screen: pg.Surface) -> None:
        if self._current_scene:
            self._current_scene.draw(screen)
        if self._current_overlay:
            self._current_overlay.draw(screen)
            
    def _perform_scene_switch(self) -> None:
        if self._next_scene is None:
            return
            
        # Exit current scene
        if self._current_scene:
            self._current_scene.exit()
        
        self._current_scene = self._scenes[self._next_scene]
        
        # Enter new scene
        if self._current_scene:
            # Special handling for game scene with save files
            if self._next_scene == "game":
                if self.using_save:
                    Logger.info(f"Loading save file '{self.using_save}'")
                    # Check if the save-specific enter method exists
                    enter_method_name = f"enter_{self.using_save}"
                    if hasattr(self._current_scene, enter_method_name):
                        Logger.info("Save file loaded successfully")
                        getattr(self._current_scene, enter_method_name)()
                    else:
                        Logger.warning(f"Save file '{self.using_save}' does not exist. entering autosave instead.")
                        self._current_scene.enter()
                    self.using_save = None
                else:
                    Logger.info(f"Entering {self._next_scene} scene")
                    self._current_scene.enter()
            else:
                Logger.info(f"Entering {self._next_scene} scene")
                self._current_scene.enter()
            
        # Clear the transition request
        self._next_scene = None