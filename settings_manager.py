"""
Persistent settings + key-binding manager.
Import `settings` singleton anywhere in the project.
"""
import json
import pygame
from pathlib import Path

SETTINGS_FILE = Path("settings.json")

# ── Default bindings ──────────────────────────────────────────────────────────

DEFAULT_BINDINGS: dict[str, int] = {
    "move_up":    pygame.K_w,
    "move_down":  pygame.K_s,
    "move_left":  pygame.K_a,
    "move_right": pygame.K_d,
    "inventory":  pygame.K_e,
    "use_item":   pygame.K_f,
    "drop_item":  pygame.K_q,
    "debug_menu": pygame.K_b,
    "hotbar_1":   pygame.K_1,
    "hotbar_2":   pygame.K_2,
    "hotbar_3":   pygame.K_3,
    "hotbar_4":   pygame.K_4,
    "hotbar_5":   pygame.K_5,
    "hotbar_6":   pygame.K_6,
    "hotbar_7":   pygame.K_7,
    "hotbar_8":   pygame.K_8,
    "hotbar_9":   pygame.K_9,
}

ACTION_LABELS: dict[str, str] = {
    "move_up":    "Ruch w górę",
    "move_down":  "Ruch w dół",
    "move_left":  "Ruch w lewo",
    "move_right": "Ruch w prawo",
    "inventory":  "Ekwipunek / Interakcja",
    "use_item":   "Użyj przedmiotu",
    "drop_item":  "Wyrzuć przedmiot",
    "debug_menu": "Menu testowe",
    "hotbar_1":   "Slot hotbara 1",
    "hotbar_2":   "Slot hotbara 2",
    "hotbar_3":   "Slot hotbara 3",
    "hotbar_4":   "Slot hotbara 4",
    "hotbar_5":   "Slot hotbara 5",
    "hotbar_6":   "Slot hotbara 6",
    "hotbar_7":   "Slot hotbara 7",
    "hotbar_8":   "Slot hotbara 8",
    "hotbar_9":   "Slot hotbara 9",
}

# Ordered list for the UI (non-hotbar first, then hotbar 1-9)
REBINDABLE_ACTIONS = [
    "move_up", "move_down", "move_left", "move_right",
    "inventory", "use_item", "drop_item", "debug_menu",
    "hotbar_1", "hotbar_2", "hotbar_3",
    "hotbar_4", "hotbar_5", "hotbar_6",
    "hotbar_7", "hotbar_8", "hotbar_9",
]


def key_name(keycode: int) -> str:
    """Human-readable key name (upper-cased)."""
    name = pygame.key.name(keycode)
    return name.upper() if name else "?"


class Settings:
    def __init__(self):
        self.music_vol:   float = 0.7
        self.sound_vol:   float = 1.0
        self.show_fps:    bool  = True
        self.show_coords: bool  = True
        self.bindings: dict[str, int] = dict(DEFAULT_BINDINGS)
        self.load()

    # ── key lookup ────────────────────────────────────────────────────────────

    def key(self, action: str) -> int:
        return self.bindings.get(action, DEFAULT_BINDINGS.get(action, 0))

    def rebind(self, action: str, keycode: int):
        # Un-bind any other action that currently uses this key
        for k, v in list(self.bindings.items()):
            if v == keycode and k != action:
                self.bindings[k] = 0
        self.bindings[action] = keycode
        self.save()

    def hotbar_keys(self) -> list[int]:
        return [self.key(f"hotbar_{i}") for i in range(1, 10)]

    # ── movement ──────────────────────────────────────────────────────────────

    def is_move_up(self, keys)    -> bool: return keys[self.key("move_up")]
    def is_move_down(self, keys)  -> bool: return keys[self.key("move_down")]
    def is_move_left(self, keys)  -> bool: return keys[self.key("move_left")]
    def is_move_right(self, keys) -> bool: return keys[self.key("move_right")]

    # ── persistence ───────────────────────────────────────────────────────────

    def save(self):
        data = {
            "music_vol":   self.music_vol,
            "sound_vol":   self.sound_vol,
            "show_fps":    self.show_fps,
            "show_coords": self.show_coords,
            "bindings":    self.bindings,
        }
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def load(self):
        if not SETTINGS_FILE.exists():
            return
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.music_vol   = data.get("music_vol",   0.7)
            self.sound_vol   = data.get("sound_vol",   1.0)
            self.show_fps    = data.get("show_fps",    True)
            self.show_coords = data.get("show_coords", True)
            for k, v in data.get("bindings", {}).items():
                if k in self.bindings:
                    self.bindings[k] = int(v)
        except Exception:
            pass


# Singleton used throughout the project
settings = Settings()
