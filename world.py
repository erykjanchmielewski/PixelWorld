import pygame
import random
import math
from typing import Optional, Dict, Tuple, List

from constants import (
    TILE_SIZE, MAP_WIDTH, MAP_HEIGHT, ISLAND_RADIUS,
    TILE_GRASS, TILE_DIRT, TILE_STONE, TILE_WATER, TILE_SAND, TILE_SNOW,
    TILE_WOOD_FLOOR, TILE_STONE_WALL, TILE_WOOD_WALL, TILE_TREE, TILE_PATH,
    TILE_DEEP_WATER, TILE_CHEST, TILE_STUMP,
    TILE_CAMPFIRE, TILE_TORCH_PLACED,
    TILE_MINE_ENTRANCE, TILE_CRAFTING_TABLE,
    TILE_COAL_ORE, TILE_IRON_ORE, TILE_GOLD_ORE, TILE_APPLE_TREE,
    TILE_BERRY_BUSH, TILE_MUSHROOM_PATCH, TILE_GRAVESTONE,
    TILE_FARMLAND, TILE_CROP_WHEAT, TILE_CROP_TOMATO,
    TILE_CROP_CABBAGE, TILE_CROP_CORN, TILE_FURNACE,
    SOLID_TILES, WATER_TILES, TREE_MAX_HP, STONE_MAX_HP,
    COAL_ORE_MAX_HP, IRON_ORE_MAX_HP, GOLD_ORE_MAX_HP,
    MODE_SURVIVAL, MODE_CREATIVE, MODE_HARDCORE,
    CROP_GROW_TIME, SEED_TO_CROP, CROP_TO_HARVEST,
    SMELT_RECIPES, FURNACE_SMELT_TIME, FURNACE_FUEL_TIME,
)
from sprites import get_tile_sprite, get_crop_sprite, get_campfire_sprite
from items import ItemStack

# ── Furnace ───────────────────────────────────────────────────────────────────

class Furnace:
    def __init__(self, tx: int, ty: int):
        self.tx = tx
        self.ty = ty
        self.input_slot  = None   # ItemStack
        self.fuel_slot   = None   # ItemStack (coal)
        self.output_slot = None   # ItemStack
        self.progress    = 0.0    # 0..1 (smelt progress)
        self.fuel_time   = 0.0    # remaining fuel seconds

    @property
    def is_smelting(self) -> bool:
        return self.fuel_time > 0 and self.input_slot is not None

    def update(self, dt: float):
        if not self.input_slot:
            self.progress = 0.0
            return
        recipe_out = SMELT_RECIPES.get(self.input_slot.item_id)
        if not recipe_out:
            self.progress = 0.0
            return
        # Check output space
        if self.output_slot is not None:
            if self.output_slot.item_id != recipe_out:
                return
            from items import get_item as _gi
            d = _gi(recipe_out)
            if self.output_slot.count >= (d.max_stack if d else 64):
                return
        # Consume fuel if empty
        if self.fuel_time <= 0:
            if self.fuel_slot and self.fuel_slot.item_id == "coal":
                self.fuel_slot.count -= 1
                if self.fuel_slot.count <= 0:
                    self.fuel_slot = None
                self.fuel_time = FURNACE_FUEL_TIME
            else:
                self.progress = 0.0
                return
        # Advance smelt
        self.fuel_time -= dt
        self.progress  += dt / FURNACE_SMELT_TIME
        if self.progress >= 1.0:
            self.progress = 0.0
            self.input_slot.count -= 1
            if self.input_slot.count <= 0:
                self.input_slot = None
            from items import ItemStack as _IS
            if self.output_slot is None:
                self.output_slot = _IS(recipe_out, 1)
            else:
                self.output_slot.count += 1

    def to_dict(self) -> dict:
        return {
            "tx": self.tx, "ty": self.ty,
            "input":    self.input_slot.to_dict()  if self.input_slot  else None,
            "fuel":     self.fuel_slot.to_dict()   if self.fuel_slot   else None,
            "output":   self.output_slot.to_dict() if self.output_slot else None,
            "progress": self.progress,
            "fuel_time":self.fuel_time,
        }

    @staticmethod
    def from_dict(data: dict) -> "Furnace":
        from items import ItemStack as _IS
        f = Furnace(data["tx"], data["ty"])
        f.input_slot  = _IS.from_dict(data["input"])   if data.get("input")  else None
        f.fuel_slot   = _IS.from_dict(data["fuel"])    if data.get("fuel")   else None
        f.output_slot = _IS.from_dict(data["output"])  if data.get("output") else None
        f.progress    = data.get("progress", 0.0)
        f.fuel_time   = data.get("fuel_time", 0.0)
        return f

# ── Chest ─────────────────────────────────────────────────────────────────────

class Chest:
    SLOTS = 27

    def __init__(self, tx: int, ty: int):
        self.tx    = tx
        self.ty    = ty
        self.slots: List[Optional[ItemStack]] = [None] * self.SLOTS

    def add_item(self, item_id: str, count: int = 1):
        """Find empty slot or merge and place item."""
        remaining = count
        for i, slot in enumerate(self.slots):
            if slot and slot.item_id == item_id and remaining > 0:
                remaining = slot.add(remaining)
        for i, slot in enumerate(self.slots):
            if slot is None and remaining > 0:
                from items import get_item
                d = get_item(item_id)
                cap = d.max_stack if d else 64
                take = min(remaining, cap)
                self.slots[i] = ItemStack(item_id, take)
                remaining -= take

    def to_dict(self) -> dict:
        return {
            "tx": self.tx, "ty": self.ty,
            "slots": [s.to_dict() if s else None for s in self.slots],
        }

    @staticmethod
    def from_dict(data: dict) -> "Chest":
        c = Chest(data["tx"], data["ty"])
        for i, s in enumerate(data.get("slots", [])[:c.SLOTS]):
            c.slots[i] = ItemStack.from_dict(s) if s else None
        return c

# ── World ─────────────────────────────────────────────────────────────────────

