import pygame
from typing import Optional
from items import ItemStack, get_item
from sprites import get_item_sprite
from constants import (
    INV_COLS, INV_ROWS, HOTBAR_SLOTS,
    SLOT_SIZE, SLOT_PAD,
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_HIGHLIGHT, UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK,
    WHITE, BLACK,
)

TOTAL_SLOTS = INV_COLS * INV_ROWS


class Inventory:
    def __init__(self, size: int = TOTAL_SLOTS):
        self.slots: list[Optional[ItemStack]] = [None] * size
        self.size  = size
        self.selected_hotbar = 0

    # ── core ───────────────────────────────────────────────────────────────────

    def add_item(self, item_id: str, count: int = 1) -> int:
        """Returns leftover count that didn't fit."""
        remaining = count
        for slot in self.slots:
            if slot and slot.item_id == item_id and remaining > 0:
                remaining = slot.add(remaining)
        for i, slot in enumerate(self.slots):
            if slot is None and remaining > 0:
                d   = get_item(item_id)
                cap = d.max_stack if d else 64
                take = min(remaining, cap)
                self.slots[i] = ItemStack(item_id, take)
                remaining -= take
        return remaining

    def remove_item(self, item_id: str, count: int = 1) -> bool:
        total = sum(s.count for s in self.slots if s and s.item_id == item_id)
        if total < count:
            return False
        remaining = count
        for i, slot in enumerate(self.slots):
            if slot and slot.item_id == item_id and remaining > 0:
                take = min(slot.count, remaining)
                slot.count -= take
                remaining  -= take
                if slot.count == 0:
                    self.slots[i] = None
        return True

    def count_item(self, item_id: str) -> int:
        return sum(s.count for s in self.slots if s and s.item_id == item_id)

    def get_hotbar_slot(self) -> Optional[ItemStack]:
        return self.slots[self.selected_hotbar]

    def swap(self, a: int, b: int):
        self.slots[a], self.slots[b] = self.slots[b], self.slots[a]

    def to_list(self) -> list:
        return [s.to_dict() if s else None for s in self.slots]

    @staticmethod
    def from_list(data: list) -> "Inventory":
        inv = Inventory(len(data))
        for i, item in enumerate(data):
            inv.slots[i] = ItemStack.from_dict(item) if item else None
        return inv

# ── Inventory UI ───────────────────────────────────────────────────────────────

