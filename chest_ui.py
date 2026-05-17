import pygame
from typing import Optional
from items import ItemStack
from sprites import get_item_sprite
from constants import (
    UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK, WHITE, INV_COLS, INV_ROWS,
)
from constants import SLOT_SIZE, SLOT_PAD

CHEST_COLS = 9
CHEST_ROWS = 3

class ChestUI:
    def __init__(self):
        self.open         = False
        self.chest        = None
        self.player_inv   = None
        self._font        = None
        self._font_sm     = None
        self.drag_source: Optional[tuple] = None   # ("player"/"chest", index)
        self.drag_item:   Optional[ItemStack] = None
        self._player_ox   = 0
        self._player_oy   = 0
        self._chest_ox    = 0
        self._chest_oy    = 0

    def _fonts(self):
        if self._font is None:
            self._font    = pygame.font.SysFont("Consolas", 14, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 11)

    # ── public ────────────────────────────────────────────────────────────────

    def open_chest(self, chest, player_inv):
        self.chest      = chest
        self.player_inv = player_inv
        self.open       = True

    def close(self):
        if self.drag_source:
            src, idx = self.drag_source
            slots = self.player_inv.slots if src == "player" else self.chest.slots
            slots[idx] = self.drag_item
            self.drag_source = None
            self.drag_item   = None
        self.open  = False
        self.chest = None

    # ── drawing ───────────────────────────────────────────────────────────────

    def _slot_rect(self, index: int, ox: int, oy: int, cols: int) -> pygame.Rect:
        col = index % cols
        row = index // cols
        return pygame.Rect(
            ox + col * (SLOT_SIZE + SLOT_PAD),
            oy + row * (SLOT_SIZE + SLOT_PAD),
            SLOT_SIZE, SLOT_SIZE,
        )

    def _draw_panel(self, surf: pygame.Surface, label: str,
                    slots: list, ox: int, oy: int, cols: int, rows: int,
                    drag_src_name: str):
        panel_w = cols * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 20
        panel_h = rows * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 50
        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((16, 16, 30, 235))
        surf.blit(bg, (ox-10, oy-36))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT,
                         (ox-10, oy-36, panel_w, panel_h), 2, border_radius=8)

        title = self._font.render(label, True, UI_ACCENT)
        surf.blit(title, (ox-10 + panel_w//2 - title.get_width()//2, oy-30))

        mx, my = pygame.mouse.get_pos()
        for i, stack in enumerate(slots):
            if (self.drag_source and
                    self.drag_source[0] == drag_src_name and
                    self.drag_source[1] == i):
                stack = None
            r       = self._slot_rect(i, ox, oy, cols)
            hovered = r.collidepoint(mx, my)
            bg_c    = UI_PANEL_LIGHT if hovered else UI_PANEL
            pygame.draw.rect(surf, bg_c, r, border_radius=4)
            border  = UI_BORDER_BRIGHT if hovered else UI_BORDER
            pygame.draw.rect(surf, border, r, 2, border_radius=4)

            if stack:
                icon = get_item_sprite(stack.item_id)
                surf.blit(icon, (r.x + (SLOT_SIZE-icon.get_width())//2,
                                 r.y + (SLOT_SIZE-icon.get_height())//2))
                if stack.count > 1:
                    cnt = self._font_sm.render(str(stack.count), True, WHITE)
                    surf.blit(cnt, (r.right-cnt.get_width()-3,
                                    r.bottom-cnt.get_height()-2))

    def draw(self, surf: pygame.Surface, screen_w: int, screen_h: int):
        if not self.open:
            return
        self._fonts()

        inv_cols, inv_rows = INV_COLS, INV_ROWS
        chest_cols, chest_rows = CHEST_COLS, CHEST_ROWS

        inv_panel_w   = inv_cols   * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 20
        chest_panel_w = chest_cols * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD + 20
        gap   = 24
        total = inv_panel_w + chest_panel_w + gap
        start_x = (screen_w - total) // 2

        inv_h   = inv_rows   * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD
        chest_h = chest_rows * (SLOT_SIZE + SLOT_PAD) - SLOT_PAD
        center_y = screen_h // 2

        self._player_ox = start_x + 10
        self._player_oy = center_y - inv_h // 2
        self._chest_ox  = start_x + inv_panel_w + gap + 10
        self._chest_oy  = center_y - chest_h // 2

        self._draw_panel(surf, "EKWIPUNEK",
                         self.player_inv.slots,
                         self._player_ox, self._player_oy,
                         inv_cols, inv_rows, "player")
        self._draw_panel(surf, "SKRZYNKA",
                         self.chest.slots,
                         self._chest_ox, self._chest_oy,
                         chest_cols, chest_rows, "chest")

        # hint
        h2 = self._font_sm.render(
            "LPM drag • Shift+LPM przenieś • PPM pół • E zamknij", True, UI_TEXT_DIM)
        surf.blit(h2, (screen_w//2 - h2.get_width()//2, screen_h - 28))

        if self.drag_item:
            icon = get_item_sprite(self.drag_item.item_id)
            mx, my = pygame.mouse.get_pos()
            surf.blit(icon, (mx-icon.get_width()//2, my-icon.get_height()//2))

    # ── events ────────────────────────────────────────────────────────────────

    def _find_clicked(self, pos) -> Optional[tuple[str, int, list]]:
        """Returns (source_name, slot_index, slots_list) or None."""
        for i in range(INV_COLS * INV_ROWS):
            r = self._slot_rect(i, self._player_ox, self._player_oy, INV_COLS)
            if r.collidepoint(pos):
                return "player", i, self.player_inv.slots
        for i in range(CHEST_COLS * CHEST_ROWS):
            r = self._slot_rect(i, self._chest_ox, self._chest_oy, CHEST_COLS)
            if r.collidepoint(pos):
                return "chest", i, self.chest.slots
        return None

    def _other_slots(self, source: str) -> list:
        return self.player_inv.slots if source == "chest" else self.chest.slots

    def _shift_transfer(self, source: str, idx: int, slots: list):
        """Move whole stack from one side to the other."""
        stack = slots[idx]
        if not stack:
            return
        other = self._other_slots(source)
        remaining = stack.count
        # merge existing
        for i, t in enumerate(other):
            if t and t.item_id == stack.item_id and remaining > 0:
                remaining = t.add(remaining)
        # empty slots
        for i, t in enumerate(other):
            if t is None and remaining > 0:
                from items import get_item as _gi
                d   = _gi(stack.item_id)
                cap = d.max_stack if d else 64
                take = min(remaining, cap)
                other[i] = ItemStack(stack.item_id, take)
                remaining -= take
        stack.count = remaining
        if remaining == 0:
            slots[idx] = None

    def handle_event(self, event) -> bool:
        if not self.open:
            return False

        if event.type == pygame.MOUSEBUTTONDOWN:
            mods  = pygame.key.get_mods()
            shift = bool(mods & pygame.KMOD_SHIFT)
            hit   = self._find_clicked(event.pos)

            if event.button == 1:
                if hit is None:
                    if self.drag_source:
                        src, idx = self.drag_source
                        s = self.player_inv.slots if src == "player" else self.chest.slots
                        s[idx] = self.drag_item
                        self.drag_source = None
                        self.drag_item   = None
                    return False

                src_name, idx, slots = hit

                if shift and self.drag_source is None:
                    self._shift_transfer(src_name, idx, slots)
                    return True

                if self.drag_source is None:
                    if slots[idx]:
                        self.drag_item   = slots[idx]
                        self.drag_source = (src_name, idx)
                        slots[idx]       = None
                else:
                    d_src, d_idx = self.drag_source
                    d_slots = self.player_inv.slots if d_src == "player" else self.chest.slots

                    target = slots[idx]
                    if target and target.item_id == self.drag_item.item_id:
                        leftover = target.add(self.drag_item.count)
                        if leftover > 0:
                            self.drag_item.count = leftover
                            d_slots[d_idx] = self.drag_item
                        else:
                            self.drag_item = None
                    else:
                        d_slots[d_idx] = target
                        slots[idx]     = self.drag_item
                        self.drag_item = None
                    self.drag_source = None
                return True

            if event.button == 3:
                if self.drag_source:
                    src, idx = self.drag_source
                    s = self.player_inv.slots if src == "player" else self.chest.slots
                    s[idx] = self.drag_item
                    self.drag_source = None
                    self.drag_item   = None
                    return True
                if hit:
                    src_name, idx, slots = hit
                    if slots[idx]:
                        half = slots[idx].split_half()
                        if slots[idx].count == 0:
                            slots[idx] = None
                        # put half into other side (or same side if no room)
                        other = self._other_slots(src_name)
                        remaining = half.count
                        for t in other:
                            if t and t.item_id == half.item_id and remaining > 0:
                                remaining = t.add(remaining)
                        for i, t in enumerate(other):
                            if t is None and remaining > 0:
                                other[i] = ItemStack(half.item_id, remaining)
                                remaining = 0
                        if remaining > 0:
                            # put back where it came from
                            if slots[idx]:
                                slots[idx].count += remaining
                            else:
                                slots[idx] = ItemStack(half.item_id, remaining)
                        return True

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.drag_source:
                src, idx = self.drag_source
                s = self.player_inv.slots if src == "player" else self.chest.slots
                s[idx] = self.drag_item
                self.drag_source = None
                self.drag_item   = None

        return False