class World:
    def __init__(self, name: str,
                 width: int = MAP_WIDTH, height: int = MAP_HEIGHT,
                 seed: int = 42):
        self.name   = name
        self.width  = width
        self.height = height
        self.seed   = seed
        self.tiles:        list[list[int]]               = [[TILE_GRASS] * width for _ in range(height)]
        self.chests:       Dict[Tuple[int,int], Chest]   = {}
        self.tree_hp:      Dict[Tuple[int,int], int]     = {}
        self.stone_hp:     Dict[Tuple[int,int], int]     = {}
        self.ore_hp:       Dict[Tuple[int,int], int]     = {}  # coal/iron ore HP
        self.placed_tiles: set[Tuple[int,int]]            = set()  # player-built blocks
        self.floor_tiles:  Dict[Tuple[int,int], int]     = {}      # tile under placed block
        self.game_mode:    str                            = MODE_SURVIVAL
        self.keep_items:   bool                           = True
        self.gravestones:  Dict[Tuple[int,int], list]    = {}  # gravestone pos -> item list
        self.crops:        Dict[Tuple[int,int], dict]    = {}  # (tx,ty) -> {ready,timer}
        self.furnaces:     Dict[Tuple[int,int], Furnace] = {}
        self._rng = random.Random(seed)

    # ── tile access ────────────────────────────────────────────────────────────

    def get_tile(self, tx: int, ty: int) -> int:
        if 0 <= tx < self.width and 0 <= ty < self.height:
            return self.tiles[ty][tx]
        return TILE_STONE_WALL

    def set_tile(self, tx: int, ty: int, tile_id: int):
        if 0 <= tx < self.width and 0 <= ty < self.height:
            self.tiles[ty][tx] = tile_id

    # ── chest access ───────────────────────────────────────────────────────────

    def get_chest(self, tx: int, ty: int) -> Optional[Chest]:
        return self.chests.get((tx, ty))

    def add_chest(self, chest: Chest):
        self.chests[(chest.tx, chest.ty)] = chest
        self.set_tile(chest.tx, chest.ty, TILE_CHEST)

    # ── chopping / mining ──────────────────────────────────────────────────────

    def chop_tree(self, tx: int, ty: int, power: int) -> int:
        """Hit a tree tile.  Returns wood dropped (0 if still standing)."""
        if self.get_tile(tx, ty) != TILE_TREE:
            return 0
        hp = self.tree_hp.get((tx, ty), TREE_MAX_HP)
        hp -= power
        if hp <= 0:
            self.tree_hp.pop((tx, ty), None)
            self.set_tile(tx, ty, TILE_STUMP)
            return self._rng.randint(2, 5)
        self.tree_hp[(tx, ty)] = hp
        return 0

    def get_tree_hp(self, tx: int, ty: int) -> int:
        return self.tree_hp.get((tx, ty), TREE_MAX_HP)

    def mine_stone(self, tx: int, ty: int, power: int) -> int:
        if self.get_tile(tx, ty) != TILE_STONE:
            return 0
        hp = self.stone_hp.get((tx, ty), STONE_MAX_HP)
        hp -= power
        if hp <= 0:
            self.stone_hp.pop((tx, ty), None)
            self.set_tile(tx, ty, TILE_DIRT)
            return self._rng.randint(2, 4)
        self.stone_hp[(tx, ty)] = hp
        return 0

    def get_stone_hp(self, tx: int, ty: int) -> int:
        return self.stone_hp.get((tx, ty), STONE_MAX_HP)

    def mine_ore(self, tx: int, ty: int, power: int) -> tuple:
        """Mine coal, iron, or gold ore. Returns (item_id, count) or ('', 0) if still intact."""
        tile = self.get_tile(tx, ty)
        if tile == TILE_COAL_ORE:
            max_hp = COAL_ORE_MAX_HP
            item_id = "coal"
        elif tile == TILE_IRON_ORE:
            max_hp = IRON_ORE_MAX_HP
            item_id = "iron_ore"
        elif tile == TILE_GOLD_ORE:
            max_hp = GOLD_ORE_MAX_HP
            item_id = "gold_ore"
        else:
            return ('', 0)
        hp = self.ore_hp.get((tx, ty), max_hp)
        hp -= power
        if hp <= 0:
            self.ore_hp.pop((tx, ty), None)
            self.set_tile(tx, ty, TILE_STONE)
            return (item_id, self._rng.randint(1, 3))
        self.ore_hp[(tx, ty)] = hp
        return ('', 0)

    def get_ore_hp(self, tx: int, ty: int) -> int:
        tile = self.get_tile(tx, ty)
        if tile == TILE_COAL_ORE:
            return self.ore_hp.get((tx, ty), COAL_ORE_MAX_HP)
        elif tile == TILE_IRON_ORE:
            return self.ore_hp.get((tx, ty), IRON_ORE_MAX_HP)
        elif tile == TILE_GOLD_ORE:
            return self.ore_hp.get((tx, ty), GOLD_ORE_MAX_HP)
        return 0

    def chop_apple_tree(self, tx: int, ty: int, power: int) -> dict:
        """Chop an apple tree. Returns dict with 'wood' and 'apple' counts."""
        if self.get_tile(tx, ty) != TILE_APPLE_TREE:
            return {}
        hp = self.tree_hp.get((tx, ty), TREE_MAX_HP)
        hp -= power
        if hp <= 0:
            self.tree_hp.pop((tx, ty), None)
            self.set_tile(tx, ty, TILE_STUMP)
            return {
                "wood":  self._rng.randint(1, 3),
                "apple": self._rng.randint(2, 4),
            }
        self.tree_hp[(tx, ty)] = hp
        return {}

    def harvest_bush(self, tx: int, ty: int) -> int:
        """Harvest berry bush. Returns berry count (0 if not a bush)."""
        if self.get_tile(tx, ty) != TILE_BERRY_BUSH:
            return 0
        count = self._rng.randint(1, 3)
        self.set_tile(tx, ty, TILE_GRASS)
        return count

    def harvest_mushroom_patch(self, tx: int, ty: int) -> tuple:
        """Harvest mushroom patch. Returns (item_id, count)."""
        if self.get_tile(tx, ty) != TILE_MUSHROOM_PATCH:
            return ('', 0)
        self.set_tile(tx, ty, TILE_GRASS)
        if self._rng.random() < 0.10:
            return ('toxic_mushroom', self._rng.randint(1, 2))
        return ('mushroom', self._rng.randint(1, 2))

    def spawn_gravestone(self, tx: int, ty: int, items: list):
        """Place a gravestone at (tx,ty) storing a list of ItemStack dicts."""
        self.gravestones[(tx, ty)] = [s.to_dict() if hasattr(s, 'to_dict') else s
                                       for s in items]
        self.set_tile(tx, ty, TILE_GRAVESTONE)

    # ── farming ────────────────────────────────────────────────────────────────

    def hoe_tile(self, tx: int, ty: int) -> bool:
        """Till grass or dirt → farmland. Returns True if changed."""
        t = self.get_tile(tx, ty)
        if t in (TILE_GRASS, TILE_DIRT):
            self.set_tile(tx, ty, TILE_FARMLAND)
            return True
        return False

    def plant_seed(self, tx: int, ty: int, seed_item_id: str) -> bool:
        """Plant a seed on farmland. Returns True on success."""
        if self.get_tile(tx, ty) != TILE_FARMLAND:
            return False
        if (tx, ty) in self.crops:
            return False
        crop_tile = SEED_TO_CROP.get(seed_item_id)
        if not crop_tile:
            return False
        self.set_tile(tx, ty, crop_tile)
        self.crops[(tx, ty)] = {"ready": False, "timer": 0.0}
        return True

    def harvest_crop(self, tx: int, ty: int) -> Optional[str]:
        """Harvest a ready crop. Returns item_id or None."""
        tile = self.get_tile(tx, ty)
        data = self.crops.get((tx, ty))
        if data is None or not data["ready"]:
            return None
        item_id = CROP_TO_HARVEST.get(tile)
        self.crops.pop((tx, ty), None)
        self.set_tile(tx, ty, TILE_FARMLAND)
        return item_id

    def update_crops(self, dt: float):
        for pos, data in self.crops.items():
            if not data["ready"]:
                data["timer"] += dt
                if data["timer"] >= CROP_GROW_TIME:
                    data["ready"] = True

    def update_furnaces(self, dt: float):
        for furnace in self.furnaces.values():
            furnace.update(dt)

    def get_furnace(self, tx: int, ty: int) -> Optional[Furnace]:
        return self.furnaces.get((tx, ty))

    def collect_gravestone(self, tx: int, ty: int) -> list:
        """Collect gravestone items, replace tile with grass. Returns list of ItemStack dicts."""
        if self.get_tile(tx, ty) != TILE_GRAVESTONE:
            return []
        items = self.gravestones.pop((tx, ty), [])
        self.set_tile(tx, ty, TILE_GRASS)
        return items

    # ── block placement / destruction ─────────────────────────────────────────

    def place_block(self, tx: int, ty: int, tile_id: int):
        self.floor_tiles[(tx, ty)] = self.tiles[ty][tx]
        self.set_tile(tx, ty, tile_id)
        self.placed_tiles.add((tx, ty))
        if tile_id == TILE_CHEST and (tx, ty) not in self.chests:
            self.chests[(tx, ty)] = Chest(tx, ty)
        if tile_id == TILE_FURNACE and (tx, ty) not in self.furnaces:
            self.furnaces[(tx, ty)] = Furnace(tx, ty)

    def destroy_placed(self, tx: int, ty: int) -> Optional[str]:
        """Returns item_id to give back, or None if not a player-placed tile."""
        if (tx, ty) not in self.placed_tiles:
            return None
        from constants import TILE_TO_ITEM
        tile_id  = self.tiles[ty][tx]
        item_id  = TILE_TO_ITEM.get(tile_id)
        original = self.floor_tiles.pop((tx, ty), TILE_GRASS)
        self.set_tile(tx, ty, original)
        self.placed_tiles.discard((tx, ty))
        if tile_id == TILE_CHEST:
            self.chests.pop((tx, ty), None)
        if tile_id == TILE_FURNACE:
            self.furnaces.pop((tx, ty), None)
        return item_id

    def is_near_water(self, px: float, py: float, radius: float = 1.8) -> bool:
        """True if any water tile is within radius tiles of pixel-position (px,py)."""
        from constants import WATER_TILES
        tx0 = int(px / TILE_SIZE)
        ty0 = int(py / TILE_SIZE)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                tx2 = tx0 + dx; ty2 = ty0 + dy
                if self.get_tile(tx2, ty2) in WATER_TILES:
                    dist = math.hypot(px/TILE_SIZE - (tx2+0.5),
                                      py/TILE_SIZE - (ty2+0.5))
                    if dist < radius:
                        return True
        return False

    # ── rendering ─────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float,
             screen_w: int, screen_h: int):
        start_tx = max(0, int(cam_x / TILE_SIZE) - 1)
        start_ty = max(0, int(cam_y / TILE_SIZE) - 1)
        end_tx   = min(self.width,  int((cam_x + screen_w) / TILE_SIZE) + 3)
        end_ty   = min(self.height, int((cam_y + screen_h) / TILE_SIZE) + 3)

        # Expand viewport for tree pass (trees are 80×80, overflow tile edges)
        tree_stx = max(0, start_tx - 3)
        tree_sty = max(0, start_ty - 3)
        tree_etx = min(self.width,  end_tx + 3)
        tree_ety = min(self.height, end_ty + 3)

        tree_queue: list[tuple] = []   # (tx, ty, sx, sy)

        # ── Pass 1: ground tiles ──────────────────────────────────────────────
        for ty in range(start_ty, end_ty):
            for tx in range(start_tx, end_tx):
                tile = self.tiles[ty][tx]
                sx   = tx * TILE_SIZE - int(cam_x)
                sy   = ty * TILE_SIZE - int(cam_y)

                if tile == TILE_TREE:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    # queued for pass 2
                elif tile == TILE_APPLE_TREE:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    # queued for pass 2 (handled same as tree)
                elif tile == TILE_STUMP:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_STUMP), (sx, sy))
                elif tile == TILE_CHEST:
                    floor = self.floor_tiles.get((tx, ty), TILE_WOOD_FLOOR)
                    surf.blit(get_tile_sprite(floor), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_CHEST), (sx, sy))
                elif tile == TILE_CRAFTING_TABLE:
                    floor = self.floor_tiles.get((tx, ty), TILE_GRASS)
                    surf.blit(get_tile_sprite(floor), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_CRAFTING_TABLE), (sx, sy))
                elif tile == TILE_CAMPFIRE:
                    floor = self.floor_tiles.get((tx, ty), TILE_GRASS)
                    surf.blit(get_tile_sprite(floor), (sx, sy))
                    surf.blit(get_campfire_sprite(), (sx, sy))
                elif tile == TILE_TORCH_PLACED:
                    floor = self.floor_tiles.get((tx, ty), TILE_GRASS)
                    surf.blit(get_tile_sprite(floor), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_TORCH_PLACED), (sx, sy))
                elif tile == TILE_BERRY_BUSH:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_BERRY_BUSH), (sx, sy))
                elif tile == TILE_MUSHROOM_PATCH:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_MUSHROOM_PATCH), (sx, sy))
                elif tile == TILE_GRAVESTONE:
                    surf.blit(get_tile_sprite(TILE_GRASS), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_GRAVESTONE), (sx, sy))
                elif tile == TILE_FARMLAND:
                    surf.blit(get_tile_sprite(TILE_FARMLAND), (sx, sy))
                elif tile in (TILE_CROP_WHEAT, TILE_CROP_TOMATO,
                              TILE_CROP_CABBAGE, TILE_CROP_CORN):
                    surf.blit(get_tile_sprite(TILE_FARMLAND), (sx, sy))
                    ready = self.crops.get((tx, ty), {}).get("ready", False)
                    surf.blit(get_crop_sprite(tile, ready), (sx, sy))
                elif tile == TILE_FURNACE:
                    floor = self.floor_tiles.get((tx, ty), TILE_GRASS)
                    surf.blit(get_tile_sprite(floor), (sx, sy))
                    surf.blit(get_tile_sprite(TILE_FURNACE), (sx, sy))
                elif tile == TILE_STONE and (tx, ty) in self.stone_hp:
                    surf.blit(get_tile_sprite(tile), (sx, sy))
                    ratio = self.stone_hp[(tx, ty)] / STONE_MAX_HP
                    self._draw_damage_overlay(surf, sx, sy, ratio, (40, 40, 40))
                elif tile == TILE_COAL_ORE and (tx, ty) in self.ore_hp:
                    surf.blit(get_tile_sprite(tile), (sx, sy))
                    ratio = self.ore_hp[(tx, ty)] / COAL_ORE_MAX_HP
                    self._draw_damage_overlay(surf, sx, sy, ratio, (30, 30, 30))
                elif tile == TILE_IRON_ORE and (tx, ty) in self.ore_hp:
                    surf.blit(get_tile_sprite(tile), (sx, sy))
                    ratio = self.ore_hp[(tx, ty)] / IRON_ORE_MAX_HP
                    self._draw_damage_overlay(surf, sx, sy, ratio, (50, 30, 10))
                elif tile == TILE_GOLD_ORE and (tx, ty) in self.ore_hp:
                    surf.blit(get_tile_sprite(tile), (sx, sy))
                    ratio = self.ore_hp[(tx, ty)] / GOLD_ORE_MAX_HP
                    self._draw_damage_overlay(surf, sx, sy, ratio, (100, 80, 10))
                else:
                    surf.blit(get_tile_sprite(tile), (sx, sy))

        # ── Pass 2: trees on top of everything ────────────────────────────────
        for ty in range(tree_sty, tree_ety):
            for tx in range(tree_stx, tree_etx):
                tile2 = self.tiles[ty][tx]
                if tile2 not in (TILE_TREE, TILE_APPLE_TREE):
                    continue
                sx = tx * TILE_SIZE - int(cam_x)
                sy = ty * TILE_SIZE - int(cam_y)
                sp = get_tile_sprite(tile2)
                ox = (TILE_SIZE - sp.get_width())  // 2
                oy = (TILE_SIZE - sp.get_height()) // 2
                surf.blit(sp, (sx + ox, sy + oy))
                if (tx, ty) in self.tree_hp:
                    ratio = self.tree_hp[(tx, ty)] / TREE_MAX_HP
                    self._draw_damage_overlay(surf, sx, sy, ratio, (80, 40, 10))

    def _draw_damage_overlay(self, surf, sx, sy, hp_ratio, color):
        """Draw crack/damage cue on a tile based on remaining HP ratio."""
        alpha = int((1 - hp_ratio) * 160)
        ov = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        ov.fill((*color, alpha))
        surf.blit(ov, (sx, sy))
        # draw cracks
        if hp_ratio < 0.8:
            pygame.draw.line(surf, (*color, 220),
                             (sx+4, sy+4), (sx+14, sy+16), 1)
        if hp_ratio < 0.5:
            pygame.draw.line(surf, (*color, 220),
                             (sx+18, sy+6), (sx+28, sy+22), 1)
        if hp_ratio < 0.25:
            pygame.draw.line(surf, (*color, 220),
                             (sx+8, sy+20), (sx+24, sy+28), 1)

    # ── serialisation ─────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "name":         self.name,
            "width":        self.width,
            "height":       self.height,
            "seed":         self.seed,
            "game_mode":    self.game_mode,
            "keep_items":   self.keep_items,
            "tiles":        self.tiles,
            "chests":       {f"{k[0]},{k[1]}": v.to_dict()
                             for k, v in self.chests.items()},
            "tree_hp":      {f"{k[0]},{k[1]}": v
                             for k, v in self.tree_hp.items()},
            "stone_hp":     {f"{k[0]},{k[1]}": v
                             for k, v in self.stone_hp.items()},
            "ore_hp":       {f"{k[0]},{k[1]}": v
                             for k, v in self.ore_hp.items()},
            "placed_tiles": [[k[0], k[1]] for k in self.placed_tiles],
            "floor_tiles":  {f"{k[0]},{k[1]}": v for k, v in self.floor_tiles.items()},
            "gravestones":  {f"{k[0]},{k[1]}": v for k, v in self.gravestones.items()},
            "crops":        {f"{k[0]},{k[1]}": v for k, v in self.crops.items()},
            "furnaces":     {f"{k[0]},{k[1]}": v.to_dict()
                             for k, v in self.furnaces.items()},
        }

    @staticmethod
    def from_dict(data: dict) -> "World":
        w = World(data["name"], data["width"], data["height"], data.get("seed", 42))
        w.tiles      = data["tiles"]
        w.game_mode  = data.get("game_mode", MODE_SURVIVAL)
        w.keep_items = data.get("keep_items", True)
        for key, cd in data.get("chests", {}).items():
            tx, ty = map(int, key.split(","))
            w.chests[(tx, ty)] = Chest.from_dict(cd)
        for key, hp in data.get("tree_hp", {}).items():
            tx, ty = map(int, key.split(","))
            w.tree_hp[(tx, ty)] = hp
        for key, hp in data.get("stone_hp", {}).items():
            tx, ty = map(int, key.split(","))
            w.stone_hp[(tx, ty)] = hp
        for key, hp in data.get("ore_hp", {}).items():
            tx, ty = map(int, key.split(","))
            w.ore_hp[(tx, ty)] = hp
        for pos in data.get("placed_tiles", []):
            w.placed_tiles.add((int(pos[0]), int(pos[1])))
        for key, tile in data.get("floor_tiles", {}).items():
            tx, ty = map(int, key.split(","))
            w.floor_tiles[(tx, ty)] = tile
        for key, items in data.get("gravestones", {}).items():
            tx, ty = map(int, key.split(","))
            w.gravestones[(tx, ty)] = items
        for key, cd in data.get("crops", {}).items():
            tx, ty = map(int, key.split(","))
            w.crops[(tx, ty)] = cd
        for key, fd in data.get("furnaces", {}).items():
            tx, ty = map(int, key.split(","))
            w.furnaces[(tx, ty)] = Furnace.from_dict(fd)
        return w


