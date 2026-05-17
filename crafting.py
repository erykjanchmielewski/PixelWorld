"""
Crafting system: recipes + UI panel.
Open / close with 'C' (default binding handled in game.py).
"""
import pygame
from dataclasses import dataclass, field
from typing import List, Tuple, Optional

from items import get_item, ItemStack
from sprites import get_item_sprite
from constants import (
    SLOT_SIZE, SLOT_PAD,
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK,
    UI_GREEN, UI_RED, WHITE,
)

# ── Data ──────────────────────────────────────────────────────────────────────

@dataclass
class Recipe:
    output_id:    str
    output_count: int
    ingredients:  List[Tuple[str, int]]   # (item_id, count)
    category:     str = "podstawowe"

    def can_craft(self, inventory) -> bool:
        return all(inventory.count_item(iid) >= cnt
                   for iid, cnt in self.ingredients)

    def craft(self, inventory) -> bool:
        if not self.can_craft(inventory):
            return False
        for iid, cnt in self.ingredients:
            inventory.remove_item(iid, cnt)
        inventory.add_item(self.output_id, self.output_count)
        return True

    @property
    def output_name(self) -> str:
        d = get_item(self.output_id)
        return d.name if d else self.output_id


RECIPES: List[Recipe] = [
    # ── Podstawowe ────────────────────────────────────────────────────────────
    Recipe("torch",         4,  [("wood", 1)],                       "podstawowe"),
    Recipe("wood_axe",      1,  [("wood", 5)],                       "podstawowe"),
    Recipe("wood_pickaxe",  1,  [("wood", 5)],                       "podstawowe"),
    Recipe("wooden_sword",  1,  [("wood", 3)],                       "podstawowe"),
    Recipe("bow",           1,  [("wood", 3)],                       "podstawowe"),
    Recipe("arrow",         10, [("wood", 1), ("stone", 1)],         "podstawowe"),
    Recipe("water_flask",   1,  [("stone", 2)],                      "podstawowe"),
    # ── Kamień ────────────────────────────────────────────────────────────────
    Recipe("stone_sword",   1,  [("stone", 3), ("wood", 2)],         "kamień"),
    Recipe("stone_axe",     1,  [("stone", 3), ("wood", 2)],         "kamień"),
    Recipe("stone_pickaxe", 1,  [("stone", 3), ("wood", 2)],         "kamień"),
    # ── Budowanie ─────────────────────────────────────────────────────────────
    Recipe("wood_floor",     4,  [("wood", 1)],                       "budowanie"),
    Recipe("wood_wall",      4,  [("wood", 3)],                       "budowanie"),
    Recipe("stone_brick",    4,  [("stone", 4)],                      "budowanie"),
    Recipe("campfire",       1,  [("wood", 3), ("stone", 2)],         "budowanie"),
    Recipe("crafting_table", 1,  [("wood", 8)],                       "budowanie"),
    Recipe("chest_item",     1,  [("wood", 5), ("stone", 2)],         "budowanie"),
    Recipe("cooked_fish",    1,  [("fish", 1)],                       "budowanie"),
    Recipe("cooked_meat",    1,  [("raw_meat", 1)],                   "budowanie"),
    Recipe("furnace_item",   1,  [("stone", 8)],                      "budowanie"),
    # ── Rzemiosło (shovels, hoes) ────────────────────────────────────────────
    Recipe("wood_shovel",    1,  [("wood", 3)],                       "rzemiosło"),
    Recipe("stone_shovel",   1,  [("stone", 2), ("wood", 2)],         "rzemiosło"),
    Recipe("wood_hoe",       1,  [("wood", 3)],                       "rzemiosło"),
    Recipe("stone_hoe",      1,  [("stone", 2), ("wood", 2)],         "rzemiosło"),
    Recipe("bread",          1,  [("wheat", 3)],                      "rzemiosło"),
    Recipe("rope",           4,  [("wood", 2)],                       "rzemiosło"),
    Recipe("bandage",        2,  [("leather", 1)],                    "rzemiosło"),
    Recipe("herbal_medicine",1,  [("mushroom", 2), ("berry", 2)],     "rzemiosło"),
    Recipe("bolt",           8,  [("wood", 1), ("stone", 1)],         "rzemiosło"),
    Recipe("crossbow",       1,  [("wood", 5), ("rope", 2), ("iron_ingot", 1)], "rzemiosło"),
    # ── Żelazne narzędzia ───────────────────────────────────────────────────
    Recipe("iron_sword",     1,  [("iron_ingot", 2), ("wood", 1)],    "żelazo"),
    Recipe("iron_axe",       1,  [("iron_ingot", 3), ("wood", 2)],    "żelazo"),
    Recipe("iron_pickaxe",   1,  [("iron_ingot", 3), ("wood", 2)],    "żelazo"),
    Recipe("iron_shovel",    1,  [("iron_ingot", 1), ("wood", 2)],    "żelazo"),
    Recipe("iron_hoe",       1,  [("iron_ingot", 2), ("wood", 2)],    "żelazo"),
    Recipe("golden_sword",   1,  [("gold_ingot", 3), ("wood", 1)],    "żelazo"),
]

