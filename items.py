from dataclasses import dataclass, field
from typing import Optional
from constants import (
    TILE_TORCH_PLACED, TILE_WOOD_FLOOR, TILE_WOOD_WALL, TILE_STONE_BRICK, TILE_CAMPFIRE,
    TILE_CRAFTING_TABLE, TILE_CHEST, TILE_FURNACE,
)

@dataclass
class ItemDef:
    item_id:     str
    name:        str
    max_stack:   int  = 64
    food_value:  int  = 0    # hunger restored
    water_value: int  = 0    # water/thirst restored
    hp_value:    int  = 0    # HP healed when used
    damage:      int  = 0
    chop_power:  int  = 0
    mine_power:  int  = 0
    hoe_power:   int  = 0    # if >0: tills farmland
    placeable:   bool = False
    place_tile:  int  = -1   # tile ID when placed
    description: str  = ""
    toxic:       bool = False  # if True, causes HP damage when eaten
    seed_type:   str  = ""    # if set: this is a seed for that crop type

ITEMS: dict[str, ItemDef] = {
    # ── Resources ────────────────────────────────────────────────────────────
    "wood":         ItemDef("wood",         "Drewno",           64, description="Podstawowy surowiec"),
    "stone":        ItemDef("stone",        "Kamień",           64, description="Twardy kamień"),
    "dirt":         ItemDef("dirt",         "Ziemia",           64, description="Zwykła ziemia"),
    # ── Consumables ──────────────────────────────────────────────────────────
    "torch":        ItemDef("torch",        "Pochodnia",        64,
                            placeable=True, place_tile=TILE_TORCH_PLACED,
                            description="Stawia światło"),
    "bread":        ItemDef("bread",        "Chleb",            10,
                            food_value=18, description="Pyszny chleb"),
    "apple":        ItemDef("apple",        "Jabłko",           10,
                            food_value=10, description="Świeże jabłko"),
    "fish":         ItemDef("fish",         "Ryba",             10,
                            food_value=14, description="Świeża ryba"),
    "water_flask":  ItemDef("water_flask",  "Manierka z wodą",   5,
                            food_value=4, water_value=40,
                            description="Ugasza pragnienie"),
    # ── Weapons ──────────────────────────────────────────────────────────────
    "wooden_sword": ItemDef("wooden_sword", "Drewniany miecz",   1,
                            damage=8,  description="Słaby, ale lepszy niż nic"),
    "stone_sword":  ItemDef("stone_sword",  "Kamienny miecz",    1,
                            damage=14, description="Solidna broń"),
    # ── Axes ─────────────────────────────────────────────────────────────────
    "wood_axe":     ItemDef("wood_axe",     "Drewniana siekiera",1,
                            damage=4, chop_power=1, description="Ścina drzewa (1 cios)"),
    "stone_axe":    ItemDef("stone_axe",    "Kamienna siekiera", 1,
                            damage=7, chop_power=2, description="Ścina szybciej (2 ciosy)"),
    # ── Pickaxes ─────────────────────────────────────────────────────────────
    "wood_pickaxe": ItemDef("wood_pickaxe", "Drewniany kilof",   1,
                            mine_power=1, description="Wydobywa kamień"),
    "stone_pickaxe":ItemDef("stone_pickaxe","Kamienny kilof",    1,
                            mine_power=2, description="Wydobywa szybciej"),
    # ── Ranged ───────────────────────────────────────────────────────────────
    "bow":          ItemDef("bow",          "Łuk",               1,
                            damage=12, description="Strzelaj strzałami"),
    "arrow":        ItemDef("arrow",        "Strzała",          64, description="Amunicja do łuku"),
    # ── Extra food / resources ───────────────────────────────────────────
    "berry":       ItemDef("berry",       "Jagody",          20,
                           food_value=8,  description="Słodkie leśne jagody"),
    "mushroom":    ItemDef("mushroom",    "Grzyb",           10,
                           food_value=14, description="Jadalny leśny grzyb"),
    "cooked_fish": ItemDef("cooked_fish", "Smażona ryba",    10,
                           food_value=25, description="Pyszna smażona ryba"),
    "coal":        ItemDef("coal",        "Węgiel",          64,
                           description="Czarne paliwo"),
    "iron_ore":    ItemDef("iron_ore",    "Ruda żelaza",     64,
                           description="Surowa ruda żelaza"),
    # ── Shovels ──────────────────────────────────────────────────────────
    "wood_shovel": ItemDef("wood_shovel", "Drewniana łopata", 1,
                           mine_power=1, description="Kopie ziemię i piasek"),
    "stone_shovel":ItemDef("stone_shovel","Kamienna łopata",  1,
                           mine_power=2, description="Kopie szybciej"),
    # ── Hoes ─────────────────────────────────────────────────────────────
    "wood_hoe":    ItemDef("wood_hoe",    "Drewniana motyka", 1,
                           hoe_power=1, description="PPM na trawę/ziemię – uprawia pole"),
    "stone_hoe":   ItemDef("stone_hoe",   "Kamienna motyka",  1,
                           hoe_power=2, description="PPM na trawę/ziemię – uprawia szybciej"),
    # ── Seeds ────────────────────────────────────────────────────────────
    "wheat_seed":   ItemDef("wheat_seed",   "Nasiono pszenicy",  20,
                            seed_type="wheat",   description="PPM na uprawionej ziemi – sadź"),
    "tomato_seed":  ItemDef("tomato_seed",  "Nasiono pomidora",  20,
                            seed_type="tomato",  description="PPM na uprawionej ziemi – sadź"),
    "cabbage_seed": ItemDef("cabbage_seed", "Nasiono kapusty",   20,
                            seed_type="cabbage", description="PPM na uprawionej ziemi – sadź"),
    "corn_seed":    ItemDef("corn_seed",    "Nasiono kukurydzy", 20,
                            seed_type="corn",    description="PPM na uprawionej ziemi – sadź"),
    # ── Crop harvests ────────────────────────────────────────────────────
    "wheat":   ItemDef("wheat",   "Pszenica",  20, description="Można piec chleb"),
    "tomato":  ItemDef("tomato",  "Pomidor",   10, food_value=12, description="Soczysty pomidor"),
    "cabbage": ItemDef("cabbage", "Kapusta",   10, food_value=10, description="Zielona kapusta"),
    "corn":    ItemDef("corn",    "Kukurydza", 10, food_value=15, description="Złota kukurydza"),
    # ── Smelting output ──────────────────────────────────────────────────
    "iron_ingot": ItemDef("iron_ingot", "Sztabka żelaza", 64,
                          description="Przetopiona ruda żelaza"),
    # ── Toxic mushroom ───────────────────────────────────────────────────
    "toxic_mushroom": ItemDef("toxic_mushroom", "Trujący grzyb", 10,
                              food_value=-20, toxic=True,
                              description="Trujące! Obniża głód i zadaje obrażenia"),
    # ── Craftable furniture ──────────────────────────────────────────────
    "crafting_table": ItemDef("crafting_table", "Stół roboczy",  5,
                              placeable=True, place_tile=TILE_CRAFTING_TABLE,
                              description="Postaw by używać (LPM)"),
    "chest_item":     ItemDef("chest_item",     "Skrzynia",      5,
                              placeable=True, place_tile=TILE_CHEST,
                              description="Skrzynia do przechowywania"),
    # ── Buildable blocks ─────────────────────────────────────────────────────
    "wood_floor":   ItemDef("wood_floor",   "Deski podłogowe",   64,
                            placeable=True, place_tile=TILE_WOOD_FLOOR,
                            description="Drewniana podłoga (PPM = połóż)"),
    "wood_wall":    ItemDef("wood_wall",    "Drewniana ściana",  64,
                            placeable=True, place_tile=TILE_WOOD_WALL,
                            description="Drewniana ściana (PPM = postaw)"),
    "stone_brick":  ItemDef("stone_brick",  "Kamienna cegła",    64,
                            placeable=True, place_tile=TILE_STONE_BRICK,
                            description="Murowana cegła (PPM = postaw)"),
    "campfire":     ItemDef("campfire",     "Ognisko",           10,
                            placeable=True, place_tile=TILE_CAMPFIRE,
                            description="Stawia ognisko (PPM = postaw)"),
    "furnace_item": ItemDef("furnace_item", "Piec",               5,
                            placeable=True, place_tile=TILE_FURNACE,
                            description="Postaw i LPM – wytapiaj rudy"),
    # ── Iron tools ───────────────────────────────────────────────────────────
    "iron_sword":   ItemDef("iron_sword",   "Żelazny miecz",    1,
                            damage=22, description="Mocna broń"),
    "iron_axe":     ItemDef("iron_axe",     "Żelazna siekiera", 1,
                            damage=10, chop_power=4, description="Tnie szybko"),
    "iron_pickaxe": ItemDef("iron_pickaxe", "Żelazny kilof",    1,
                            mine_power=4, description="Wydobywa błyskawicznie"),
    "iron_shovel":  ItemDef("iron_shovel",  "Żelazna łopata",   1,
                            mine_power=3, description="Kopie sprawnie"),
    "iron_hoe":     ItemDef("iron_hoe",     "Żelazna motyka",   1,
                            hoe_power=3, description="Uprawia natychmiastowo"),
    # ── Gold resources ────────────────────────────────────────────────────────
    "gold_ore":     ItemDef("gold_ore",     "Złota ruda",       64,
                            description="Rzadka ruda złota"),
    "gold_ingot":   ItemDef("gold_ingot",   "Złota sztabka",    64,
                            description="Przetopiona złota ruda"),
    # ── Gold weapons ──────────────────────────────────────────────────────────
    "golden_sword": ItemDef("golden_sword", "Złoty miecz",      1,
                            damage=30, description="Najlepsza broń na wyspie"),
    # ── More resources ────────────────────────────────────────────────────────
    "rope":         ItemDef("rope",         "Sznurek",          64,
                            description="Wytrzymały sznurek"),
    "bone":         ItemDef("bone",         "Kość",             64,
                            description="Kość ze zwierzęcia"),
    "leather":      ItemDef("leather",      "Skóra",            64,
                            description="Surowa skóra zwierzęca"),
    "raw_meat":     ItemDef("raw_meat",     "Surowe mięso",     10,
                            food_value=5, description="Surowe mięso – lepiej ugotować"),
    "cooked_meat":  ItemDef("cooked_meat",  "Pieczone mięso",   10,
                            food_value=30, description="Sycące pieczone mięso"),
    "wine":         ItemDef("wine",         "Wino",              5,
                            food_value=15, water_value=20, description="Ugasza pragnienie"),
    # ── Ranged – crossbow ─────────────────────────────────────────────────────
    "crossbow":     ItemDef("crossbow",     "Kusza",             1,
                            damage=20, description="Mocna broń dystansowa"),
    "bolt":         ItemDef("bolt",         "Bełt",             64,
                            description="Amunicja do kuszy"),
    # ── Healing items ─────────────────────────────────────────────────────────
    "bandage":      ItemDef("bandage",      "Bandaż",           10,
                            hp_value=20, description="Leczy 20 HP"),
    "herbal_medicine": ItemDef("herbal_medicine", "Mikstura ziołowa", 5,
                               hp_value=30, food_value=10,
                               description="Leczy 30 HP i trochę głodu"),
}

def get_item(item_id: str) -> Optional[ItemDef]:
    return ITEMS.get(item_id)

@dataclass
class ItemStack:
    item_id: str
    count:   int = 1

    @property
    def definition(self) -> Optional[ItemDef]:
        return get_item(self.item_id)

    @property
    def name(self) -> str:
        d = self.definition
        return d.name if d else self.item_id

    def add(self, amount: int) -> int:
        d   = self.definition
        cap = d.max_stack if d else 64
        space = cap - self.count
        added = min(space, amount)
        self.count += added
        return amount - added

    def split_half(self) -> "ItemStack":
        take = max(1, self.count // 2)
        self.count -= take
        return ItemStack(self.item_id, take)

    def to_dict(self) -> dict:
        return {"item_id": self.item_id, "count": self.count}

    @staticmethod
    def from_dict(data: dict) -> "ItemStack":
        return ItemStack(data["item_id"], data["count"])
