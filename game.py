import pygame
import math
import random as _rnd
from typing import Optional
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, RENDER_W, RENDER_H, ZOOM, TILE_SIZE,
    STATE_MENU,
    INTERACT_RANGE, CHOP_RANGE, PLACE_RANGE, WATER_REFILL_AMOUNT,
    UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK, UI_GREEN, UI_RED,
    UI_BLUE, WHITE, WATER_COLOR,
    TILE_GRASS, TILE_DIRT, TILE_SNOW,
    TILE_CHEST, TILE_TREE, TILE_STONE, TILE_STUMP, TILE_CRAFTING_TABLE,
    TILE_MINE_ENTRANCE, SOLID_TILES,
    TILE_COAL_ORE, TILE_IRON_ORE, TILE_GOLD_ORE, TILE_APPLE_TREE,
    TILE_BERRY_BUSH, TILE_MUSHROOM_PATCH, TILE_GRAVESTONE,
    TILE_FARMLAND, TILE_CROP_WHEAT, TILE_CROP_TOMATO,
    TILE_CROP_CABBAGE, TILE_CROP_CORN, TILE_FURNACE,
    TILE_CAMPFIRE, TILE_TORCH_PLACED, TILE_WOOD_FLOOR, TILE_SAND,
    TILE_WATER, TILE_DEEP_WATER, CROP_TILES,
    PLACEABLE_ON, PLACEABLE_TILES,
    SLOT_SIZE, SLOT_PAD, INV_COLS, HOTBAR_SLOTS,
    MODE_CREATIVE, MODE_SURVIVAL, MODE_HARDCORE,
    COAL_ORE_MAX_HP, IRON_ORE_MAX_HP, GOLD_ORE_MAX_HP,
    DAY_LENGTH, TEMP_FREEZE_THRESHOLD, TEMP_COLD_THRESHOLD, TEMP_COOL_THRESHOLD,
)
from settings_manager import settings as sett
from player import Player
from world import World
from inventory import InventoryUI
from chest_ui import ChestUI
from hud import HUD
from debug_menu import DebugMenu
from crafting import CraftingUI
from furnace_ui import FurnaceUI
from sprites import update_water, update_campfire, get_item_sprite
from save_manager import save_game
from ui_widgets import Button

# ── Hit effect ────────────────────────────────────────────────────────────────

class HitEffect:
    def __init__(self, tx, ty, color, dur=0.28):
        self.tx, self.ty = tx, ty
        self.color = color
        self.timer = dur
        self.dur   = dur

    def update(self, dt):
        self.timer -= dt
        return self.timer > 0

    def draw(self, surf, cam_x, cam_y):
        r = self.timer / self.dur
        alpha = int(r * 200)
        sx = self.tx * TILE_SIZE - int(cam_x)
        sy = self.ty * TILE_SIZE - int(cam_y)
        ov = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        ov.fill((*self.color, alpha))
        surf.blit(ov, (sx, sy))
        if r > 0.5:
            for i in range(4):
                a = (i * 90 + (1-r)*360) * math.pi / 180
                px2 = sx + TILE_SIZE//2 + int(math.cos(a)*9*r)
                py2 = sy + TILE_SIZE//2 + int(math.sin(a)*9*r)
                pygame.draw.circle(surf, self.color, (px2, py2), max(1, int(3*r)))

# ── Pause menu ────────────────────────────────────────────────────────────────

