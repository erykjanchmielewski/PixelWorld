import pygame

SCREEN_WIDTH  = 1280
SCREEN_HEIGHT = 720
TILE_SIZE     = 32
FPS           = 60
GAME_TITLE    = "PixelWorld"

ZOOM     = 2
RENDER_W = SCREEN_WIDTH  // ZOOM   # 640
RENDER_H = SCREEN_HEIGHT // ZOOM   # 360

# Game states
STATE_MENU         = "menu"
STATE_SETTINGS     = "settings"
STATE_WORLD_SELECT = "world_select"
STATE_GAME         = "game"
STATE_PAUSE        = "pause"

# ── Tile IDs ──────────────────────────────────────────────────────────────────
TILE_GRASS        = 0
TILE_DIRT         = 1
TILE_STONE        = 2
TILE_WATER        = 3
TILE_SAND         = 4
TILE_WOOD_FLOOR   = 5
TILE_STONE_WALL   = 6
TILE_TREE         = 7
TILE_PATH         = 8
TILE_DEEP_WATER   = 9
TILE_CHEST        = 10
TILE_STUMP        = 11
# Buildable / placeable
TILE_WOOD_WALL       = 12
TILE_STONE_BRICK     = 13
TILE_CAMPFIRE        = 14
TILE_TORCH_PLACED    = 15
TILE_MINE_ENTRANCE   = 16
TILE_CRAFTING_TABLE  = 17
TILE_COAL_ORE        = 18
TILE_IRON_ORE        = 19
TILE_APPLE_TREE      = 20
TILE_BERRY_BUSH      = 21
TILE_MUSHROOM_PATCH  = 22
TILE_GRAVESTONE      = 23
TILE_FARMLAND        = 24
TILE_CROP_WHEAT      = 25
TILE_CROP_TOMATO     = 26
TILE_CROP_CABBAGE    = 27
TILE_CROP_CORN       = 28
TILE_FURNACE         = 29
TILE_GOLD_ORE        = 30
TILE_SNOW            = 31

SOLID_TILES     = {TILE_STONE, TILE_STONE_WALL, TILE_TREE, TILE_APPLE_TREE,
                   TILE_WATER, TILE_DEEP_WATER,
                   TILE_WOOD_WALL, TILE_STONE_BRICK, TILE_FURNACE}
WATER_TILES     = {TILE_WATER, TILE_DEEP_WATER}
CHOPPABLE_TILES = {TILE_TREE, TILE_APPLE_TREE}
MINABLE_TILES   = {TILE_STONE, TILE_COAL_ORE, TILE_IRON_ORE, TILE_GOLD_ORE}

# Game modes
MODE_SURVIVAL = "survival"
MODE_CREATIVE = "creative"
MODE_HARDCORE = "hardcore"

# Ore HP values
COAL_ORE_MAX_HP = 4
IRON_ORE_MAX_HP = 6
GOLD_ORE_MAX_HP = 10

# Tiles that accept a placed block on top of them
PLACEABLE_ON    = {TILE_GRASS, TILE_DIRT, TILE_PATH, TILE_SAND,
                   TILE_STUMP, TILE_WOOD_FLOOR}

# Reverse lookup: tile → item when destroyed
TILE_TO_ITEM: dict[int, str] = {
    TILE_WOOD_FLOOR:     "wood_floor",
    TILE_WOOD_WALL:      "wood_wall",
    TILE_STONE_BRICK:    "stone_brick",
    TILE_CAMPFIRE:       "campfire",
    TILE_TORCH_PLACED:   "torch",
    TILE_CRAFTING_TABLE: "crafting_table",
    TILE_CHEST:          "chest_item",
    TILE_FURNACE:        "furnace_item",
}

# Crop tile IDs set
CROP_TILES = {TILE_CROP_WHEAT, TILE_CROP_TOMATO, TILE_CROP_CABBAGE, TILE_CROP_CORN}