# ── map generation ─────────────────────────────────────────────────────────────

def _noise2(x, y, seed):
    """Simple deterministic pseudo-noise in [0,1]."""
    n = x * 1619 + y * 31337 + seed * 1013904223
    n = (n >> 13) ^ n
    n = (n * (n * n * 15731 + 789221) + 1376312589) & 0x7FFFFFFF
    return n / 0x7FFFFFFF

def _fbm(x, y, seed, octaves=4, scale=20):
    v, amp, freq = 0.0, 1.0, 1.0
    for _ in range(octaves):
        v   += _noise2(int(x * freq / scale), int(y * freq / scale), seed) * amp
        amp  *= 0.5
        freq *= 2
    return v / (2.0 - 0.5**(octaves-1))


def _place_watchtower(world, cx, cy, rng):
    """Place a 5×5 stone watchtower with campfire inside."""
    W, H = world.width, world.height
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            x, y = cx + dx, cy + dy
            if not (2 <= x < W-2 and 2 <= y < H-2):
                continue
            t = world.get_tile(x, y)
            if t in {TILE_WATER, TILE_DEEP_WATER}:
                continue
            is_wall = (abs(dx) == 2 or abs(dy) == 2)
            if is_wall:
                # South door gap
                if dx == 0 and dy == 2:
                    world.set_tile(x, y, TILE_WOOD_FLOOR)
                else:
                    world.set_tile(x, y, TILE_STONE_WALL)
            else:
                world.set_tile(x, y, TILE_WOOD_FLOOR)
    # Campfire in center
    world.set_tile(cx, cy, TILE_CAMPFIRE)
    world.floor_tiles[(cx, cy)] = TILE_WOOD_FLOOR


