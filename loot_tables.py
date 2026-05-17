"""
Loot tables for chest generation.
Each entry: (item_id, chance_0_to_100, min_count, max_count)
"""
import random

LOOT_TABLES: dict[str, list[tuple]] = {
    # Starter / tutorial chest near spawn
    "starter": [
        ("wood_axe",      100, 1, 1),
        ("bread",          90, 2, 5),
        ("torch",          95, 5, 15),
        ("apple",          70, 2, 4),
        ("wooden_sword",   75, 1, 1),
        ("water_flask",    50, 1, 2),
    ],
    # General resources
    "resources": [
        ("wood",           90, 10, 30),
        ("stone",          85, 10, 25),
        ("dirt",           60,  5, 20),
        ("wood_pickaxe",   50,  1,  1),
        ("torch",          70,  5, 12),
        ("wood_axe",       40,  1,  1),
    ],
    # Forest / wilderness chest
    "forest": [
        ("wood",           95, 15, 35),
        ("apple",          80,  3,  8),
        ("berry",          85,  4, 10),
        ("mushroom",       60,  2,  5),
        ("bread",          50,  2,  5),
        ("stone_axe",      25,  1,  1),
        ("torch",          65,  4, 10),
        ("bow",            20,  1,  1),
        ("arrow",          40, 10, 25),
        ("fish",           35,  2,  5),
        ("wheat_seed",     55,  3,  8),
        ("tomato_seed",    45,  2,  5),
        ("cabbage_seed",   40,  2,  5),
        ("corn_seed",      35,  2,  4),
        ("rope",           50,  2,  6),
        ("bone",           35,  1,  3),
        ("leather",        30,  1,  2),
        ("raw_meat",       40,  1,  3),
        ("bandage",        45,  1,  3),
    ],
    # Near-water / lake chest
    "lakeside": [
        ("water_flask",    90,  2,  4),
        ("fish",           85,  3,  7),
        ("cooked_fish",    55,  1,  3),
        ("stone_sword",    20,  1,  1),
        ("bread",          65,  2,  4),
        ("stone_pickaxe",  15,  1,  1),
        ("torch",          55,  3,  8),
        ("apple",          50,  2,  5),
        ("berry",          70,  3,  7),
        ("wine",           45,  1,  2),
        ("cooked_meat",    35,  1,  2),
        ("bandage",        40,  1,  3),
    ],
    # Rocky / mountain chest
    "rocky": [
        ("stone",          95, 25, 50),
        ("coal",           80, 10, 25),
        ("iron_ore",       60,  5, 15),
        ("gold_ore",       25,  1,  4),
        ("stone_pickaxe",  40,  1,  1),
        ("stone_sword",    30,  1,  1),
        ("stone_axe",      35,  1,  1),
        ("torch",          75,  8, 18),
        ("bread",          40,  1,  3),
        ("bandage",        30,  1,  2),
        ("rope",           45,  2,  5),
    ],
    # Rare / deep chest
    "rare": [
        ("stone_sword",    55,  1,  1),
        ("iron_sword",     25,  1,  1),
        ("stone_axe",      50,  1,  1),
        ("stone_pickaxe",  55,  1,  1),
        ("bow",            60,  1,  1),
        ("crossbow",       20,  1,  1),
        ("arrow",          75, 15, 40),
        ("bolt",           40, 10, 25),
        ("cooked_fish",    70,  2,  4),
        ("cooked_meat",    50,  1,  3),
        ("bread",          80,  3,  6),
        ("fish",           60,  2,  5),
        ("torch",          85, 10, 20),
        ("water_flask",    65,  2,  4),
        ("coal",           55,  5, 15),
        ("gold_ore",       30,  2,  5),
        ("bandage",        55,  2,  4),
        ("herbal_medicine",30,  1,  2),
        ("wine",           35,  1,  2),
    ],
    # Swamp chest
    "swamp": [
        ("mushroom",       90,  4, 10),
        ("berry",          75,  3,  7),
        ("fish",           80,  3,  6),
        ("water_flask",    70,  1,  3),
        ("torch",          85,  5, 12),
        ("bread",          50,  1,  3),
        ("wood",           65, 10, 20),
        ("toxic_mushroom", 30,  1,  3),
        ("wheat_seed",     45,  2,  6),
        ("cabbage_seed",   40,  2,  5),
        ("bone",           40,  1,  3),
        ("herbal_medicine",20,  1,  1),
    ],
    # Dungeon chest (watchtowers)
    "dungeon": [
        ("golden_sword",   12,  1,  1),
        ("iron_sword",     35,  1,  1),
        ("iron_pickaxe",   25,  1,  1),
        ("bandage",        65,  2,  5),
        ("herbal_medicine",50,  1,  3),
        ("gold_ingot",     55,  2,  6),
        ("gold_ore",       45,  3,  8),
        ("iron_ingot",     70,  3,  8),
        ("coal",           75,  5, 15),
        ("bread",          85,  3,  6),
        ("torch",          90, 10, 20),
        ("crossbow",       20,  1,  1),
        ("bolt",           50, 10, 25),
        ("wine",           40,  1,  2),
        ("rope",           60,  3,  8),
        ("leather",        50,  2,  5),
        ("bone",           55,  2,  6),
    ],
}


def fill_chest(chest, table_name: str, rng: random.Random):
    """Fill a Chest using the named loot table."""
    table = LOOT_TABLES.get(table_name, LOOT_TABLES["resources"])
    for entry in table:
        item_id, chance, mn, mx = entry
        if rng.randint(1, 100) <= chance:
            count = rng.randint(mn, mx)
            chest.add_item(item_id, count)