# Seed → crop tile mapping
SEED_TO_CROP: dict[str, int] = {
    "wheat_seed":   TILE_CROP_WHEAT,
    "tomato_seed":  TILE_CROP_TOMATO,
    "cabbage_seed": TILE_CROP_CABBAGE,
    "corn_seed":    TILE_CROP_CORN,
}

# Crop tile → harvest item
CROP_TO_HARVEST: dict[int, str] = {
    TILE_CROP_WHEAT:   "wheat",
    TILE_CROP_TOMATO:  "tomato",
    TILE_CROP_CABBAGE: "cabbage",
    TILE_CROP_CORN:    "corn",
}

# Smelt recipes: input_item → output_item
SMELT_RECIPES: dict[str, str] = {
    "iron_ore": "iron_ingot",
    "gold_ore": "gold_ingot",
    "fish":     "cooked_fish",
}

CROP_GROW_TIME   = 90.0   # seconds
FURNACE_SMELT_TIME = 10.0  # seconds per smelt
FURNACE_FUEL_TIME  = 16.0  # seconds of fuel per coal
PLACEABLE_TILES = set(TILE_TO_ITEM.keys())

# ── Day / Night ────────────────────────────────────────────────────────────────
DAY_LENGTH = 360.0   # seconds per full day cycle

# ── Temperature ───────────────────────────────────────────────────────────────
TEMP_FREEZE_THRESHOLD = 2.0    # °C – below this: lose HP
TEMP_COLD_THRESHOLD   = 15.0   # °C – below this: speed penalty + extra hunger
TEMP_COOL_THRESHOLD   = 22.0   # °C – below this: slight speed penalty
TEMP_COLOR  = (100, 160, 220)
TEMP_BG     = ( 20,  35,  70)

# ── UI Colors ─────────────────────────────────────────────────────────────────
UI_BG            = (18,  18,  28)
UI_PANEL         = (30,  30,  48)
UI_PANEL_LIGHT   = (45,  45,  68)
UI_BORDER        = (80,  80, 120)
UI_BORDER_BRIGHT = (120,120, 180)
UI_HIGHLIGHT     = (60,  60,  95)
UI_TEXT          = (220,220, 235)
UI_TEXT_DIM      = (140,140, 160)
UI_ACCENT        = (200,160,  60)
UI_ACCENT_DARK   = (140,110,  40)
UI_RED           = (200, 70,  70)
UI_GREEN         = ( 70,180,  70)
UI_BLUE          = ( 70,130, 200)

# HUD bar colors
HP_COLOR     = (215, 55, 55)
HP_BG        = ( 80, 20, 20)
HUNGER_COLOR = (205,155, 45)
HUNGER_BG    = ( 80, 55, 15)
WATER_COLOR  = ( 55,145,220)
WATER_BG     = ( 18, 50, 90)

BLACK = (  0,  0,  0)
WHITE = (255,255,255)
GRAY  = (128,128,128)

# ── Player stats ──────────────────────────────────────────────────────────────
PLAYER_SPEED             = 160
PLAYER_MAX_HP            = 100
PLAYER_MAX_HUNGER        = 100
PLAYER_MAX_WATER         = 100

HUNGER_DRAIN_RATE        = 15.0   # per minute
WATER_DRAIN_RATE         = 12.0   # per minute
HUNGER_DAMAGE_THRESHOLD  = 10
WATER_DAMAGE_THRESHOLD   = 10
WATER_REFILL_AMOUNT      = 100    # refill fully from water tile

# ── World ─────────────────────────────────────────────────────────────────────
MAP_WIDTH       = 600
MAP_HEIGHT      = 600
ISLAND_RADIUS   = 260
INTERACT_RANGE  = 2.5
CHOP_RANGE      = 2.5
PLACE_RANGE     = 3.0
TREE_MAX_HP     = 7
STONE_MAX_HP    = 12

# ── Inventory UI ──────────────────────────────────────────────────────────────
SLOT_SIZE    = 62
SLOT_PAD     = 5
INV_COLS     = 9
INV_ROWS     = 4
HOTBAR_SLOTS = 9
