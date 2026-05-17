import json
import os
from pathlib import Path
from typing import Optional, Tuple
from player import Player
from world import World

WORLDS_DIR = Path("worlds")

def ensure_worlds_dir():
    WORLDS_DIR.mkdir(exist_ok=True)

def save_game(player: Player, world: World, playtime: float):
    ensure_worlds_dir()
    data = {
        "version":  1,
        "world_name": world.name,
        "playtime": int(playtime),
        "player":   player.to_dict(),
        "world":    world.to_dict(),
    }
    path = WORLDS_DIR / f"{world.name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def load_game(world_name: str) -> Optional[Tuple[Player, World, float]]:
    path = WORLDS_DIR / f"{world_name}.json"
    if not path.exists():
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    player   = Player.from_dict(data["player"])
    world    = World.from_dict(data["world"])
    playtime = data.get("playtime", 0.0)
    return player, world, playtime

def list_worlds() -> list[dict]:
    ensure_worlds_dir()
    worlds = []
    for path in WORLDS_DIR.glob("*.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            worlds.append({
                "name":     data.get("world_name", path.stem),
                "playtime": data.get("playtime", 0),
                "file":     str(path),
            })
        except Exception:
            pass
    return sorted(worlds, key=lambda w: w["name"])

def delete_world(world_name: str) -> bool:
    path = WORLDS_DIR / f"{world_name}.json"
    if path.exists():
        path.unlink()
        return True
    return False

def world_exists(world_name: str) -> bool:
    return (WORLDS_DIR / f"{world_name}.json").exists()

def format_playtime(seconds: int) -> str:
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f"{h}h {m}m"
    if m > 0:
        return f"{m}m {s}s"
    return f"{s}s"