class InventoryUI:
    def __init__(self, inv: Inventory):
        self.inv       = inv
        self.open      = False
        self.drag_slot: Optional[int] = None
        self.drag_item: Optional[ItemStack] = None
        self._font     = None
        self._font_sm  = None
        self._origin   = (0, 0)

    def _ensure_fonts(self):
        if self._font is None:
            self._font    = pygame.font.SysFont("Consolas", 14, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 11)

    def toggle(self):
        self.open = not self.open
        if not self.open:
            self._cancel_drag()

    def _cancel_drag(self):
        if self.drag_slot is not None:
            self.inv.slots[self.drag_slot] = self.drag_item
            self.drag_slot = None
            self.drag_item = None

    # ── slot helpers ───────────────────────────────────────────────────────────

    def _slot_rect(self, index: int, ox: int, oy: int) -> pygame.Rect:
        col = index % INV_COLS
        row = index // INV_COLS
        return pygame.Rect(
            ox + col * (SLOT_SIZE + SLOT_PAD),
            oy + row * (SLOT_SIZE + SLOT_PAD),
            SLOT_SIZE, SLOT_SIZE,
        )

    def _draw_slot(self, surf, rect, stack, selected, hovered, font, count_font=None):
        bg = (UI_ACCENT_DARK if selected else
              UI_PANEL_LIGHT if hovered else UI_PANEL)
        pygame.draw.rect(surf, bg, rect, border_radius=4)
        border = (UI_ACCENT if selected else
                  UI_BORDER_BRIGHT if hovered else UI_BORDER)
        pygame.draw.rect(surf, border, rect, 2, border_radius=4)

        if stack:
            icon = get_item_sprite(stack.item_id)
            ISZ  = SLOT_SIZE - 14   # scale icon to fill most of slot
            icon = pygame.transform.scale(icon, (ISZ, ISZ))
            ix = rect.x + (SLOT_SIZE - ISZ) // 2
            iy = rect.y + (SLOT_SIZE - ISZ) // 2
            surf.blit(icon, (ix, iy))
            if stack.count > 1:
                cf = count_font or font
                cnt = cf.render(str(stack.count), True, WHITE)
                surf.blit(cnt, (rect.right  - cnt.get_width()  - 3,
                                rect.bottom - cnt.get_height() - 2))

    # ── hotbar ────────────────────────────────────────────────────────────────

    def draw_hotbar(self, surf: pygame.Surface, screen_w: int, screen_h: int):
        self._ensure_fonts()
        total_w = HOTBAR_SLOTS * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 12
        hx = (screen_w - total_w) // 2
        hy = screen_h - SLOT_SIZE - 14

        bg_rect = pygame.Rect(hx-6, hy-6, total_w+2, SLOT_SIZE+12)
        bg_surf = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
        bg_surf.fill((15, 15, 28, 210))
        surf.blit(bg_surf, bg_rect.topleft)
        pygame.draw.rect(surf, UI_BORDER, bg_rect, 2, border_radius=7)

        mx, my = pygame.mouse.get_pos()
        for i in range(HOTBAR_SLOTS):
            r        = self._slot_rect(i, hx, hy)
            hovered  = r.collidepoint(mx, my)
            selected = (i == self.inv.selected_hotbar)
            self._draw_slot(surf, r, self.inv.slots[i], selected, hovered,
                            self._font, self._font_sm)
            num = self._font_sm.render(str(i+1), True, UI_TEXT_DIM)
            surf.blit(num, (r.x+2, r.y+2))

    # ── full inventory ─────────────────────────────────────────────────────────

    def draw_inventory(self, surf: pygame.Surface, screen_w: int, screen_h: int):
        if not self.open:
            return
        self._ensure_fonts()

        panel_w = INV_COLS * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 20
        panel_h = INV_ROWS * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 54
        px = (screen_w - panel_w) // 2
        py = screen_h // 2 - panel_h // 2 - 24

        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((16, 16, 30, 235))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (px, py, panel_w, panel_h), 2, border_radius=8)

        title = self._font.render("EKWIPUNEK", True, UI_ACCENT)
        surf.blit(title, (px + panel_w//2 - title.get_width()//2, py+8))

        hint_sm = self._font_sm.render(
            "Shift+LPM przenieś • PPM pół stosu • hover+1-9 na hotbar", True, UI_TEXT_DIM)
        surf.blit(hint_sm, (px + panel_w//2 - hint_sm.get_width()//2, py+26))

        ox, oy = px+10, py+42
        self._origin = (ox, oy)

        mx, my = pygame.mouse.get_pos()
        for i in range(TOTAL_SLOTS):
            stack    = None if self.drag_slot == i else self.inv.slots[i]
            r        = self._slot_rect(i, ox, oy)
            hovered  = r.collidepoint(mx, my)
            selected = (i == self.inv.selected_hotbar and i < HOTBAR_SLOTS)
            self._draw_slot(surf, r, stack, selected, hovered,
                            self._font, self._font_sm)

        # dragged item follows cursor
        if self.drag_item:
            icon = get_item_sprite(self.drag_item.item_id)
            mx2, my2 = pygame.mouse.get_pos()
            surf.blit(icon, (mx2 - icon.get_width()//2, my2 - icon.get_height()//2))

        # tooltip
        tooltip = self._hover_tooltip(mx, my, ox, oy)
        if tooltip:
            self._draw_tooltip(surf, tooltip, mx, my, screen_w, screen_h)

    def _hover_tooltip(self, mx, my, ox, oy):
        for i in range(TOTAL_SLOTS):
            r = self._slot_rect(i, ox, oy)
            if r.collidepoint(mx, my):
                stack = self.inv.slots[i]
                if stack:
                    d = stack.definition
                    lines = [stack.name]
                    if d:
                        if d.food_value: lines.append(f"Głód: +{d.food_value}")
                        if d.damage:     lines.append(f"Obrażenia: {d.damage}")
                        if d.chop_power: lines.append(f"Moc ścinania: {d.chop_power}")
                        if d.mine_power: lines.append(f"Moc wydobycia: {d.mine_power}")
                        if d.description: lines.append(d.description)
                    lines.append(f"Ilość: {stack.count}")
                    return "\n".join(lines)
        return None

    def _draw_tooltip(self, surf, text, mx, my, sw, sh):
        self._ensure_fonts()
        lines = text.split("\n")
        surfs = [self._font_sm.render(l, True, UI_TEXT) for l in lines]
        w = max(s.get_width() for s in surfs) + 16
        h = sum(s.get_height() for s in surfs) + 12
        tx2 = min(mx+12, sw-w-4)
        ty2 = max(my-h-4, 4)
        bg = pygame.Surface((w, h), pygame.SRCALPHA)
        bg.fill((12, 12, 22, 225))
        surf.blit(bg, (tx2, ty2))
        pygame.draw.rect(surf, UI_ACCENT, (tx2, ty2, w, h), 1, border_radius=4)
        cy2 = ty2+6
        for s in surfs:
            surf.blit(s, (tx2+8, cy2))
            cy2 += s.get_height()

    # ── event handling ─────────────────────────────────────────────────────────

    def handle_click(self, event) -> bool:
        """Returns True if event was consumed."""
        if not self.open:
            return False
        ox, oy = self._origin

        # number-key sends hovered slot item to hotbar slot i
        if event.type == pygame.KEYDOWN:
            mx, my = pygame.mouse.get_pos()
            for i in range(HOTBAR_SLOTS):
                k = getattr(pygame, f"K_{i+1}")
                if event.key == k:
                    for si in range(TOTAL_SLOTS):
                        r = self._slot_rect(si, ox, oy)
                        if r.collidepoint(mx, my) and self.inv.slots[si]:
                            # swap hovered slot ↔ hotbar slot i
                            self.inv.swap(si, i)
                            return True
            return False

        if event.type == pygame.MOUSEBUTTONDOWN:
            # ── left click ────────────────────────────────────────────────────
            if event.button == 1:
                mods = pygame.key.get_mods()
                shift = bool(mods & pygame.KMOD_SHIFT)

                for i in range(TOTAL_SLOTS):
                    r = self._slot_rect(i, ox, oy)
                    if not r.collidepoint(event.pos):
                        continue

                    # shift+click: move whole stack to first available other slot
                    if shift and self.drag_slot is None:
                        if self.inv.slots[i]:
                            self._shift_move(i)
                        return True

                    # normal drag start
                    if self.drag_slot is None:
                        if self.inv.slots[i]:
                            self.drag_slot = i
                            self.drag_item = self.inv.slots[i]
                            self.inv.slots[i] = None
                    else:
                        target = self.inv.slots[i]
                        if target and target.item_id == self.drag_item.item_id:
                            leftover = target.add(self.drag_item.count)
                            if leftover > 0:
                                self.drag_item.count = leftover
                                self.inv.slots[self.drag_slot] = self.drag_item
                            else:
                                self.drag_item = None
                        else:
                            self.inv.slots[self.drag_slot] = target
                            self.inv.slots[i]              = self.drag_item
                            self.drag_item = None
                        self.drag_slot = None
                    return True

                # clicked outside slots while dragging → cancel
                if self.drag_slot is not None:
                    self._cancel_drag()
                return False

            # ── right click → pick up half ────────────────────────────────────
            if event.button == 3:
                if self.drag_slot is not None:
                    self._cancel_drag()
                    return True
                for i in range(TOTAL_SLOTS):
                    r = self._slot_rect(i, ox, oy)
                    if r.collidepoint(event.pos) and self.inv.slots[i]:
                        half = self.inv.slots[i].split_half()
                        if self.inv.slots[i].count == 0:
                            self.inv.slots[i] = None
                        self.drag_slot = None
                        self.drag_item = half
                        # immediately try to find a home for the half
                        leftover = self.inv.add_item(half.item_id, half.count)
                        self.drag_item = None
                        return True
                return False

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.drag_slot is not None:
                self._cancel_drag()
        return False

    def _shift_move(self, src_idx: int):
        """Move whole stack from src_idx to best target slot."""
        stack = self.inv.slots[src_idx]
        if not stack:
            return
        # decide target range: if src is hotbar, go to main area; otherwise go to hotbar
        if src_idx < HOTBAR_SLOTS:
            search_range = range(HOTBAR_SLOTS, TOTAL_SLOTS)
        else:
            search_range = range(HOTBAR_SLOTS)

        # try to merge first
        for i in search_range:
            t = self.inv.slots[i]
            if t and t.item_id == stack.item_id:
                leftover = t.add(stack.count)
                stack.count = leftover
                if leftover == 0:
                    self.inv.slots[src_idx] = None
                    return
        # then empty slots
        for i in search_range:
            if self.inv.slots[i] is None:
                self.inv.slots[i]   = stack
                self.inv.slots[src_idx] = None
                return