CATEGORIES = ["podstawowe", "kamień", "budowanie", "rzemiosło", "żelazo"]


# ── UI ────────────────────────────────────────────────────────────────────────

PANEL_W   = 580
PANEL_H   = 440
LIST_W    = 240
DETAIL_W  = PANEL_W - LIST_W - 3   # 337
ROW_H     = 44


class CraftingUI:
    def __init__(self):
        self.open          = False
        self._selected     = 0
        self._scroll       = 0
        self._category     = CATEGORIES[0]
        self._font_title   = None
        self._font         = None
        self._font_sm      = None
        self._panel_rect   = pygame.Rect(0, 0, PANEL_W, PANEL_H)
        self._crafted_flash = 0.0   # >0 = show "Zrobiono!" animation
        self._crafted_name  = ""

    def toggle(self):
        self.open = not self.open

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("Consolas", 16, bold=True)
            self._font       = pygame.font.SysFont("Consolas", 14, bold=True)
            self._font_sm    = pygame.font.SysFont("Consolas", 12)

    def update(self, dt: float):
        if self._crafted_flash > 0:
            self._crafted_flash = max(0.0, self._crafted_flash - dt * 2)

    def _visible_recipes(self) -> List[Recipe]:
        return [r for r in RECIPES if r.category == self._category]

    # ── drawing ───────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, inventory, sw: int, sh: int):
        if not self.open:
            return
        self._ensure_fonts()

        px = (sw - PANEL_W) // 2
        py = (sh - PANEL_H) // 2
        self._panel_rect = pygame.Rect(px, py, PANEL_W, PANEL_H)

        # Main panel bg
        bg = pygame.Surface((PANEL_W, PANEL_H), pygame.SRCALPHA)
        bg.fill((14, 14, 26, 248))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, self._panel_rect, 2, border_radius=10)

        # Title bar
        pygame.draw.rect(surf, (22, 22, 40), (px, py, PANEL_W, 36), border_radius=10)
        t = self._font_title.render("RZEMIOSŁO", True, UI_ACCENT)
        surf.blit(t, (px + PANEL_W//2 - t.get_width()//2, py + 10))
        esc = self._font_sm.render("[C / ESC – zamknij]", True, UI_TEXT_DIM)
        surf.blit(esc, (px + PANEL_W - esc.get_width() - 10, py + 13))

        # Category tabs
        tab_y = py + 40
        tab_w = LIST_W // len(CATEGORIES)
        for i, cat in enumerate(CATEGORIES):
            tx2 = px + i * tab_w
            active = (cat == self._category)
            color  = UI_ACCENT_DARK if active else UI_PANEL
            pygame.draw.rect(surf, color, (tx2, tab_y, tab_w, 26), border_radius=4)
            pygame.draw.rect(surf, UI_ACCENT if active else UI_BORDER,
                             (tx2, tab_y, tab_w, 26), 1, border_radius=4)
            lt = self._font_sm.render(cat.upper(), True,
                                      WHITE if active else UI_TEXT_DIM)
            surf.blit(lt, (tx2 + tab_w//2 - lt.get_width()//2, tab_y + 6))

        # Divider between list and detail
        div_x = px + LIST_W
        pygame.draw.line(surf, UI_BORDER, (div_x, py+36), (div_x, py+PANEL_H), 1)

        # Recipe list
        list_rect = pygame.Rect(px, py + 68, LIST_W, PANEL_H - 70)
        surf.set_clip(list_rect)
        self._draw_recipe_list(surf, inventory, px, py + 68)
        surf.set_clip(None)

        # Detail panel
        self._draw_detail(surf, inventory, px + LIST_W + 2, py + 36, DETAIL_W, PANEL_H - 38)

        # Crafted flash
        if self._crafted_flash > 0:
            alpha = int(self._crafted_flash * 255)
            ft = self._font_title.render(f"✓ Zrobiono: {self._crafted_name}!", True, UI_GREEN)
            ft.set_alpha(alpha)
            surf.blit(ft, (px + PANEL_W//2 - ft.get_width()//2, py + PANEL_H - 30))

    def _draw_recipe_list(self, surf, inventory, ox, oy):
        recipes = self._visible_recipes()
        mx, my  = pygame.mouse.get_pos()

        for i, recipe in enumerate(recipes):
            row_y   = oy + i * ROW_H - self._scroll * ROW_H
            if row_y < oy - ROW_H or row_y > oy + PANEL_H:
                continue

            r_rect   = pygame.Rect(ox + 2, row_y, LIST_W - 4, ROW_H - 2)
            craftable= recipe.can_craft(inventory)
            selected = (i == self._selected)
            hovered  = r_rect.collidepoint(mx, my)

            bg_c = UI_ACCENT_DARK if selected else (UI_PANEL_LIGHT if hovered else UI_PANEL)
            pygame.draw.rect(surf, bg_c, r_rect, border_radius=4)
            if selected:
                pygame.draw.rect(surf, UI_ACCENT, r_rect, 2, border_radius=4)

            # Item icon
            icon = get_item_sprite(recipe.output_id)
            surf.blit(icon, (ox + 6, row_y + (ROW_H - 2 - icon.get_height()) // 2))

            # Name
            name_c = UI_TEXT if craftable else UI_TEXT_DIM
            name   = self._font_sm.render(recipe.output_name, True, name_c)
            surf.blit(name, (ox + 32, row_y + 6))

            # Output count
            if recipe.output_count > 1:
                cnt = self._font_sm.render(f"×{recipe.output_count}", True, UI_ACCENT)
                surf.blit(cnt, (ox + 32, row_y + 22))

            # Craftable dot
            dot_c = UI_GREEN if craftable else (180, 50, 50)
            pygame.draw.circle(surf, dot_c,
                               (ox + LIST_W - 14, row_y + ROW_H//2), 5)

    def _draw_detail(self, surf, inventory, ox, oy, w, h):
        recipes = self._visible_recipes()
        if not recipes:
            return

        self._selected = min(self._selected, len(recipes) - 1)
        recipe = recipes[self._selected]
        craftable = recipe.can_craft(inventory)
        mx, my = pygame.mouse.get_pos()

        # Recipe name + icon
        icon = get_item_sprite(recipe.output_id)
        big_icon = pygame.transform.scale(icon, (40, 40))
        surf.blit(big_icon, (ox + 14, oy + 14))
        name = self._font.render(recipe.output_name, True, UI_ACCENT)
        surf.blit(name, (ox + 62, oy + 18))
        if recipe.output_count > 1:
            cnt = self._font_sm.render(f"Wynik: {recipe.output_count}×", True, UI_TEXT_DIM)
            surf.blit(cnt, (ox + 62, oy + 36))

        # Separator
        pygame.draw.line(surf, UI_BORDER, (ox+10, oy+62), (ox+w-10, oy+62), 1)

        # Ingredients
        t = self._font_sm.render("Składniki:", True, UI_TEXT_DIM)
        surf.blit(t, (ox + 14, oy + 68))

        iy = oy + 88
        for (iid, need) in recipe.ingredients:
            have      = inventory.count_item(iid)
            ok        = have >= need
            idef      = get_item(iid)
            iname     = idef.name if idef else iid
            iicon     = get_item_sprite(iid)
            surf.blit(iicon, (ox + 14, iy))
            label = self._font_sm.render(f"{iname}", True, UI_TEXT)
            surf.blit(label, (ox + 38, iy + 2))
            cnt_s = self._font_sm.render(
                f"{have}/{need}", True, UI_GREEN if ok else UI_RED)
            surf.blit(cnt_s, (ox + w - cnt_s.get_width() - 16, iy + 2))
            iy += 26

        # Craft button
        btn_w, btn_h = 140, 42
        btn_x = ox + w//2 - btn_w//2
        btn_y = oy + h - 60
        btn_r = pygame.Rect(btn_x, btn_y, btn_w, btn_h)
        hov   = btn_r.collidepoint(mx, my)
        if craftable:
            bg_c  = UI_ACCENT if hov else UI_ACCENT_DARK
            bdr_c = (255, 210, 80)
        else:
            bg_c  = (45, 35, 35)
            bdr_c = (100, 60, 60)
        pygame.draw.rect(surf, bg_c,  btn_r, border_radius=7)
        pygame.draw.rect(surf, bdr_c, btn_r, 2, border_radius=7)
        if craftable and hov:
            sheen = pygame.Surface((btn_w, btn_h//2), pygame.SRCALPHA)
            sheen.fill((255, 255, 255, 30))
            surf.blit(sheen, (btn_x, btn_y))
        lbl = self._font.render("STWÓRZ" if craftable else "BRAKUJE",
                                True, WHITE if craftable else (150, 80, 80))
        surf.blit(lbl, (btn_x + btn_w//2 - lbl.get_width()//2,
                        btn_y + btn_h//2 - lbl.get_height()//2))
        self._btn_rect = btn_r

    # ── events ────────────────────────────────────────────────────────────────

    def handle_event(self, event, inventory) -> bool:
        if not self.open:
            return False

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open = False
                return True
            # Arrow keys to navigate list
            recipes = self._visible_recipes()
            if event.key == pygame.K_DOWN:
                self._selected = min(self._selected + 1, len(recipes) - 1)
                return True
            if event.key == pygame.K_UP:
                self._selected = max(self._selected - 1, 0)
                return True
            if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                self._try_craft(recipes, inventory)
                return True

        if event.type == pygame.MOUSEWHEEL:
            if self._panel_rect.collidepoint(pygame.mouse.get_pos()):
                recipes = self._visible_recipes()
                self._scroll = max(0, min(
                    max(0, len(recipes) - 8),
                    self._scroll - event.y
                ))
                return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if not self._panel_rect.collidepoint(mx, my):
                self.open = False
                return True

            # Category tab click
            px = self._panel_rect.x
            py = self._panel_rect.y
            tab_y = py + 40
            tab_w = LIST_W // len(CATEGORIES)
            for i, cat in enumerate(CATEGORIES):
                tab_r = pygame.Rect(px + i*tab_w, tab_y, tab_w, 26)
                if tab_r.collidepoint(mx, my):
                    self._category = cat
                    self._selected = 0
                    self._scroll   = 0
                    return True

            # Recipe list click
            list_ox = px
            list_oy = py + 68
            recipes = self._visible_recipes()
            for i in range(len(recipes)):
                row_y = list_oy + i*ROW_H - self._scroll*ROW_H
                r_rect= pygame.Rect(list_ox+2, row_y, LIST_W-4, ROW_H-2)
                if r_rect.collidepoint(mx, my):
                    self._selected = i
                    return True

            # Craft button click
            if hasattr(self, "_btn_rect") and self._btn_rect.collidepoint(mx, my):
                self._try_craft(recipes, inventory)
                return True

        return False

    def _try_craft(self, recipes, inventory):
        if 0 <= self._selected < len(recipes):
            recipe = recipes[self._selected]
            if recipe.craft(inventory):
                self._crafted_flash = 1.0
                self._crafted_name  = recipe.output_name