def _place_cabin(world, cx, cy, rng):
    """Place a 7×5 wooden cabin with crafting table."""
    W, H = world.width, world.height
    for dy in range(-2, 3):
        for dx in range(-3, 4):
            x, y = cx + dx, cy + dy
            if not (2 <= x < W-2 and 2 <= y < H-2):
                continue
            t = world.get_tile(x, y)
            if t in {TILE_WATER, TILE_DEEP_WATER, TILE_STONE_WALL}:
                continue
            is_wall = (abs(dx) == 3 or abs(dy) == 2)
            if is_wall:
                # South door gap
                if dx == 0 and dy == 2:
                    world.set_tile(x, y, TILE_WOOD_FLOOR)
                else:
                    world.set_tile(x, y, TILE_WOOD_WALL)
            else:
                world.set_tile(x, y, TILE_WOOD_FLOOR)
    # Crafting table in upper-left interior
    ct_x, ct_y = cx - 1, cy - 1
    if 2 <= ct_x < W-2 and 2 <= ct_y < H-2:
        world.set_tile(ct_x, ct_y, TILE_CRAFTING_TABLE)
        world.floor_tiles[(ct_x, ct_y)] = TILE_WOOD_FLOOR


def _place_settlement(world, cx, cy, rng):
    """Place a walled wood-floor settlement around (cx,cy)."""
    W, H = world.width, world.height
    # Floor
    for y in range(cy-5, cy+6):
        for x in range(cx-7, cx+8):
            if 2 <= x < W-2 and 2 <= y < H-2:
                t = world.get_tile(x, y)
                if t not in {TILE_WATER, TILE_DEEP_WATER, TILE_STONE_WALL}:
                    world.set_tile(x, y, TILE_WOOD_FLOOR)
    # Walls
    for x in range(cx-7, cx+8):
        for yy in [cy-5, cy+5]:
            if world.get_tile(x, yy) == TILE_WOOD_FLOOR:
                world.set_tile(x, yy, TILE_STONE_WALL)
    for y in range(cy-5, cy+6):
        for xx in [cx-7, cx+7]:
            if world.get_tile(xx, y) == TILE_WOOD_FLOOR:
                world.set_tile(xx, y, TILE_STONE_WALL)
    # Doorways N/S/E/W
    for yy in range(cy-1, cy+2):
        if 2 <= cx-7 < W-2: world.set_tile(cx-7, yy, TILE_WOOD_FLOOR)
        if 2 <= cx+7 < W-2: world.set_tile(cx+7, yy, TILE_WOOD_FLOOR)
    for xx in range(cx-1, cx+2):
        if 2 <= cy-5 < H-2: world.set_tile(xx, cy-5, TILE_WOOD_FLOOR)
        if 2 <= cy+5 < H-2: world.set_tile(xx, cy+5, TILE_WOOD_FLOOR)


