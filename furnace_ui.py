"""Furnace UI – smelting interface (input / fuel / output + progress bar)."""
import pygame
from constants import (
    SLOT_SIZE, SLOT_PAD,
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK,
    UI_GREEN, UI_RED, WHITE, SMELT_RECIPES,
)
from sprites import get_item_sprite
from items import get_item, ItemStack

PANEL_W = 360
PANEL_H = 300


class FurnaceUI:
    def __init__(self):
        self.open    = False
        self.furnace = None       # Furnace object from world
        self._panel  = pygame.Rect(0, 0, PANEL_W, PANEL_H)
        self._font   = None
        self._font_sm= None
        # Rects for click-detection (set in draw)
        self._input_rect  = pygame.Rect(0,0,0,0)
        self._fuel_rect   = pygame.Rect(0,0,0,0)
        self._output_rect = pygame.Rect(0,0,0,0)
        self._dragging    = None   # 'input'|'fuel'|'output' while holding

    def _fonts(self):
        if not self._font:
            self._font    = pygame.font.SysFont("Consolas", 15, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 12)

    def open_furnace(self, furnace):
        self.furnace = furnace
        self.open    = True

    def close(self):
        self.open    = False
        self.furnace = None

    # ── drawing ───────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface, sw: int, sh: int):
        if not self.open or not self.furnace:
            return
        self._fonts()
        f = self.furnace

        px = (sw - PANEL_W) // 2
        py = (sh - PANEL_H) // 2
        self._panel = pygame.Rect(px, py, PANEL_W, PANEL_H)

        # Background
        bg = pygame.Surface((PANEL_W, PANEL_H), pygame.SRCALPHA)
        bg.fill((14, 14, 26, 250))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, self._panel, 2, border_radius=10)

        # Title
        pygame.draw.rect(surf, (22, 22, 40), (px, py, PANEL_W, 34), border_radius=10)
        t = self._font.render("PIEC – WYTAPIANIE", True, UI_ACCENT)
        surf.blit(t, (px + PANEL_W//2 - t.get_width()//2, py + 10))
        esc_t = self._font_sm.render("[ESC – zamknij]", True, UI_TEXT_DIM)
        surf.blit(esc_t, (px + PANEL_W - esc_t.get_width() - 8, py + 12))
        pygame.draw.line(surf, UI_BORDER, (px+10, py+34), (px+PANEL_W-10, py+34), 1)

        SZ = SLOT_SIZE
        cx_panel = px + PANEL_W // 2
        # Input slot (top-center)
        in_x = cx_panel - SZ - 20
        in_y = py + 55
        self._input_rect = self._draw_slot(surf, in_x, in_y, f.input_slot, "Ruda")

        # Arrow / progress bar
        bar_x = in_x + SZ + 8
        bar_y = in_y + SZ//2 - 6
        bar_w = 40; bar_h = 12
        pygame.draw.rect(surf, UI_PANEL, (bar_x, bar_y, bar_w, bar_h), border_radius=3)
        filled = int(f.progress * bar_w)
        if filled > 0:
            pygame.draw.rect(surf, UI_ACCENT, (bar_x, bar_y, filled, bar_h), border_radius=3)
        pygame.draw.rect(surf, UI_BORDER, (bar_x, bar_y, bar_w, bar_h), 1, border_radius=3)
        ar = self._font_sm.render("→", True, UI_ACCENT)
        surf.blit(ar, (bar_x + bar_w//2 - ar.get_width()//2, bar_y + 1))

        # Output slot (right)
        out_x = bar_x + bar_w + 8
        out_y = in_y
        self._output_rect = self._draw_slot(surf, out_x, out_y, f.output_slot, "Wynik")

        # Fuel slot (below input)
        fuel_x = in_x
        fuel_y = in_y + SZ + 16
        self._fuel_rect = self._draw_slot(surf, fuel_x, fuel_y, f.fuel_slot, "Węgiel")

        # Fuel flame icon
        flame_x = fuel_x + SZ//2 - 4
        flame_y = fuel_y - 12
        if f.fuel_time > 0:
            pygame.draw.polygon(surf, (255, 140, 20), [(flame_x+4, flame_y),
                                (flame_x+8, flame_y+6), (flame_x+4, flame_y+5),
                                (flame_x, flame_y+6)])
            pygame.draw.polygon(surf, (255, 220, 80), [(flame_x+4, flame_y+2),
                                (flame_x+6, flame_y+5), (flame_x+4, flame_y+4),
                                (flame_x+2, flame_y+5)])
        else:
            ign = self._font_sm.render("🔥", True, UI_TEXT_DIM)
            surf.blit(ign, (flame_x-4, flame_y))

        # Fuel time bar
        if f.fuel_time > 0:
            from constants import FURNACE_FUEL_TIME
            ft_ratio = min(1.0, f.fuel_time / FURNACE_FUEL_TIME)
            fb_x = fuel_x; fb_y = fuel_y + SZ + 4; fb_w = SZ; fb_h = 6
            pygame.draw.rect(surf, UI_PANEL, (fb_x, fb_y, fb_w, fb_h), border_radius=2)
            pygame.draw.rect(surf, (240, 140, 20),
                             (fb_x, fb_y, int(ft_ratio*fb_w), fb_h), border_radius=2)
            pygame.draw.rect(surf, UI_BORDER, (fb_x, fb_y, fb_w, fb_h), 1, border_radius=2)

        # Recipe info
        recipe_out = SMELT_RECIPES.get(f.input_slot.item_id) if f.input_slot else None
        if recipe_out:
            d = get_item(recipe_out)
            rname = d.name if d else recipe_out
            rt = self._font_sm.render(f"Produkuje: {rname}", True, UI_TEXT_DIM)
            surf.blit(rt, (px + 12, py + PANEL_H - 20))
        elif f.input_slot:
            rt = self._font_sm.render("Nie można wytopić tego przedmiotu", True, UI_RED)
            surf.blit(rt, (px + 12, py + PANEL_H - 20))
        else:
            rt = self._font_sm.render("Włóż rudę i węgiel", True, UI_TEXT_DIM)
            surf.blit(rt, (px + 12, py + PANEL_H - 20))

        # Instruction
        inst = self._font_sm.render("LPM – weź/połóż  PPM – połóż 1", True, UI_TEXT_DIM)
        surf.blit(inst, (px + PANEL_W//2 - inst.get_width()//2, py + PANEL_H - 36))

    def _draw_slot(self, surf, sx, sy, stack, label: str) -> pygame.Rect:
        SZ = SLOT_SIZE
        r  = pygame.Rect(sx, sy, SZ, SZ)
        mx, my = pygame.mouse.get_pos()
        hov = r.collidepoint(mx, my)
        bg_c = UI_PANEL_LIGHT if hov else UI_PANEL
        pygame.draw.rect(surf, bg_c, r, border_radius=5)
        pygame.draw.rect(surf, UI_BORDER_BRIGHT if hov else UI_BORDER, r, 2, border_radius=5)
        lb = self._font_sm.render(label, True, UI_TEXT_DIM)
        surf.blit(lb, (sx + SZ//2 - lb.get_width()//2, sy - 14))
        if stack:
            icon = get_item_sprite(stack.item_id)
            surf.blit(icon, (sx + (SZ-icon.get_width())//2, sy + (SZ-icon.get_height())//2))
            if stack.count > 1:
                cnt = self._font_sm.render(str(stack.count), True, WHITE)
                surf.blit(cnt, (sx + SZ - cnt.get_width() - 3, sy + SZ - cnt.get_height() - 2))
            if hov:
                d = get_item(stack.item_id)
                tip = self._font_sm.render(f"{d.name if d else stack.item_id} ×{stack.count}", True, UI_TEXT)
                tip_bg = pygame.Surface((tip.get_width()+8, tip.get_height()+4), pygame.SRCALPHA)
                tip_bg.fill((10,10,22,220))
                surf.blit(tip_bg, (mx+8, my-18))
                surf.blit(tip, (mx+12, my-16))
        return r

    # ── events ────────────────────────────────────────────────────────────────

    def handle_event(self, event, player_inv) -> bool:
        if not self.open or not self.furnace:
            return False
        f = self.furnace

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.close()
            return True

        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos
            if not self._panel.collidepoint(mx, my):
                self.close()
                return True

            btn = event.button
            if self._input_rect.collidepoint(mx, my):
                self._interact_slot(f, "input", btn, player_inv)
                return True
            if self._fuel_rect.collidepoint(mx, my):
                self._interact_slot(f, "fuel", btn, player_inv)
                return True
            if self._output_rect.collidepoint(mx, my):
                self._interact_slot(f, "output", btn, player_inv)
                return True

        return False

    def _interact_slot(self, f, slot_name: str, btn: int, player_inv):
        def get_slot():
            return getattr(f, f"{slot_name}_slot")

        def set_slot(val):
            setattr(f, f"{slot_name}_slot", val)

        # Output slot: only take items
        if slot_name == "output":
            if f.output_slot:
                take = f.output_slot.count if btn == 1 else 1
                player_inv.add_item(f.output_slot.item_id, take)
                f.output_slot.count -= take
                if f.output_slot.count <= 0:
                    f.output_slot = None
            return

        cur = get_slot()
        # Fuel slot: only coal allowed
        if slot_name == "fuel":
            # Take existing if nothing held
            if cur:
                if btn == 1:
                    player_inv.add_item(cur.item_id, cur.count)
                    set_slot(None)
                else:
                    player_inv.add_item(cur.item_id, 1)
                    cur.count -= 1
                    if cur.count <= 0:
                        set_slot(None)
            else:
                # Place coal from hotbar
                hs = player_inv.get_hotbar_slot()
                if hs and hs.item_id == "coal":
                    amount = hs.count if btn == 1 else 1
                    set_slot(ItemStack("coal", amount))
                    player_inv.remove_item("coal", amount)
            return

        # Input slot: any smeltable item
        if cur:
            player_inv.add_item(cur.item_id, cur.count if btn == 1 else 1)
            if btn == 1:
                set_slot(None)
            else:
                cur.count -= 1
                if cur.count <= 0:
                    set_slot(None)
        else:
            hs = player_inv.get_hotbar_slot()
            if hs:
                amount = hs.count if btn == 1 else 1
                set_slot(ItemStack(hs.item_id, amount))
                player_inv.remove_item(hs.item_id, amount)
