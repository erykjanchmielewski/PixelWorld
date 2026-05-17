import pygame
import math
from typing import TYPE_CHECKING
from constants import (
    PLAYER_SPEED, PLAYER_MAX_HP, PLAYER_MAX_HUNGER, PLAYER_MAX_WATER,
    HUNGER_DRAIN_RATE, HUNGER_DAMAGE_THRESHOLD,
    WATER_DRAIN_RATE, WATER_DAMAGE_THRESHOLD,
    TILE_SIZE, SOLID_TILES,
    MODE_CREATIVE, MODE_HARDCORE,
)
from settings_manager import settings as _sett
from inventory import Inventory
from sprites import get_player_sprite

if TYPE_CHECKING:
    from world import World

class Player:
    def __init__(self, x: float = 210.0, y: float = 210.0):
        self.x = x
        self.y = y
        self.hp          = PLAYER_MAX_HP
        self.max_hp      = PLAYER_MAX_HP
        self.hunger      = PLAYER_MAX_HUNGER
        self.max_hunger  = PLAYER_MAX_HUNGER
        self.water       = PLAYER_MAX_WATER
        self.max_water   = PLAYER_MAX_WATER
        self.inventory   = Inventory()
        self._anim_timer  = 0.0
        self._anim_frame  = 0
        self._moving      = False
        self._stat_damage_timer = 0.0
        self._damage_flash      = 0.0
        self._regen_timer       = 0.0
        # Temperature system multipliers (set by GameSession each frame)
        self.cold_factor        = 1.0   # speed multiplier (< 1 when cold)
        self.hunger_drain_mult  = 1.0   # hunger drain multiplier (> 1 when cold)

        self.inventory.add_item("crafting_table", 1)
        self.inventory.add_item("bread",           2)
        self.inventory.add_item("torch",           5)
        self.inventory.add_item("wooden_sword",    1)
        self.inventory.add_item("water_flask",     2)

    @property
    def px(self) -> float: return self.x * TILE_SIZE

    @property
    def py(self) -> float: return self.y * TILE_SIZE

    def tile_x(self) -> int: return int(self.x)
    def tile_y(self) -> int: return int(self.y)

    # ── Update ─────────────────────────────────────────────────────────────────

    def update(self, dt: float, world: "World", keys):
        game_mode = getattr(world, 'game_mode', 'survival')
        # Apply thirst penalty to speed
        thirst_factor = 0.68 if self.water < WATER_DAMAGE_THRESHOLD else 1.0
        self._update_movement(dt, world, keys, thirst_factor * self.cold_factor)
        self._update_stats(dt, game_mode)
        self._update_hp_regen(dt, game_mode)
        self._update_animation(dt)
        if self._damage_flash > 0:
            self._damage_flash = max(0.0, self._damage_flash - dt * 4)

    def _update_movement(self, dt: float, world: "World", keys, speed_mult=1.0):
        dx = 0.0; dy = 0.0
        if _sett.is_move_left(keys):  dx -= 1
        if _sett.is_move_right(keys): dx += 1
        if _sett.is_move_up(keys):    dy -= 1
        if _sett.is_move_down(keys):  dy += 1
        self._moving = (dx != 0 or dy != 0)
        if self._moving:
            n = math.hypot(dx, dy)
            dx /= n; dy /= n
        speed = PLAYER_SPEED * speed_mult / TILE_SIZE * dt
        nx = self.x + dx * speed
        ny = self.y + dy * speed
        if dx != 0 and not self._collides(nx, self.y, world): self.x = nx
        if dy != 0 and not self._collides(self.x, ny, world): self.y = ny
        self.x = max(0.5, min(world.width  - 0.5, self.x))
        self.y = max(0.5, min(world.height - 0.5, self.y))

    def _collides(self, tx: float, ty: float, world: "World") -> bool:
        hw, hh = 10 / TILE_SIZE, 12 / TILE_SIZE
        for cx, cy in [
            (tx - hw + 0.05, ty - hh + 0.05),
            (tx + hw - 0.05, ty - hh + 0.05),
            (tx - hw + 0.05, ty + hh - 0.05),
            (tx + hw - 0.05, ty + hh - 0.05),
        ]:
            if world.get_tile(int(cx), int(cy)) in SOLID_TILES:
                return True
        return False

    def _update_stats(self, dt: float, game_mode: str = 'survival'):
        if game_mode == MODE_CREATIVE:
            # Creative: no hunger/water drain, no damage
            return
        # Drain multiplier for hardcore mode
        drain_mult = 1.5 if game_mode == MODE_HARDCORE else 1.0
        # Hunger drain (cold increases it)
        self.hunger = max(0.0, self.hunger - HUNGER_DRAIN_RATE / 60.0 * dt * drain_mult * self.hunger_drain_mult)
        # Water drain
        self.water  = max(0.0, self.water  - WATER_DRAIN_RATE  / 60.0 * dt * drain_mult)

        # Damage from starvation or dehydration
        low_hunger = self.hunger < HUNGER_DAMAGE_THRESHOLD
        low_water  = self.water  < WATER_DAMAGE_THRESHOLD
        if low_hunger or low_water:
            self._stat_damage_timer += dt
            if self._stat_damage_timer >= 2.5:
                self._stat_damage_timer = 0.0
                self.take_damage(3 if (low_hunger and low_water) else 2)
        else:
            self._stat_damage_timer = 0.0

    def _update_hp_regen(self, dt: float, game_mode: str = 'survival'):
        """Regenerate HP over time when well-fed (not in creative)."""
        if game_mode == MODE_CREATIVE:
            return
        if self.hp >= self.max_hp or self.hunger < 20:
            self._regen_timer = 0.0
            return
        self._regen_timer += dt
        if self._regen_timer >= 4.0:
            self._regen_timer = 0.0
            self.heal(10)
            self.hunger = max(0.0, self.hunger - 5)

    def _update_animation(self, dt: float):
        if self._moving:
            self._anim_timer += dt
            if self._anim_timer >= 0.15:
                self._anim_timer = 0.0
                self._anim_frame = (self._anim_frame + 1) % 4
        else:
            self._anim_frame = 0

    # ── Actions ────────────────────────────────────────────────────────────────

    def take_damage(self, amount: int):
        self.hp = max(0, self.hp - amount)
        self._damage_flash = 1.0

    def heal(self, amount: int):
        self.hp = min(self.max_hp, self.hp + amount)

    def eat(self, food_value: int):
        self.hunger = min(self.max_hunger, self.hunger + food_value)

    def drink(self, water_value: int):
        self.water = min(self.max_water, self.water + water_value)

    def is_dead(self) -> bool:
        return self.hp <= 0

    # ── Draw ───────────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, cam_x: float, cam_y: float):
        sprite = get_player_sprite(self._anim_frame)
        sx = int(self.px - cam_x) - sprite.get_width()  // 2
        sy = int(self.py - cam_y) - sprite.get_height() // 2

        # Dehydration blue tint
        if self.water < WATER_DAMAGE_THRESHOLD:
            tinted = sprite.copy()
            tinted.fill((30, 80, 180, 60), special_flags=pygame.BLEND_RGBA_ADD)
            surf.blit(tinted, (sx, sy))
        elif self._damage_flash > 0.5:
            flashed = sprite.copy()
            flashed.fill((255, 80, 80, 120), special_flags=pygame.BLEND_RGBA_ADD)
            surf.blit(flashed, (sx, sy))
        else:
            surf.blit(sprite, (sx, sy))

    # ── Serialise ──────────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "x": self.x, "y": self.y,
            "hp": self.hp, "max_hp": self.max_hp,
            "hunger": self.hunger, "max_hunger": self.max_hunger,
            "water":  self.water,  "max_water":  self.max_water,
            "inventory": self.inventory.to_list(),
        }

    @staticmethod
    def from_dict(data: dict) -> "Player":
        p = Player(data.get("x", 210.0), data.get("y", 210.0))
        p.hp         = data.get("hp",         PLAYER_MAX_HP)
        p.max_hp     = data.get("max_hp",     PLAYER_MAX_HP)
        p.hunger     = data.get("hunger",     PLAYER_MAX_HUNGER)
        p.max_hunger = data.get("max_hunger", PLAYER_MAX_HUNGER)
        p.water      = data.get("water",      PLAYER_MAX_WATER)
        p.max_water  = data.get("max_water",  PLAYER_MAX_WATER)
        inv_data     = data.get("inventory")
        if inv_data:
            p.inventory = Inventory.from_list(inv_data)
        return p