def generate_world(seed: int | None = None, game_mode: str = MODE_SURVIVAL, keep_items: bool = True) -> World:  # noqa: C901
    """Generate a circular island with varied biomes and non-overlapping structures."""
    import random as _rnd
    if seed is None:
        seed = _rnd.randint(1, 999_999)

    W, H = MAP_WIDTH, MAP_HEIGHT
    R    = ISLAND_RADIUS
    cx   = W // 2
    cy   = H // 2

    world = World(f"Wyspa_{seed}", W, H, seed=seed)
    world.game_mode  = game_mode
    world.keep_items = keep_items
    rng   = world._rng

    R2_ocean = (R + 15) ** 2
    R2_water = (R + 6)  ** 2
    R2_sand  = R ** 2
    R2_inner = (R - 10) ** 2

    # ── 1. Terrain ────────────────────────────────────────────────────────────
    for y in range(H):
        for x in range(W):
            dx2 = x - cx; dy2 = y - cy
            d2  = dx2*dx2 + dy2*dy2
            if d2 >= R2_ocean:
                world.tiles[y][x] = TILE_DEEP_WATER
            elif d2 >= R2_water:
                world.tiles[y][x] = TILE_WATER
            elif d2 >= R2_sand:
                world.tiles[y][x] = TILE_SAND
            elif d2 >= R2_inner:
                world.tiles[y][x] = TILE_SAND if _noise2(x, y, seed) > 0.4 else TILE_GRASS
            else:
                v  = _fbm(x, y, seed,        scale=42)
                vm = _fbm(x, y, seed + 7777, scale=18)
                ev = v * 0.65 + vm * 0.35
                if ev > 0.77:
                    world.tiles[y][x] = TILE_STONE
                elif ev > 0.67:
                    world.tiles[y][x] = TILE_DIRT
                else:
                    world.tiles[y][x] = TILE_GRASS

    # ── 2. Mountain ridges (extra stone veins) ────────────────────────────────
    for _ in range(rng.randint(4, 7)):
        ra    = rng.uniform(0, 2 * math.pi)
        rdist = rng.uniform(R * 0.2, R * 0.65)
        rx2   = int(cx + math.cos(ra) * rdist)
        ry2   = int(cy + math.sin(ra) * rdist)
        ra2   = rng.uniform(0, 2 * math.pi)
        w2    = rng.randint(1, 3)
        for _ in range(rng.randint(12, 30)):
            rx2 = max(3, min(W-3, rx2 + int(math.cos(ra2)*1.5)))
            ry2 = max(3, min(H-3, ry2 + int(math.sin(ra2)*1.5)))
            ra2 += rng.uniform(-0.35, 0.35)
            for dy3 in range(-w2, w2+1):
                for dx3 in range(-w2, w2+1):
                    nx3 = rx2+dx3; ny3 = ry2+dy3
                    if 2 <= nx3 < W-2 and 2 <= ny3 < H-2:
                        if world.tiles[ny3][nx3] in {TILE_GRASS, TILE_DIRT}:
                            world.tiles[ny3][nx3] = TILE_STONE

    # ── 3. Desert biome ───────────────────────────────────────────────────────
    desert_angle = rng.uniform(0, 2 * math.pi)
    desert_dist  = rng.uniform(R * 0.45, R * 0.65)
    dcx = int(cx + math.cos(desert_angle) * desert_dist)
    dcy = int(cy + math.sin(desert_angle) * desert_dist)
    desert_r2 = rng.randint(28, 42) ** 2
    for y in range(max(0, dcy-50), min(H, dcy+50)):
        for x in range(max(0, dcx-50), min(W, dcx+50)):
            if (x-dcx)**2 + (y-dcy)**2 < desert_r2:
                if world.tiles[y][x] == TILE_GRASS:
                    world.tiles[y][x] = TILE_SAND

    # ── 4. Swamp biome (opposite side from desert) ────────────────────────────
    swamp_angle = desert_angle + math.pi + rng.uniform(-0.7, 0.7)
    swamp_dist  = rng.uniform(R * 0.35, R * 0.58)
    swx = int(cx + math.cos(swamp_angle) * swamp_dist)
    swy = int(cy + math.sin(swamp_angle) * swamp_dist)
    swamp_r2 = rng.randint(20, 32) ** 2
    for y in range(max(0, swy-40), min(H, swy+40)):
        for x in range(max(0, swx-40), min(W, swx+40)):
            if (x-swx)**2 + (y-swy)**2 < swamp_r2:
                if world.tiles[y][x] == TILE_GRASS:
                    sv = _noise2(x, y, seed + 333)
                    world.tiles[y][x] = TILE_WATER if sv > 0.70 else TILE_DIRT

    # ── 4b. Snow / Tundra biome ───────────────────────────────────────────────
    snow_angle = desert_angle + math.pi * 1.5 + rng.uniform(-0.6, 0.6)
    snow_dist  = rng.uniform(R * 0.38, R * 0.62)
    snx = int(cx + math.cos(snow_angle) * snow_dist)
    sny = int(cy + math.sin(snow_angle) * snow_dist)
    snow_r2 = rng.randint(25, 42) ** 2
    for y in range(max(0, sny-55), min(H, sny+55)):
        for x in range(max(0, snx-55), min(W, snx+55)):
            if (x-snx)**2 + (y-sny)**2 < snow_r2:
                if world.tiles[y][x] in {TILE_GRASS, TILE_DIRT}:
                    world.tiles[y][x] = TILE_SNOW

    # ── 5. Lakes ──────────────────────────────────────────────────────────────
    for _ in range(rng.randint(6, 10)):
        la = rng.uniform(0, 2 * math.pi)
        ld = rng.uniform(0, R * 0.72)
        lx = int(cx + math.cos(la) * ld)
        ly = int(cy + math.sin(la) * ld)
        rx = rng.randint(5, 12); ry = rng.randint(4, 9)
        for y in range(max(0, ly-ry-3), min(H, ly+ry+3)):
            for x in range(max(0, lx-rx-3), min(W, lx+rx+3)):
                d2 = (x-lx)**2/rx**2 + (y-ly)**2/ry**2
                if d2 < 0.55:
                    world.tiles[y][x] = TILE_DEEP_WATER
                elif d2 < 0.85:
                    world.tiles[y][x] = TILE_WATER
                elif d2 < 1.3 and world.tiles[y][x] == TILE_GRASS:
                    world.tiles[y][x] = TILE_SAND

    # ── 6. Rivers ─────────────────────────────────────────────────────────────
    for _ in range(rng.randint(2, 4)):
        ra  = rng.uniform(0, 2 * math.pi)
        rd  = rng.uniform(R * 0.1, R * 0.4)
        rx2 = int(cx + math.cos(ra) * rd)
        ry2 = int(cy + math.sin(ra) * rd)
        ra2 = ra + rng.uniform(-0.8, 0.8)
        for _ in range(rng.randint(25, 55)):
            rx2 = max(3, min(W-3, rx2 + int(math.cos(ra2)*1.5)))
            ry2 = max(3, min(H-3, ry2 + int(math.sin(ra2)*1.5)))
            ra2 += rng.uniform(-0.2, 0.2)
            if world.tiles[ry2][rx2] not in {TILE_DEEP_WATER, TILE_WATER, TILE_STONE_WALL}:
                world.tiles[ry2][rx2] = TILE_WATER
                for ddy in [-1, 1]:
                    if world.tiles[ry2+ddy][rx2] == TILE_GRASS:
                        world.tiles[ry2+ddy][rx2] = TILE_SAND

    # ── 7. Pre-plan structure positions (BEFORE lakes/rivers) ────────────────
    struct_zones: list[tuple[int, int, int]] = []   # (cx, cy, radius)

    def _zone_ok(sx: int, sy: int, min_sep: int = 35) -> bool:
        return all(math.hypot(sx - oz[0], sy - oz[1]) >= min_sep
                   for oz in struct_zones)

    def _on_land(tx3: int, ty3: int) -> bool:
        return (5 <= tx3 < W-5 and 5 <= ty3 < H-5 and
                world.tiles[ty3][tx3] not in {TILE_WATER, TILE_DEEP_WATER, TILE_SAND})

    # Spawn is always at center
    struct_zones.append((cx, cy, 12))

    # Pre-plan second settlement
    s2x, s2y = cx + 50, cy
    for _ in range(60):
        a2 = rng.uniform(0, 2*math.pi); d2 = rng.uniform(R*0.35, R*0.58)
        tx3, ty3 = int(cx+math.cos(a2)*d2), int(cy+math.sin(a2)*d2)
        if _on_land(tx3, ty3) and _zone_ok(tx3, ty3, 40):
            s2x, s2y = tx3, ty3
            break
    struct_zones.append((s2x, s2y, 12))

    # Pre-plan optional third settlement
    s3x = s3y = None
    for _ in range(40):
        a3 = rng.uniform(0, 2*math.pi); d3 = rng.uniform(R*0.45, R*0.68)
        tx3, ty3 = int(cx+math.cos(a3)*d3), int(cy+math.sin(a3)*d3)
        if _on_land(tx3, ty3) and _zone_ok(tx3, ty3, 45):
            s3x, s3y = tx3, ty3
            struct_zones.append((s3x, s3y, 12))
            break

    # Pre-plan ruins
    ruin_positions: list[tuple[int, int]] = []
    num_ruins = rng.randint(5, 8); attempts = 0
    while len(ruin_positions) < num_ruins and attempts < 80:
        attempts += 1
        ra = rng.uniform(0, 2*math.pi); rdist = rng.uniform(R*0.25, R*0.72)
        rrx, rry = int(cx+math.cos(ra)*rdist), int(cy+math.sin(ra)*rdist)
        if not _on_land(rrx, rry): continue
        if not _zone_ok(rrx, rry, 28): continue
        ruin_positions.append((rrx, rry))
        struct_zones.append((rrx, rry, 10))

    # Pre-plan watchtowers
    watchtower_positions: list[tuple[int, int]] = []
    num_towers = rng.randint(3, 5); attempts = 0
    while len(watchtower_positions) < num_towers and attempts < 80:
        attempts += 1
        ta = rng.uniform(0, 2*math.pi); td = rng.uniform(R*0.28, R*0.78)
        ttx, tty = int(cx+math.cos(ta)*td), int(cy+math.sin(ta)*td)
        if not _on_land(ttx, tty): continue
        if not _zone_ok(ttx, tty, 22): continue
        watchtower_positions.append((ttx, tty))
        struct_zones.append((ttx, tty, 8))

    # Pre-plan cabins
    cabin_positions: list[tuple[int, int]] = []
    num_cabins = rng.randint(3, 5); attempts = 0
    while len(cabin_positions) < num_cabins and attempts < 80:
        attempts += 1
        ca = rng.uniform(0, 2*math.pi); cd = rng.uniform(R*0.18, R*0.72)
        ccx, ccy = int(cx+math.cos(ca)*cd), int(cy+math.sin(ca)*cd)
        if not _on_land(ccx, ccy): continue
        if not _zone_ok(ccx, ccy, 20): continue
        cabin_positions.append((ccx, ccy))
        struct_zones.append((ccx, ccy, 7))

    # ── 8. Lakes (avoid structure zones) ─────────────────────────────────────
    for _ in range(rng.randint(6, 10)):
        la = rng.uniform(0, 2*math.pi); ld = rng.uniform(0, R*0.72)
        lx = int(cx+math.cos(la)*ld); ly = int(cy+math.sin(la)*ld)
        rx = rng.randint(5, 12); ry = rng.randint(4, 9)
        # Skip if lake centre is inside a structure zone
        if any(math.hypot(lx-oz[0], ly-oz[1]) < oz[2]+max(rx,ry)+4
               for oz in struct_zones):
            continue
        for y in range(max(0,ly-ry-3), min(H,ly+ry+3)):
            for x in range(max(0,lx-rx-3), min(W,lx+rx+3)):
                d2 = (x-lx)**2/rx**2+(y-ly)**2/ry**2
                if d2 < 0.55:
                    world.tiles[y][x] = TILE_DEEP_WATER
                elif d2 < 0.85:
                    world.tiles[y][x] = TILE_WATER
                elif d2 < 1.3 and world.tiles[y][x] == TILE_GRASS:
                    world.tiles[y][x] = TILE_SAND

    # ── 9. Rivers (avoid structure zones) ────────────────────────────────────
    for _ in range(rng.randint(2, 4)):
        ra  = rng.uniform(0, 2*math.pi); rd = rng.uniform(R*0.1, R*0.4)
        rx2 = int(cx+math.cos(ra)*rd); ry2 = int(cy+math.sin(ra)*rd)
        ra2 = ra + rng.uniform(-0.8, 0.8)
        for _ in range(rng.randint(25, 55)):
            rx2 = max(3, min(W-3, rx2+int(math.cos(ra2)*1.5)))
            ry2 = max(3, min(H-3, ry2+int(math.sin(ra2)*1.5)))
            ra2 += rng.uniform(-0.2, 0.2)
            # Stop river if it enters a structure zone
            if any(math.hypot(rx2-oz[0], ry2-oz[1]) < oz[2]+3
                   for oz in struct_zones):
                break
            if world.tiles[ry2][rx2] not in {TILE_DEEP_WATER, TILE_WATER, TILE_STONE_WALL}:
                world.tiles[ry2][rx2] = TILE_WATER
                for ddy in [-1, 1]:
                    if world.tiles[ry2+ddy][rx2] == TILE_GRASS:
                        world.tiles[ry2+ddy][rx2] = TILE_SAND

    # ── 10. Build ruins ───────────────────────────────────────────────────────
    for rrx, rry in ruin_positions:
        rw2 = rng.randint(8, 14); rh2 = rng.randint(7, 12)
        for y in range(rry-rh2//2, rry+rh2//2+1):
            for x in range(rrx-rw2//2, rrx+rw2//2+1):
                if 2<=x<W-2 and 2<=y<H-2:
                    if world.tiles[y][x] not in {TILE_WATER, TILE_DEEP_WATER}:
                        is_wall = (x==rrx-rw2//2 or x==rrx+rw2//2
                                   or y==rry-rh2//2 or y==rry+rh2//2)
                        world.tiles[y][x] = TILE_STONE_WALL if is_wall else TILE_STONE
        for ey in range(rry+rh2//2-1, rry+rh2//2+1):
            world.set_tile(rrx, ey, TILE_STONE)

    # ── 10b. Build watchtowers ────────────────────────────────────────────────
    for ttx, tty in watchtower_positions:
        _place_watchtower(world, ttx, tty, rng)

    # ── 10c. Build cabins ─────────────────────────────────────────────────────
    for ccx, ccy in cabin_positions:
        _place_cabin(world, ccx, ccy, rng)

    # ── 11. Forests ───────────────────────────────────────────────────────────
    tree_positions: set[tuple] = set()
    for _ in range(rng.randint(900, 1200)):
        ta    = rng.uniform(0, 2*math.pi); tdist = rng.uniform(0, R*0.88)
        tx2   = int(cx+math.cos(ta)*tdist); ty2 = int(cy+math.sin(ta)*tdist)
        if not (0<=tx2<W and 0<=ty2<H): continue
        if world.tiles[ty2][tx2] != TILE_GRASS: continue
        if _fbm(tx2, ty2, seed+999, scale=28) < 0.4: continue
        if (tx2-dcx)**2+(ty2-dcy)**2 < desert_r2*0.6: continue
        if (tx2-swx)**2+(ty2-swy)**2 < swamp_r2*0.4: continue
        if any(math.hypot(tx2-oz[0], ty2-oz[1]) < oz[2]+3 for oz in struct_zones): continue
        if any(abs(tx2-px2)<3 and abs(ty2-py2)<3 for px2,py2 in tree_positions): continue
        # 25% chance to become an apple tree
        if rng.random() < 0.25:
            world.tiles[ty2][tx2] = TILE_APPLE_TREE
        else:
            world.tiles[ty2][tx2] = TILE_TREE
        tree_positions.add((tx2, ty2))

    # ── 11b. Berry bushes and mushroom patches ────────────────────────────────
    for _ in range(rng.randint(80, 150)):
        ba = rng.uniform(0, 2*math.pi); bd = rng.uniform(0, R*0.85)
        bx2 = int(cx+math.cos(ba)*bd); by2 = int(cy+math.sin(ba)*bd)
        if not (2<=bx2<W-2 and 2<=by2<H-2): continue
        if world.tiles[by2][bx2] != TILE_GRASS: continue
        if any(math.hypot(bx2-oz[0], by2-oz[1]) < oz[2]+2 for oz in struct_zones): continue
        world.tiles[by2][bx2] = TILE_BERRY_BUSH

    for _ in range(rng.randint(50, 100)):
        ma2 = rng.uniform(0, 2*math.pi); md2 = rng.uniform(0, R*0.85)
        mx4 = int(cx+math.cos(ma2)*md2); my4 = int(cy+math.sin(ma2)*md2)
        if not (2<=mx4<W-2 and 2<=my4<H-2): continue
        if world.tiles[my4][mx4] != TILE_GRASS: continue
        if any(math.hypot(mx4-oz[0], my4-oz[1]) < oz[2]+2 for oz in struct_zones): continue
        world.tiles[my4][mx4] = TILE_MUSHROOM_PATCH

    # ── 12. Build settlements ─────────────────────────────────────────────────
    _place_settlement(world, cx, cy, rng)
    _place_settlement(world, s2x, s2y, rng)
    if s3x is not None:
        _place_settlement(world, s3x, s3y, rng)

    # ── 13. Mine entrances ────────────────────────────────────────────────────
    mines = 0; mine_attempts = 0
    mine_positions: list[tuple] = []
    while mines < rng.randint(3, 5) and mine_attempts < 50:
        mine_attempts += 1
        ma    = rng.uniform(0, 2*math.pi); mdist = rng.uniform(R*0.22, R*0.75)
        mx3   = int(cx+math.cos(ma)*mdist); my3 = int(cy+math.sin(ma)*mdist)
        if not (5<=mx3<W-5 and 5<=my3<H-5): continue
        if world.tiles[my3][mx3] not in {TILE_STONE, TILE_DIRT, TILE_GRASS}: continue
        if not _zone_ok(mx3, my3, 18): continue
        world.tiles[my3][mx3] = TILE_MINE_ENTRANCE
        # Surround with stone for realism
        for dy3, dx3 in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
            nx3, ny3 = mx3+dx3, my3+dy3
            if 2<=nx3<W-2 and 2<=ny3<H-2:
                if world.tiles[ny3][nx3] in {TILE_GRASS, TILE_DIRT}:
                    world.tiles[ny3][nx3] = TILE_STONE
        struct_zones.append((mx3, my3, 5))
        mine_positions.append((mx3, my3))
        mines += 1

    # Scatter coal and iron ore tiles near each mine entrance
    for mx3, my3 in mine_positions:
        placed_ore = 0
        # First try to place on existing stone tiles (distance 1-8)
        for _ in range(40):
            oa = rng.uniform(0, 2*math.pi)
            od = rng.uniform(1, 8)
            ox2 = int(mx3 + math.cos(oa)*od)
            oy2 = int(my3 + math.sin(oa)*od)
            if 2<=ox2<W-2 and 2<=oy2<H-2:
                t = world.tiles[oy2][ox2]
                if t == TILE_STONE:
                    r2 = rng.random()
                    if r2 < 0.12:
                        ore_type = TILE_GOLD_ORE
                    elif r2 < 0.68:
                        ore_type = TILE_COAL_ORE
                    else:
                        ore_type = TILE_IRON_ORE
                    world.tiles[oy2][ox2] = ore_type
                    placed_ore += 1
                    if placed_ore >= rng.randint(4, 8):
                        break
        # If not enough stone nearby, place stone+ore in adjacent area
        if placed_ore < 2:
            for dy3 in range(-3, 4):
                for dx3 in range(-3, 4):
                    if abs(dx3) + abs(dy3) >= 2:
                        nx3, ny3 = mx3+dx3, my3+dy3
                        if 2<=nx3<W-2 and 2<=ny3<H-2:
                            if world.tiles[ny3][nx3] in {TILE_GRASS, TILE_DIRT}:
                                if rng.random() < 0.45:
                                    r2 = rng.random()
                                    if r2 < 0.10:
                                        ore_type = TILE_GOLD_ORE
                                    elif r2 < 0.65:
                                        ore_type = TILE_COAL_ORE
                                    else:
                                        ore_type = TILE_IRON_ORE
                                    world.tiles[ny3][nx3] = ore_type

    # ── 14. Paths ─────────────────────────────────────────────────────────────
    def _path(ax, ay, bx, by):
        sx4 = 1 if bx > ax else -1; sy4 = 1 if by > ay else -1
        px4, py4 = ax, ay
        while px4 != bx:
            t = world.get_tile(px4, py4)
            if t not in SOLID_TILES and t not in {TILE_WATER, TILE_DEEP_WATER, TILE_SAND}:
                world.tiles[py4][px4] = TILE_PATH
            px4 += sx4
        while py4 != by:
            t = world.get_tile(px4, py4)
            if t not in SOLID_TILES and t not in {TILE_WATER, TILE_DEEP_WATER, TILE_SAND}:
                world.tiles[py4][px4] = TILE_PATH
            py4 += sy4

    _path(cx, cy, s2x, s2y)
    if s3x is not None:
        _path(cx, cy, s3x, s3y)
    for ddx, ddy in [(1,0),(-1,0),(0,1),(0,-1)]:
        px4, py4 = cx, cy
        for _ in range(R - 15):
            px4 += ddx; py4 += ddy
            t = world.get_tile(px4, py4)
            if t in {TILE_WATER, TILE_DEEP_WATER, TILE_SAND}:
                break
            if t not in SOLID_TILES:
                world.tiles[py4][px4] = TILE_PATH

    # ── 15. Chests ────────────────────────────────────────────────────────────
    from loot_tables import fill_chest

    spawn_chests = [
        (cx-4, cy-1, "starter"),
        (cx+4, cy-1, "resources"),
        (s2x-3, s2y, "forest"),
        (s2x+3, s2y, "resources"),
    ]
    scatter_tbls = ["forest","lakeside","rocky","rare","resources",
                    "forest","lakeside","rocky","swamp","forest","rare"]
    scatter = []
    for tbl in scatter_tbls:
        ca  = rng.uniform(0, 2 * math.pi)
        cd  = rng.uniform(R * 0.1, R * 0.82)
        sx5 = int(cx + math.cos(ca) * cd)
        sy5 = int(cy + math.sin(ca) * cd)
        scatter.append((sx5, sy5, tbl))
    ruin_chests    = [(rrx, rry, "rocky") for rrx, rry in ruin_positions]
    tower_chests   = [(ttx-1, tty-1, "dungeon") for ttx, tty in watchtower_positions]
    cabin_chests   = [(ccx+1, ccy-1, "forest") for ccx, ccy in cabin_positions]

    for ctx, cty, table in spawn_chests + scatter + ruin_chests + tower_chests + cabin_chests:
        if not (3 <= ctx < W-3 and 3 <= cty < H-3):
            continue
        t = world.get_tile(ctx, cty)
        if t in {TILE_WATER, TILE_DEEP_WATER, TILE_SAND, TILE_STONE_WALL,
                 TILE_TREE, TILE_CHEST}:
            continue
        c = Chest(ctx, cty)
        fill_chest(c, table, rng)
        world.add_chest(c)

    # ── 16. Clear spawn ───────────────────────────────────────────────────────
    for y in range(cy-3, cy+4):
        for x in range(cx-5, cx+6):
            if world.tiles[y][x] in SOLID_TILES - {TILE_STONE_WALL}:
                world.tiles[y][x] = TILE_WOOD_FLOOR

    return world


# Keep backward-compatible alias used by existing save/load references
def generate_test_map() -> World:
    return generate_world()