class PauseMenu:
    def __init__(self):
        sw, sh = SCREEN_WIDTH, SCREEN_HEIGHT
        cx = sw//2; cy = sh//2
        bw, bh, sp = 210, 46, 12
        # Buttons repositioned to stay well inside the panel
        self.btn_resume = Button(cx-bw//2, cy - 95, bw, bh, "Wznow")
        self.btn_save   = Button(cx-bw//2, cy - 40, bw, bh, "Zapisz gre")
        self.btn_menu   = Button(cx-bw//2, cy +  15, bw, bh, "Menu glowne")
        self.btn_quit   = Button(cx-bw//2, cy +  70, bw, bh, "Wyjscie")
        self._btns = [self.btn_resume, self.btn_save, self.btn_menu, self.btn_quit]
        self._font_title = None
        self._font_sm    = None

    def _fonts(self):
        if not self._font_title:
            self._font_title = pygame.font.SysFont("Consolas", 30, bold=True)
            self._font_sm    = pygame.font.SysFont("Consolas", 13)

    def draw(self, surf):
        self._fonts()
        sw, sh = surf.get_size()
        # Dark overlay
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        surf.blit(ov, (0, 0))

        pw, ph = 300, 320
        px = sw // 2 - pw // 2
        py = sh // 2 - ph // 2

        # Panel
        bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
        bg.fill((14, 14, 28, 252))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (px, py, pw, ph), 2, border_radius=12)
        # Inner glow border
        pygame.draw.rect(surf, (60, 60, 100, 80),
                         (px+4, py+4, pw-8, ph-8), 1, border_radius=10)

        # Title
        t = self._font_title.render("⏸  PAUZA", True, UI_ACCENT)
        surf.blit(t, (sw//2 - t.get_width()//2, py + 16))
        pygame.draw.line(surf, UI_ACCENT,
                         (px + 28, py + 50), (px + pw - 28, py + 50), 1)

        # Buttons
        mx, my = pygame.mouse.get_pos()
        labels = ["Wznow", "Zapisz gre", "Menu glowne", "Wyjscie"]
        for btn, lbl in zip(self._btns, labels):
            btn.update(mx, my)
            btn.draw(surf)

        hint = self._font_sm.render("ESC – wznow", True, UI_TEXT_DIM)
        surf.blit(hint, (sw//2 - hint.get_width()//2, py + ph - 20))

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()
        for b in self._btns:
            b.update(mx, my)
        if self.btn_resume.handle_event(event): return "resume"
        if self.btn_save.handle_event(event):   return "save"
        if self.btn_menu.handle_event(event):   return "menu"
        if self.btn_quit.handle_event(event):   return "quit"
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            return "resume"
        return ""

# ── GameSession ───────────────────────────────────────────────────────────────

class GameSession:
    def __init__(self, player: Player, world: World,
                 playtime: float = 0.0):
        self.player   = player
        self.world    = world
        self.playtime = playtime

        self.inv_ui      = InventoryUI(player.inventory)
        self.chest_ui    = ChestUI()
        self.crafting_ui = CraftingUI()
        self.furnace_ui  = FurnaceUI()
        self.hud         = HUD()
        self.pause_menu  = PauseMenu()
        self.debug_menu  = DebugMenu()

        # Camera in game-pixel space (same unit as TILE_SIZE)
        self.cam_x = player.px - RENDER_W // 2
        self.cam_y = player.py - RENDER_H // 2

        self.paused      = False
        self._effects:    list[HitEffect] = []
        self._font       = None
        self._font_sm    = None
        self._cursor_info: Optional[tuple] = None   # (tx,ty,color,hint_text)
        self._hotbar_rects: list[pygame.Rect] = []  # updated each frame
        self._creative_browser_open = False
        self._msg_banner: Optional[tuple] = None  # (text, color, timer)

        # Day/night & temperature
        self.day_time:   float = 0.35   # 0..1, start at morning
        self.temperature: float = 20.0  # °C, current smoothed temperature
        self._star_positions: list[tuple] = []   # pre-computed star positions

    def _fonts(self):
        if not self._font:
            self._font    = pygame.font.SysFont("Consolas", 15, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 12)

    # ── helpers ───────────────────────────────────────────────────────────────

    def _screen_to_tile(self) -> tuple[int, int]:
        """Convert current mouse screen pos → world tile coords."""
        mx, my = pygame.mouse.get_pos()
        rx = mx // ZOOM     # render-space x
        ry = my // ZOOM
        return int((rx + self.cam_x) / TILE_SIZE), int((ry + self.cam_y) / TILE_SIZE)

    def _dist(self, tx, ty):
        return math.hypot(self.player.x - (tx+0.5), self.player.y - (ty+0.5))

    def _active_tool(self):
        s = self.player.inventory.get_hotbar_slot()
        return s.definition if s else None

    def _nearest_chest(self):
        best = None
        best_d = INTERACT_RANGE
        for (tx, ty), chest in self.world.chests.items():
            d = self._dist(tx, ty)
            if d < best_d:
                best_d = d
                best = chest
        return best

    # ── update ────────────────────────────────────────────────────────────────

    def update(self, dt, keys):
        self.playtime += dt
        update_water(dt)
        update_campfire(dt)
        self.hud.update(dt)
        self._effects = [e for e in self._effects if e.update(dt)]
        self.crafting_ui.update(dt)

        # Day/night cycle
        self.day_time = (self.day_time + dt / DAY_LENGTH) % 1.0

        # Update msg banner timer
        if self._msg_banner:
            txt, col, tmr = self._msg_banner
            tmr -= dt
            if tmr <= 0:
                self._msg_banner = None
            else:
                self._msg_banner = (txt, col, tmr)

        any_ui = (self.inv_ui.open or self.chest_ui.open
                  or self.debug_menu.open or self.crafting_ui.open
                  or self.furnace_ui.open)
        if not self.paused and not any_ui:
            # Apply temperature multipliers before player update
            self._update_temperature(dt)
            self.player.update(dt, self.world, keys)

        # Death check (not in creative mode)
        if self.world.game_mode != MODE_CREATIVE and self.player.hp <= 0:
            self._handle_death()

        if not self.paused:
            self._update_camera(dt)
            self._update_cursor()

        self.world.update_crops(dt)
        self.world.update_furnaces(dt)
        return ""

    # ── Temperature system ────────────────────────────────────────────────────

    def _compute_target_temperature(self) -> float:
        dt_phase = self.day_time
        # Day: 0.22..0.78, sunrise/sunset transitions
        if 0.28 <= dt_phase <= 0.72:
            sun = math.sin((dt_phase - 0.28) / 0.44 * math.pi)
            base = 10.0 + 20.0 * sun          # 10°C..30°C during day
        elif dt_phase < 0.12 or dt_phase > 0.88:
            base = 2.0                         # deep night
        elif dt_phase < 0.28:
            t = (dt_phase - 0.12) / 0.16
            base = 2.0 + 8.0 * t              # dawn warming
        else:
            t = (dt_phase - 0.72) / 0.16
            base = 10.0 - 8.0 * t             # dusk cooling

        # Tile biome modifier
        tx, ty = self.player.tile_x(), self.player.tile_y()
        tile = self.world.get_tile(tx, ty)
        if tile == TILE_SNOW:
            base -= 18.0
        elif tile == TILE_SAND:
            base += 8.0
        elif tile == TILE_WATER:
            base -= 6.0
        elif tile == TILE_DEEP_WATER:
            base -= 10.0
        elif tile == TILE_WOOD_FLOOR:
            base += 2.0

        # Near water general penalty
        if self.world.is_near_water(self.player.px, self.player.py, 2.0):
            base -= 3.0

        # Heat from nearby structures
        base += self._compute_heat_bonus()
        return max(-20.0, min(50.0, base))

    def _compute_heat_bonus(self) -> float:
        tx0, ty0 = self.player.tile_x(), self.player.tile_y()
        heat = 0.0
        radius = 4
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                dist = math.hypot(dx, dy)
                if dist > radius or dist < 0.01:
                    continue
                tile = self.world.get_tile(tx0 + dx, ty0 + dy)
                factor = max(0.0, 1.0 - dist / radius)
                if tile == TILE_CAMPFIRE:
                    heat += 28.0 * factor
                elif tile == TILE_TORCH_PLACED:
                    heat += 10.0 * factor
                elif tile == TILE_FURNACE:
                    furnace = self.world.get_furnace(tx0 + dx, ty0 + dy)
                    if furnace and furnace.is_smelting:
                        heat += 18.0 * factor
        return min(35.0, heat)

    def _update_temperature(self, dt: float):
        target = self._compute_target_temperature()
        self.temperature += (target - self.temperature) * min(1.0, dt * 0.4)

        if self.world.game_mode == MODE_CREATIVE:
            self.player.cold_factor       = 1.0
            self.player.hunger_drain_mult = 1.0
            return

        temp = self.temperature
        # Speed penalty
        if temp < TEMP_FREEZE_THRESHOLD:
            self.player.cold_factor = 0.55
        elif temp < TEMP_COLD_THRESHOLD:
            t = (temp - TEMP_FREEZE_THRESHOLD) / (TEMP_COLD_THRESHOLD - TEMP_FREEZE_THRESHOLD)
            self.player.cold_factor = 0.55 + 0.3 * t   # 0.55..0.85
        elif temp < TEMP_COOL_THRESHOLD:
            t = (temp - TEMP_COLD_THRESHOLD) / (TEMP_COOL_THRESHOLD - TEMP_COLD_THRESHOLD)
            self.player.cold_factor = 0.85 + 0.15 * t  # 0.85..1.0
        else:
            self.player.cold_factor = 1.0

        # Hunger multiplier
        if temp < TEMP_COLD_THRESHOLD:
            self.player.hunger_drain_mult = 1.5
        elif temp < TEMP_COOL_THRESHOLD:
            self.player.hunger_drain_mult = 1.2
        else:
            self.player.hunger_drain_mult = 1.0

        # HP loss from freezing
        if temp < TEMP_FREEZE_THRESHOLD:
            self.player.hp = max(0.0, self.player.hp - 0.8 * dt)

    def _handle_death(self):
        """Handle player death: spawn gravestone, clear inventory, respawn."""
        cx = self.world.width  // 2
        cy = self.world.height // 2
        tx = self.player.tile_x()
        ty = self.player.tile_y()

        # Collect non-None items from inventory
        items = [s for s in self.player.inventory.slots if s is not None]

        if not self.world.keep_items and items:
            # Spawn gravestone with items
            self.world.spawn_gravestone(tx, ty, items)
        # else: keep_items=True, items stay in inventory

        # Clear inventory only if we're dropping items
        if not self.world.keep_items:
            for i in range(len(self.player.inventory.slots)):
                self.player.inventory.slots[i] = None

        # Respawn at world center
        self.player.x = float(cx)
        self.player.y = float(cy)
        self.player.hp = max(1, self.player.max_hp // 2)
        self.player.hunger = self.player.max_hunger * 0.5
        self.player.water  = self.player.max_water  * 0.5
        self.hud.push_message("Zginąłeś! Odrodzono.", UI_RED, 3.0)

    def _update_camera(self, dt):
        tx2 = self.player.px - RENDER_W // 2
        ty2 = self.player.py - RENDER_H // 2
        spd = 9.0
        self.cam_x += (tx2 - self.cam_x) * min(1.0, spd*dt)
        self.cam_y += (ty2 - self.cam_y) * min(1.0, spd*dt)
        self.cam_x = max(0, min(self.world.width  * TILE_SIZE - RENDER_W, self.cam_x))
        self.cam_y = max(0, min(self.world.height * TILE_SIZE - RENDER_H, self.cam_y))

    def _update_cursor(self):
        tx, ty = self._screen_to_tile()
        tile   = self.world.get_tile(tx, ty)
        dist   = self._dist(tx, ty)
        tool   = self._active_tool()
        self._cursor_info = None

        if tile == TILE_CRAFTING_TABLE and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (200, 155, 60), "LPM – Stół roboczy")

        elif tile == TILE_MINE_ENTRANCE and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (120, 100, 80), "Wejście do kopalni")

        elif tile == TILE_CHEST and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (220,180,60), "LPM – Otwórz skrzynkę")

        elif (tx, ty) in self.world.placed_tiles and dist < PLACE_RANGE:
            from constants import TILE_TO_ITEM
            from items import get_item as _gi
            iid  = TILE_TO_ITEM.get(tile, "")
            name = _gi(iid).name if iid and _gi(iid) else "blok"
            self._cursor_info = (tx, ty, (230, 100, 80),
                                 f"LPM – Zniszcz {name}")

        elif tile == TILE_TREE and dist < CHOP_RANGE:
            if tool and tool.chop_power:
                hp = self.world.get_tree_hp(tx, ty)
                self._cursor_info = (tx, ty, (200,140,40),
                                     f"LPM – Rąb ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (160,60,60), "Potrzebujesz siekiery")

        elif tile == TILE_APPLE_TREE and dist < CHOP_RANGE:
            if tool and tool.chop_power:
                hp = self.world.get_tree_hp(tx, ty)
                self._cursor_info = (tx, ty, (210,100,40),
                                     f"LPM – Rąb jabłoń ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (160,60,60), "Potrzebujesz siekiery")

        elif tile == TILE_STONE and dist < CHOP_RANGE:
            if tool and tool.mine_power:
                hp = self.world.get_stone_hp(tx, ty)
                self._cursor_info = (tx, ty, (150,155,175),
                                     f"LPM – Kop ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (140,60,60), "Potrzebujesz kilofa")

        elif tile == TILE_COAL_ORE and dist < CHOP_RANGE:
            if tool and tool.mine_power:
                hp = self.world.get_ore_hp(tx, ty)
                self._cursor_info = (tx, ty, (80,80,100),
                                     f"LPM – Wydobądź węgiel ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (140,60,60), "Potrzebujesz kilofa")

        elif tile == TILE_IRON_ORE and dist < CHOP_RANGE:
            if tool and tool.mine_power:
                hp = self.world.get_ore_hp(tx, ty)
                self._cursor_info = (tx, ty, (180,100,50),
                                     f"LPM – Wydobądź rudę żelaza ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (140,60,60), "Potrzebujesz kilofa")

        elif tile == TILE_GOLD_ORE and dist < CHOP_RANGE:
            if tool and tool.mine_power:
                hp = self.world.get_ore_hp(tx, ty)
                self._cursor_info = (tx, ty, (210,185,30),
                                     f"LPM – Wydobądź złotą rudę ({tool.name})  [{hp} HP]")
            else:
                self._cursor_info = (tx, ty, (140,60,60), "Potrzebujesz kilofa")

        elif tile == TILE_BERRY_BUSH and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (220,60,80), "LPM – Zbierz jagody")

        elif tile == TILE_MUSHROOM_PATCH and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (180,100,50), "LPM – Zbierz grzyby")

        elif tile == TILE_GRAVESTONE and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (140,140,160), "LPM – Odbierz ekwipunek")

        elif tile == TILE_FURNACE and dist < INTERACT_RANGE:
            self._cursor_info = (tx, ty, (220, 140, 40), "LPM – Otwórz piec")

        elif tile == TILE_FARMLAND and tool and tool.seed_type and dist < PLACE_RANGE:
            self._cursor_info = (tx, ty, (120, 200, 80),
                                 f"PPM – Posadź {tool.name}")

        elif tile == TILE_FARMLAND and tool and tool.hoe_power and dist < PLACE_RANGE:
            self._cursor_info = (tx, ty, (160, 120, 60), "Już uprawione")

        elif tile in CROP_TILES and dist < INTERACT_RANGE:
            data = self.world.crops.get((tx, ty), {})
            if data.get("ready"):
                from constants import CROP_TO_HARVEST
                from items import get_item as _gi
                item_id = CROP_TO_HARVEST.get(tile, "")
                name = _gi(item_id).name if item_id and _gi(item_id) else "plon"
                self._cursor_info = (tx, ty, (90, 210, 90), f"LPM – Zbierz {name}")
            else:
                timer = data.get("timer", 0)
                from constants import CROP_GROW_TIME
                pct = int(timer / CROP_GROW_TIME * 100)
                self._cursor_info = (tx, ty, (140, 180, 100), f"Rośnie… {pct}%")

        elif tile in (TILE_GRASS, TILE_DIRT) and tool and tool.hoe_power and dist < PLACE_RANGE:
            self._cursor_info = (tx, ty, (160, 120, 60),
                                 f"PPM – Upraw pole ({tool.name})")

        elif tile in PLACEABLE_ON and tool and tool.placeable and dist < PLACE_RANGE:
            self._cursor_info = (tx, ty, (80, 200, 120),
                                 f"PPM – Postaw {tool.name}")

    # ── events ────────────────────────────────────────────────────────────────

    def handle_event(self, event) -> str:
        # ESC always pauses (or unpauses) regardless of other UI state
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.paused:
                self.paused = False
            elif self.furnace_ui.open:
                self.furnace_ui.close()
            elif self.crafting_ui.open:
                self.crafting_ui.open = False
            elif self.chest_ui.open:
                self.chest_ui.close()
            elif self.inv_ui.open:
                self.inv_ui.toggle()
            elif self.debug_menu.open:
                self.debug_menu.open = False
            else:
                self.paused = True
            return ""

        # Pause – only forward non-ESC events to pause menu
        if self.paused:
            r = self.pause_menu.handle_event(event)
            if r == "resume":
                self.paused = False
            elif r == "save":
                save_game(self.player, self.world, self.playtime)
                self.hud.push_message("Gra zapisana!", UI_GREEN)
                self.paused = False
            elif r == "menu":
                save_game(self.player, self.world, self.playtime)
                return STATE_MENU
            elif r == "quit":
                save_game(self.player, self.world, self.playtime)
                return "quit"
            return ""

        # Furnace UI
        if self.furnace_ui.open:
            if self.furnace_ui.handle_event(event, self.player.inventory):
                return ""

        # Crafting UI
        if self.crafting_ui.open:
            if self.crafting_ui.handle_event(event, self.player.inventory):
                return ""

        # Debug menu
        if self.debug_menu.open:
            if self.debug_menu.handle_event(event, self.player.inventory):
                return ""

        # Chest UI
        if self.chest_ui.open:
            if self.chest_ui.handle_event(event): return ""
            if event.type == pygame.KEYDOWN and event.key == sett.key("inventory"):
                self.chest_ui.close(); return ""

        # Inventory UI
        if self.inv_ui.open:
            if self.inv_ui.handle_click(event): return ""
            if event.type == pygame.KEYDOWN and event.key == sett.key("inventory"):
                self.inv_ui.toggle(); return ""

        # Keyboard
        if event.type == pygame.KEYDOWN:
            k = event.key

            if k == sett.key("debug_menu"):
                self.debug_menu.toggle(); return ""

            # B – crafting (survival/hardcore) or item browser (creative)
            if k == pygame.K_b:
                if self.world.game_mode == MODE_CREATIVE:
                    self._creative_browser_open = not self._creative_browser_open
                elif not self.chest_ui.open:
                    self.crafting_ui.toggle()
                    if self.inv_ui.open:
                        self.inv_ui.toggle()
                return ""

            if k == sett.key("inventory"):
                if self.chest_ui.open:
                    self.chest_ui.close()
                elif self.debug_menu.open:
                    self.debug_menu.toggle()
                elif (chest := self._nearest_chest()):
                    self.chest_ui.open_chest(chest, self.player.inventory)
                    if self.inv_ui.open: self.inv_ui.toggle()
                elif self.world.is_near_water(self.player.px, self.player.py):
                    old = self.player.water
                    self.player.drink(WATER_REFILL_AMOUNT)
                    gained = int(self.player.water - old)
                    if gained > 0:
                        self.hud.push_message(
                            f"Napiłeś się  +{gained} wody", WATER_COLOR)
                    else:
                        self.hud.push_message("Woda pełna!", WATER_COLOR, 1.0)
                else:
                    self.inv_ui.toggle()
                return ""

            # Hotbar 1-9 via rebindable keys
            for i, hk in enumerate(sett.hotbar_keys()):
                if hk and k == hk:
                    self.player.inventory.selected_hotbar = i
                    return ""

            if k == sett.key("use_item"):
                self._use_item(); return ""

        # Mousewheel → hotbar (only when no UI open)
        if event.type == pygame.MOUSEWHEEL:
            if not self.inv_ui.open and not self.chest_ui.open and not self.debug_menu.open:
                idx = (self.player.inventory.selected_hotbar - event.y) % 9
                self.player.inventory.selected_hotbar = idx
            return ""

        # Right click: hotbar first, then world placement
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            if not self.inv_ui.open and not self.chest_ui.open \
                    and not self.paused and not self.crafting_ui.open:
                if self._right_click_hotbar(event.pos):
                    return ""           # consumed by hotbar (eat food)
                self._world_right_click()   # try to place block
                return ""

        # Left click on world
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not self.inv_ui.open and not self.chest_ui.open \
                    and not self.paused and not self.debug_menu.open \
                    and not self.crafting_ui.open:
                self._world_click()

        return ""

    def _right_click_hotbar(self, pos) -> bool:
        """Right-click hotbar slot → eat food or drink water flask."""
        for i, r in enumerate(self._hotbar_rects):
            if r.collidepoint(pos):
                stack = self.player.inventory.slots[i]
                if stack:
                    d = stack.definition
                    msgs = []
                    consumed = False
                    if d and d.food_value != 0:
                        if d.food_value > 0:
                            self.player.eat(d.food_value)
                            msgs.append(f"+{d.food_value} jedzenie")
                        else:
                            # Negative food value (e.g. toxic_mushroom)
                            self.player.hunger = max(0.0, self.player.hunger + d.food_value)
                            msgs.append(f"{d.food_value} jedzenie")
                        consumed = True
                        # Toxic effect: damage HP
                        if d.toxic:
                            self.player.take_damage(15)
                            msgs.append("-15 HP (trucizna!)")
                    if d and d.water_value > 0:
                        self.player.drink(d.water_value)
                        msgs.append(f"+{d.water_value} woda")
                        consumed = True
                    if d and d.hp_value > 0:
                        self.player.hp = min(self.player.max_hp,
                                            self.player.hp + d.hp_value)
                        msgs.append(f"+{d.hp_value} HP")
                        consumed = True
                    if consumed:
                        self.player.inventory.remove_item(stack.item_id, 1)
                        col = UI_RED if (d and d.toxic) else (200,180,70)
                        self.hud.push_message(
                            f"{d.name}  " + "  ".join(msgs), col)
                        return True
                    if d and d.placeable:
                        return False   # let world right-click handle placement
                    name = d.name if d else stack.item_id
                    self.hud.push_message(f"{name} – brak efektu", UI_TEXT_DIM, 1.2)
                    return True
        return False

    def _world_right_click(self):
        """Right-click world: eat/drink food, use hoe, plant seeds, or place a block."""
        stack = self.player.inventory.get_hotbar_slot()
        if not stack:
            return
        tool = stack.definition
        if not tool:
            return
        tx, ty = self._screen_to_tile()
        dist   = self._dist(tx, ty)
        # Hoe: till grass/dirt → farmland
        if tool.hoe_power > 0 and dist <= PLACE_RANGE:
            if self.world.hoe_tile(tx, ty):
                self._effects.append(HitEffect(tx, ty, (160, 120, 60), 0.3))
                self.hud.push_message("Uprawiono pole!", (160, 130, 70), 1.5)
            return
        # Seed: plant on farmland
        if tool.seed_type and dist <= PLACE_RANGE:
            if self.world.plant_seed(tx, ty, stack.item_id):
                self.player.inventory.remove_item(stack.item_id, 1)
                self._effects.append(HitEffect(tx, ty, (80, 200, 80), 0.3))
                self.hud.push_message(f"Posadzono {tool.name}", (90, 200, 90), 1.5)
            else:
                tile = self.world.get_tile(tx, ty)
                if tile != TILE_FARMLAND:
                    self.hud.push_message("Sadź na uprawionej ziemi!", UI_RED, 1.5)
                else:
                    self.hud.push_message("To miejsce jest już zajęte!", UI_RED, 1.2)
            return
        # Food / drink: right-click anywhere in the world to consume
        if not tool.placeable and (tool.food_value > 0 or tool.water_value > 0):
            self._use_item()
            return
        if not tool.placeable:
            return
        if dist > PLACE_RANGE:
            return
        # Prevent placing on tile occupied by player
        if tx == self.player.tile_x() and ty == self.player.tile_y():
            self.hud.push_message("Nie możesz postawić tu gdzie stoisz!", UI_RED, 1.2)
            return
        tile = self.world.get_tile(tx, ty)
        # wood_floor can be placed on grass/dirt/sand/path/snow/stump
        _floor_ok = {TILE_GRASS, TILE_DIRT, TILE_SAND, TILE_SNOW}
        if tool.place_tile == TILE_WOOD_FLOOR:
            from constants import TILE_STUMP, TILE_PATH
            _floor_ok |= {TILE_STUMP, TILE_PATH}
            if tile not in _floor_ok:
                self.hud.push_message("Deski tylko na trawie, piasku lub śniegu!", UI_RED, 1.2)
                return
        elif tile not in PLACEABLE_ON:
            self.hud.push_message("Tu nie można postawić!", UI_RED, 1.2)
            return
        stack = self.player.inventory.get_hotbar_slot()
        if not stack or stack.count == 0:
            return
        self.world.place_block(tx, ty, tool.place_tile)
        self.player.inventory.remove_item(tool.item_id, 1)
        self._effects.append(HitEffect(tx, ty, (100, 220, 120), 0.35))
        self.hud.push_message(f"Postawiono {tool.name}", (120,210,120), 1.5)

    def _world_click(self):
        tx, ty = self._screen_to_tile()
        tile   = self.world.get_tile(tx, ty)
        dist   = self._dist(tx, ty)

        # Player-placed blocks (LPM interaction)
        if (tx, ty) in self.world.placed_tiles and dist < PLACE_RANGE:
            # Crafting table: open crafting UI
            if tile == TILE_CRAFTING_TABLE:
                self.crafting_ui.open = True
                if self.inv_ui.open: self.inv_ui.toggle()
                return
            # Player-placed chest: open if non-empty, pick up if empty (needs stone tool)
            if tile == TILE_CHEST:
                chest = self.world.get_chest(tx, ty)
                if chest and any(s is not None for s in chest.slots):
                    self.chest_ui.open_chest(chest, self.player.inventory)
                    if self.inv_ui.open: self.inv_ui.toggle()
                    return
                if chest:
                    # Chest is empty – need stone_axe or stone_pickaxe to pick up
                    tool = self._active_tool()
                    has_stone_tool = (tool and tool.item_id in ("stone_axe", "stone_pickaxe"))
                    if has_stone_tool:
                        item_id = self.world.destroy_placed(tx, ty)
                        if item_id:
                            self.player.inventory.add_item(item_id, 1)
                            from items import get_item as _gi
                            name = _gi(item_id).name if _gi(item_id) else item_id
                            self.hud.push_message(f"+1 {name}", (200,200,100))
                            self._effects.append(HitEffect(tx, ty, (200,170,70), 0.3))
                    else:
                        self.hud.push_message("Potrzebujesz kamiennej siekiery/kilofa!", (220,160,60), 2.0)
                    return
            # Destroy all other placed blocks
            item_id = self.world.destroy_placed(tx, ty)
            if item_id:
                self.player.inventory.add_item(item_id, 1)
                from items import get_item as _gi
                name = _gi(item_id).name if _gi(item_id) else item_id
                self.hud.push_message(f"+1 {name}", (200,200,100))
                self._effects.append(HitEffect(tx, ty, (200,170,70), 0.3))
            return

        if tile == TILE_FURNACE and dist < INTERACT_RANGE:
            furnace = self.world.get_furnace(tx, ty)
            if furnace:
                self.furnace_ui.open_furnace(furnace)
                if self.inv_ui.open: self.inv_ui.toggle()
            return

        if tile in CROP_TILES and dist < INTERACT_RANGE:
            item_id = self.world.harvest_crop(tx, ty)
            if item_id:
                self.player.inventory.add_item(item_id, self.world._rng.randint(1, 3))
                from items import get_item as _gi4
                name = _gi4(item_id).name if _gi4(item_id) else item_id
                self._effects.append(HitEffect(tx, ty, (90, 210, 90)))
                self.hud.push_message(f"+{name}", (90, 210, 90))
            else:
                self.hud.push_message("Jeszcze nie dojrzało!", (160, 200, 100), 1.2)
            return

        if tile == TILE_CHEST and dist < INTERACT_RANGE:
            chest = self.world.get_chest(tx, ty)
            if chest:
                if any(s is not None for s in chest.slots):
                    self.chest_ui.open_chest(chest, self.player.inventory)
                    if self.inv_ui.open: self.inv_ui.toggle()
                else:
                    # Empty world-gen chest – pick up with stone/iron tool
                    tool = self._active_tool()
                    _pick_ids = ("stone_axe", "stone_pickaxe", "iron_axe", "iron_pickaxe")
                    if tool and tool.item_id in _pick_ids:
                        self.world.chests.pop((tx, ty), None)
                        original = self.world.floor_tiles.pop((tx, ty), TILE_GRASS)
                        self.world.set_tile(tx, ty, original)
                        self.world.placed_tiles.discard((tx, ty))
                        self.player.inventory.add_item("chest_item", 1)
                        self.hud.push_message("+1 Skrzynia", (200, 200, 100))
                        self._effects.append(HitEffect(tx, ty, (200, 170, 70), 0.3))
                    else:
                        self.hud.push_message("Skrzynia pusta – potrzebujesz kamiennej siekiery!", (220, 160, 60), 2.0)

        elif tile == TILE_TREE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.chop_power:
                wood = self.world.chop_tree(tx, ty, tool.chop_power)
                self._effects.append(HitEffect(tx, ty, (220,140,30)))
                if wood:
                    self.player.inventory.add_item("wood", wood)
                    self.hud.push_message(f"+{wood} drewno", (195,150,60))
                else:
                    hp = self.world.get_tree_hp(tx, ty)
                    self.hud.push_message(f"Drzewo: {hp} HP", (195,150,60), 0.8)
            else:
                self.hud.push_message("Potrzebujesz siekiery!", UI_RED, 1.5)

        elif tile == TILE_APPLE_TREE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.chop_power:
                drops = self.world.chop_apple_tree(tx, ty, tool.chop_power)
                self._effects.append(HitEffect(tx, ty, (210,100,40)))
                if drops:
                    if drops.get("wood"):
                        self.player.inventory.add_item("wood", drops["wood"])
                    if drops.get("apple"):
                        self.player.inventory.add_item("apple", drops["apple"])
                    self.hud.push_message(
                        f"+{drops.get('wood',0)} drewno  +{drops.get('apple',0)} jabłko",
                        (210,100,40))
                else:
                    hp = self.world.get_tree_hp(tx, ty)
                    self.hud.push_message(f"Jabłoń: {hp} HP", (210,100,40), 0.8)
            else:
                self.hud.push_message("Potrzebujesz siekiery!", UI_RED, 1.5)

        elif tile == TILE_STONE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.mine_power:
                stones = self.world.mine_stone(tx, ty, tool.mine_power)
                self._effects.append(HitEffect(tx, ty, (155,158,178)))
                if stones:
                    self.player.inventory.add_item("stone", stones)
                    self.hud.push_message(f"+{stones} kamień", (150,155,170))
                else:
                    hp = self.world.get_stone_hp(tx, ty)
                    self.hud.push_message(f"Kamień: {hp} HP", (150,155,170), 0.8)
            else:
                self.hud.push_message("Potrzebujesz kilofa!", UI_RED, 1.5)

        elif tile == TILE_COAL_ORE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.mine_power:
                item_id, count = self.world.mine_ore(tx, ty, tool.mine_power)
                self._effects.append(HitEffect(tx, ty, (60,60,80)))
                if count:
                    self.player.inventory.add_item(item_id, count)
                    self.hud.push_message(f"+{count} węgiel", (80,80,100))
                else:
                    hp = self.world.get_ore_hp(tx, ty)
                    self.hud.push_message(f"Węgiel: {hp} HP", (80,80,100), 0.8)
            else:
                self.hud.push_message("Potrzebujesz kilofa!", UI_RED, 1.5)

        elif tile == TILE_IRON_ORE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.mine_power:
                item_id, count = self.world.mine_ore(tx, ty, tool.mine_power)
                self._effects.append(HitEffect(tx, ty, (160,90,40)))
                if count:
                    self.player.inventory.add_item(item_id, count)
                    self.hud.push_message(f"+{count} ruda żelaza", (180,100,50))
                else:
                    hp = self.world.get_ore_hp(tx, ty)
                    self.hud.push_message(f"Ruda żelaza: {hp} HP", (180,100,50), 0.8)
            else:
                self.hud.push_message("Potrzebujesz kilofa!", UI_RED, 1.5)

        elif tile == TILE_GOLD_ORE and dist < CHOP_RANGE:
            tool = self._active_tool()
            if tool and tool.mine_power:
                item_id, count = self.world.mine_ore(tx, ty, tool.mine_power)
                self._effects.append(HitEffect(tx, ty, (200, 175, 20)))
                if count:
                    self.player.inventory.add_item(item_id, count)
                    self.hud.push_message(f"+{count} złota ruda", (210,185,30))
                else:
                    hp = self.world.get_ore_hp(tx, ty)
                    self.hud.push_message(f"Złota ruda: {hp} HP", (210,185,30), 0.8)
            else:
                self.hud.push_message("Potrzebujesz kilofa!", UI_RED, 1.5)

        elif tile == TILE_BERRY_BUSH and dist < INTERACT_RANGE:
            count = self.world.harvest_bush(tx, ty)
            if count:
                self.player.inventory.add_item("berry", count)
                self._effects.append(HitEffect(tx, ty, (220,60,80)))
                self.hud.push_message(f"+{count} jagody", (220,60,80))

        elif tile == TILE_MUSHROOM_PATCH and dist < INTERACT_RANGE:
            item_id, count = self.world.harvest_mushroom_patch(tx, ty)
            if count:
                self.player.inventory.add_item(item_id, count)
                from items import get_item as _gi2
                name = _gi2(item_id).name if _gi2(item_id) else item_id
                color = (180,60,180) if item_id == "toxic_mushroom" else (180,130,70)
                self._effects.append(HitEffect(tx, ty, color))
                self.hud.push_message(f"+{count} {name}", color)

        elif tile == TILE_GRAVESTONE and dist < INTERACT_RANGE:
            items_data = self.world.collect_gravestone(tx, ty)
            if items_data:
                from items import ItemStack as IS2
                restored = 0
                for d in items_data:
                    try:
                        stack = IS2.from_dict(d)
                        self.player.inventory.add_item(stack.item_id, stack.count)
                        restored += 1
                    except Exception:
                        pass
                self._effects.append(HitEffect(tx, ty, (150,150,170)))
                self.hud.push_message(f"Odebrano ekwipunek z nagrobka ({restored} stacków)!", (180,180,200), 2.5)

    def _use_item(self):
        """F-key use: eat food, drink water, or place block."""
        stack = self.player.inventory.get_hotbar_slot()
        if not stack:
            return
        d = stack.definition
        if not d:
            return
        msgs = []
        consumed = False
        if d.food_value != 0:
            if d.food_value > 0:
                self.player.eat(d.food_value)
                msgs.append(f"+{d.food_value} jedzenie")
            else:
                self.player.hunger = max(0.0, self.player.hunger + d.food_value)
                msgs.append(f"{d.food_value} jedzenie")
            consumed = True
            if d.toxic:
                self.player.take_damage(15)
                msgs.append("-15 HP (trucizna!)")
        if d.water_value > 0:
            self.player.drink(d.water_value)
            msgs.append(f"+{d.water_value} woda")
            consumed = True
        if d.hp_value > 0:
            self.player.hp = min(self.player.max_hp, self.player.hp + d.hp_value)
            msgs.append(f"+{d.hp_value} HP")
            consumed = True
        if consumed:
            self.player.inventory.remove_item(stack.item_id, 1)
            col = UI_RED if d.toxic else (200,185,70)
            self.hud.push_message(f"{d.name}  " + "  ".join(msgs), col)
            return
        if d.placeable:
            # Place in front of player (tile directly below cursor or player facing)
            tx = self.player.tile_x()
            ty = self.player.tile_y() + 1
            if self.world.get_tile(tx, ty) in PLACEABLE_ON:
                self.world.place_block(tx, ty, d.place_tile)
                self.player.inventory.remove_item(d.item_id, 1)
                self.hud.push_message(f"Postawiono {d.name}", (120,210,120), 1.5)

    # ── draw (two surfaces) ───────────────────────────────────────────────────

    def draw_world(self, render_surf: pygame.Surface):
        """Draws world+player to the render surface (640×360)."""
        self.world.draw(render_surf, self.cam_x, self.cam_y,
                        render_surf.get_width(), render_surf.get_height())
        for eff in self._effects:
            eff.draw(render_surf, self.cam_x, self.cam_y)
        # Night overlay
        night_a = self._compute_night_alpha()
        if night_a > 0:
            self._draw_night_overlay(render_surf, night_a)
        self._draw_cursor_tile(render_surf)
        self.player.draw(render_surf, self.cam_x, self.cam_y)
        self._draw_held_item(render_surf)

    def _compute_night_alpha(self) -> int:
        dt = self.day_time
        if 0.28 <= dt <= 0.72:
            return 0          # full day – no overlay
        elif dt < 0.12 or dt > 0.88:
            return 165        # deep night
        elif dt < 0.28:
            t = (dt - 0.12) / 0.16
            return int(165 * (1.0 - t))  # dawn
        else:
            t = (dt - 0.72) / 0.16
            return int(165 * t)           # dusk

    def _draw_night_overlay(self, surf: pygame.Surface, alpha: int):
        W, H = surf.get_width(), surf.get_height()
        # Stars (pre-compute once)
        if not self._star_positions:
            rng = _rnd.Random(self.world.seed ^ 0xDEAD)
            self._star_positions = [
                (rng.randint(0, W - 1), rng.randint(0, H * 2 // 3),
                 rng.randint(140, 255))
                for _ in range(90)
            ]
        # Dark blue overlay
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((0, 5, 30, alpha))
        surf.blit(ov, (0, 0))
        # Stars appear as night deepens
        if alpha > 60:
            star_a = min(255, (alpha - 60) * 3)
            for sx, sy, bright in self._star_positions:
                sc = pygame.Surface((2, 2), pygame.SRCALPHA)
                sc.fill((bright, bright, bright, star_a))
                surf.blit(sc, (sx, sy))

    def _draw_held_item(self, surf: pygame.Surface):
        stack = self.player.inventory.get_hotbar_slot()
        if not stack:
            return
        icon = get_item_sprite(stack.item_id)
        small = pygame.transform.scale(icon, (13, 13))
        walk = self.player._anim_frame
        arm_bob = [0, 1, 0, -1][walk % 4]
        cx = int(self.player.px - self.cam_x)
        cy = int(self.player.py - self.cam_y)
        surf.blit(small, (cx + 9, cy + 2 - arm_bob))

    def draw_ui(self, screen_surf: pygame.Surface, fps: float):
        """Draws all UI elements to the full-res screen surface."""
        self._fonts()
        sw, sh = screen_surf.get_size()

        self.hud._show_fps    = sett.show_fps
        self.hud._show_pos    = sett.show_coords
        self.hud.draw(screen_surf, self.player, fps, sw, sh, self.temperature)
        self._draw_hotbar(screen_surf, sw, sh)
        self._draw_interaction_hint(screen_surf, sw, sh)
        self._draw_controls_hint(screen_surf, sw, sh)

        if self.inv_ui.open:
            self.inv_ui.draw_inventory(screen_surf, sw, sh)
        if self.chest_ui.open:
            self.chest_ui.draw(screen_surf, sw, sh)
        if self.crafting_ui.open:
            self.crafting_ui.draw(screen_surf, self.player.inventory, sw, sh)
        if self.furnace_ui.open:
            self.furnace_ui.draw(screen_surf, sw, sh)
        if self.debug_menu.open:
            self.debug_menu.draw(screen_surf)
        if self._creative_browser_open and self.world.game_mode == MODE_CREATIVE:
            self._draw_creative_browser(screen_surf, sw, sh)
        if self.paused:
            self.pause_menu.draw(screen_surf)

    # ── cursor highlight (drawn in render space) ──────────────────────────────

    def _draw_cursor_tile(self, surf):
        if not self._cursor_info: return
        tx, ty, color, _ = self._cursor_info
        sx = tx * TILE_SIZE - int(self.cam_x)
        sy = ty * TILE_SIZE - int(self.cam_y)
        ov = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        ov.fill((*color, 50))
        surf.blit(ov, (sx, sy))
        pygame.draw.rect(surf, (*color, 230), (sx, sy, TILE_SIZE, TILE_SIZE), 2)

    # ── hotbar (screen space) ─────────────────────────────────────────────────

    def _draw_hotbar(self, surf, sw, sh):
        if not hasattr(self, "_hb_font"):
            self._hb_font    = pygame.font.SysFont("Consolas", 13, bold=True)
            self._hb_font_sm = pygame.font.SysFont("Consolas", 11)
        font    = self._hb_font
        font_sm = self._hb_font_sm

        cols    = HOTBAR_SLOTS
        total_w = cols * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 14
        hx      = (sw - total_w) // 2
        hy      = sh - SLOT_SIZE - 16

        bg = pygame.Surface((total_w + 2, SLOT_SIZE + 14), pygame.SRCALPHA)
        bg.fill((12, 12, 24, 215))
        surf.blit(bg, (hx-7, hy-7))
        pygame.draw.rect(surf, UI_BORDER, (hx-7, hy-7, total_w+2, SLOT_SIZE+14), 2, border_radius=8)

        mx, my = pygame.mouse.get_pos()
        inv = self.player.inventory
        self._hotbar_rects = []
        for i in range(cols):
            rx = hx + i * (SLOT_SIZE + SLOT_PAD)
            r  = pygame.Rect(rx, hy, SLOT_SIZE, SLOT_SIZE)
            self._hotbar_rects.append(r)
            sel= (i == inv.selected_hotbar)
            hov= r.collidepoint(mx, my)
            bg_c = UI_ACCENT_DARK if sel else (UI_PANEL_LIGHT if hov else UI_PANEL)
            pygame.draw.rect(surf, bg_c, r, border_radius=5)
            pygame.draw.rect(surf,
                             UI_ACCENT if sel else (UI_BORDER_BRIGHT if hov else UI_BORDER),
                             r, 2, border_radius=5)
            if sel:
                # top glow line
                pygame.draw.line(surf, UI_ACCENT, (rx+2, hy-1), (rx+SLOT_SIZE-2, hy-1), 2)

            stack = inv.slots[i]
            if stack:
                icon = get_item_sprite(stack.item_id)
                sx2 = rx + (SLOT_SIZE - icon.get_width())  // 2
                sy2 = hy + (SLOT_SIZE - icon.get_height()) // 2
                surf.blit(icon, (sx2, sy2))
                if stack.count > 1:
                    cnt = font_sm.render(str(stack.count), True, (255,255,255))
                    surf.blit(cnt, (r.right - cnt.get_width()-3, r.bottom-cnt.get_height()-2))

            # Key label
            hk = sett.hotbar_keys()[i]
            key_lbl = font_sm.render(
                pygame.key.name(hk).upper() if hk else "?", True,
                UI_ACCENT if sel else (200,200,220))
            surf.blit(key_lbl, (rx+3, hy+3))

    # ── hints ─────────────────────────────────────────────────────────────────

    def _draw_interaction_hint(self, surf, sw, sh):
        if not self._cursor_info: return
        _, _, _, hint_text = self._cursor_info
        t = self._font.render(hint_text, True, UI_ACCENT)
        bx = sw//2 - t.get_width()//2
        by = sh - SLOT_SIZE - 55
        bg = pygame.Surface((t.get_width()+18, t.get_height()+8), pygame.SRCALPHA)
        bg.fill((10, 10, 22, 210))
        surf.blit(bg, (bx-9, by-4))
        surf.blit(t, (bx, by))

    def _draw_controls_hint(self, surf, sw, sh):
        inv_key  = pygame.key.name(sett.key("inventory")).upper()
        use_key  = pygame.key.name(sett.key("use_item")).upper()
        dbg_key  = pygame.key.name(sett.key("debug_menu")).upper()
        lines = [
            "WASD – ruch",
            f"{inv_key} przy wodzie – napij sie",
            f"{inv_key} – ekwipunek / skrzynka",
            "PPM – postaw blok",
            "LPM – interakcja / zniszcz",
            f"Scroll / 1-9 – hotbar",
            f"{use_key} – uzyj  {dbg_key} – debug",
            "ESC – pauza",
        ]
        if self.world.game_mode == MODE_CREATIVE:
            lines.append("B – przeglądarka przedmiotow")
        else:
            lines.append("B – rzemioslo")
        cy2 = sh - 16
        for line in reversed(lines):
            t = self._font_sm.render(line, True, UI_TEXT_DIM)
            surf.blit(t, (sw - t.get_width() - 8, cy2))
            cy2 -= 14

    # ── Creative browser ──────────────────────────────────────────────────────

    def _draw_creative_browser(self, surf, sw, sh):
        """Draw the creative mode item browser panel."""
        self._fonts()
        from items import ITEMS
        from sprites import get_item_sprite

        item_ids = list(ITEMS.keys())
        COLS = 8
        SZ2  = 48
        PAD  = 6
        panel_w = COLS * (SZ2 + PAD) + PAD * 2 + 20
        panel_h = min(sh - 120, ((len(item_ids) // COLS + 1) * (SZ2 + PAD) + PAD * 2 + 50))
        px = (sw - panel_w) // 2
        py = (sh - panel_h) // 2

        # Dark overlay
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        surf.blit(ov, (0, 0))

        # Panel background
        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((14, 14, 28, 252))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (px, py, panel_w, panel_h), 2, border_radius=12)

        # Title
        title = self._font.render("TRYB KREATYWNY – PRZEDMIOTY  (B – zamknij)", True, UI_ACCENT)
        surf.blit(title, (px + 10, py + 8))
        pygame.draw.line(surf, UI_ACCENT, (px+10, py+28), (px+panel_w-10, py+28), 1)

        # Item grid
        mx, my = pygame.mouse.get_pos()
        content_y = py + 36
        rows_visible = (panel_h - 36) // (SZ2 + PAD)

        for idx, item_id in enumerate(item_ids):
            col = idx % COLS
            row = idx // COLS
            if row >= rows_visible:
                break
            ix = px + PAD + col * (SZ2 + PAD)
            iy = content_y + row * (SZ2 + PAD)
            r = pygame.Rect(ix, iy, SZ2, SZ2)
            hov = r.collidepoint(mx, my)
            bg_c = UI_PANEL_LIGHT if hov else UI_PANEL
            pygame.draw.rect(surf, bg_c, r, border_radius=4)
            pygame.draw.rect(surf, UI_BORDER_BRIGHT if hov else UI_BORDER, r, 1, border_radius=4)

            # Item icon
            icon = get_item_sprite(item_id)
            scaled = pygame.transform.scale(icon, (SZ2-8, SZ2-8))
            surf.blit(scaled, (ix+4, iy+4))

            # Tooltip on hover
            if hov:
                from items import get_item as _gi3
                d = _gi3(item_id)
                name = d.name if d else item_id
                tip = self._font_sm.render(f"{name} (LPM = +64)", True, UI_TEXT)
                tip_x = min(mx + 10, sw - tip.get_width() - 4)
                tip_y = min(my - 20, sh - 20)
                tip_bg = pygame.Surface((tip.get_width()+8, tip.get_height()+6), pygame.SRCALPHA)
                tip_bg.fill((10,10,22,230))
                surf.blit(tip_bg, (tip_x-4, tip_y-3))
                surf.blit(tip, (tip_x, tip_y))

                # Handle click
                if pygame.mouse.get_pressed()[0]:
                    self.player.inventory.add_item(item_id, 64)
                    self.hud.push_message(f"+64 {name}", UI_GREEN, 1.2)

    # ── end of GameSession ─────────────────────────────────────────────────────
