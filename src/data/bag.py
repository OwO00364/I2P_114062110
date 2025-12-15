import pygame as pg
import json
from src.utils import GameSettings
from src.utils.definition import Monster, Item, Item_dicts


class Bag:
    _monsters_data: list[Monster]
    _items_data: list[Item]

    def __init__(self, monsters_data: list[Monster] | None = None, items_data: list[Item] | None = None):
        self._monsters_data = monsters_data if monsters_data else []
        self._items_data = items_data if items_data else []

    def add_monster(self, monster: Monster) -> None:
        self._monsters_data.append(monster)

    def add_item(self, item: Item, count: int = 1) -> None:
        for existing_item in self._items_data:
            if existing_item["name"] == item["name"]:
                existing_item["count"] += count
                return
        self._items_data.append(item)
        self._items_data[-1]["count"] = count

    def add_item_by_name(self, item_name: str, count: int = 1) -> None:
        item = self.get_item_by_name(item_name)
        if item:
            item["count"] += count
        else:
            new_item = {"name": item_name, "count": count}
            self._items_data.append(Item(name=item_name, count=count, sprite_path=Item_dicts[item_name]["sprite_path"], price=Item_dicts[item_name]["price"]))
    
    def get_item_by_name(self, item_name: str) -> Item | None:
        for item in self._items_data:
            if item["name"] == item_name:
                return item
        return None
    
    def use_item(self, name:str) -> None:
        for item in self._items_data:
            if name == item["name"]:
                if item["count"] > 0:
                    item["count"] -= 1
                    if item["count"] == 0:
                        self._items_data.remove(item)
                    print(f"Used 1 {name}.")
                    return
                else:
                    print(f"No {name} left to use.")
                    return
        else:
            print("Item not found in bag.")

    def update(self, dt: float):
        pass

    def draw(self, screen: pg.Surface):
        pass

    def to_dict(self) -> dict[str, object]:
        return {
            "monsters": list(self._monsters_data),
            "items": list(self._items_data)
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> "Bag":
        monsters = data.get("monsters") or []
        items = data.get("items") or []
        for item in items:
            item["sprite_path"] = Item_dicts[item["name"]]["sprite_path"]
            item["price"] = Item_dicts[item["name"]]["price"]
        bag = cls(monsters, items)
        return bag