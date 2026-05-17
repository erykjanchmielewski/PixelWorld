"""
Debug / creative item spawner.  Opens with the 'debug_menu' binding (default B).
Left-click on an item adds ×1 to inventory.
Shift+Left-click adds ×10.
"""
import pygame
from items import ITEMS
from sprites import get_item_sprite
from constants import (
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK, UI_GREEN, WHITE,
)

COLS      = 9
CELL_SIZE = 52
CELL_PAD  = 6
MARGIN    = 20


class DebugMenu:
    def __init__(self):
        self.open     = False
        self._items   = list(ITEMS.keys())  # ordered list of item_ids
        self._font    = None
        self._font_sm = None
        self._scroll  = 0   # row scroll offset
        self._hovered = -1
        self._panel_rect = pygame.Rect(0, 0, 0, 0)

    def toggle(self):
        self.open = not self.open
        if self.open:
            self._scroll = 0

    def _ensure_fonts(self):
        if self._font is None:
            self._font    = pygame.font.SysFont("Consolas", 14, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 11)

    def _rows(self):
        return (len(self._items) + COLS - 1) // COLS

    def _panel_w(self):
        return COLS * (CELL_SIZE + CELL_PAD) - CELL_PAD + MARGIN * 2

    def draw(self, surf: pygame.Surface):
        if not self.open:
            return
        self._ensure_fonts()
        sw, sh = surf.get_size()
        mx, my = pygame.mouse.get_pos()

        vis_rows = min(self._rows(), 6)
        panel_h  = vis_rows * (CELL_SIZE + CELL_PAD) - CELL_PAD + MARGIN * 2 + 48
        panel_w  = self._panel_w()
        px       = sw // 2 - panel_w // 2
        py       = sh // 2 - panel_h // 2

        self._panel_rect = pygame.Rect(px, py, panel_w, panel_h)

        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((12, 12, 24, 245))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, self._panel_rect, 2, border_radius=10)

        title  = self._font.render("MENU TESTOWE  [B / ESC – zamknij]", True, UI_ACCENT)
        hint   = self._font_sm.render("LPM +1  •  Shift+LPM +10", True, UI_TEXT_DIM)
        surf.blit(title, (px + panel_w//2 - title.get_width()//2, py + 8))
        surf.blit(hint,  (px + panel_w//2 - hint.get_width()//2,  py + 28))
        pygame.draw.line(surf, UI_ACCENT, (px+MARGIN, py+44), (px+panel_w-MARGIN, py+44), 1)

        ox = px + MARGIN
        oy = py + 48

        # Clip to panel rows area
        clip = pygame.Rect(px, oy, panel_w, panel_h - 50)
        surf.set_clip(clip)

        self._hovered = -1
        for i, item_id in enumerate(self._items):
            row = i // COLS - self._scroll
            col = i % COLS
            if row < 0:
                continue
            if row >= vis_rows:
                break

            rx = ox + col * (CELL_SIZE + CELL_PAD)
            ry = oy + row * (CELL_SIZE + CELL_PAD)
            cell_rect = pygame.Rect(rx, ry, CELL_SIZE, CELL_SIZE)
            hov = cell_rect.collidepoint(mx, my)
            if hov:
                self._hovered = i

            bg_c = UI_PANEL_LIGHT if hov else UI_PANEL
            pygame.draw.rect(surf, bg_c, cell_rect, border_radius=5)
            pygame.draw.rect(surf, UI_ACCENT if hov else UI_BORDER, cell_rect, 2, border_radius=5)

            icon = get_item_sprite(item_id)
            surf.blit(icon, (rx + (CELL_SIZE - icon.get_width())  // 2,
                             ry + (CELL_SIZE - icon.get_height()) // 2))

        surf.set_clip(None)

        # Scroll indicator
        if self._rows() > vis_rows:
            sh2 = self._font_sm.render(
                f"▲▼ scroll  (ряд {self._scroll+1}/{self._rows()-vis_rows+1})",
                True, UI_TEXT_DIM)
            surf.blit(sh2, (px + panel_w//2 - sh2.get_width()//2, py + panel_h - 18))

        # Tooltip for hovered item
        if self._hovered >= 0:
            item_id = self._items[self._hovered]
            from items import get_item
            d = get_item(item_id)
            name = d.name if d else item_id
            lines = [name]
            if d and d.description:
                lines.append(d.description)
            self._draw_tooltip(surf, "\n".join(lines), mx, my, sw, sh)

    def _draw_tooltip(self, surf, text, mx, my, sw, sh):
        self._ensure_fonts()
        lines = text.split("\n")
        surfs = [self._font_sm.render(l, True, UI_TEXT) for l in lines]
        w = max(s.get_width() for s in surfs) + 16
        h = sum(s.get_height() for s in surfs) + 10
        tx = min(mx + 14, sw - w - 4)
        ty = max(my - h - 4, 4)
        bg = pygame.Surface((w, h), pygame.SRCALPHA)
        bg.fill((10, 10, 22, 230))
        surf.blit(bg, (tx, ty))
        pygame.draw.rect(surf, UI_ACCENT, (tx, ty, w, h), 1, border_radius=4)
        cy2 = ty + 5
        for s in surfs:
            surf.blit(s, (tx + 8, cy2))
            cy2 += s.get_height()

    def handle_event(self, event, player_inventory) -> bool:
        """Returns True if event consumed."""
        if not self.open:
            return False

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.open = False
            return True

        if event.type == pygame.MOUSEWHEEL:
            max_scroll = max(0, self._rows() - 6)
            self._scroll = max(0, min(max_scroll, self._scroll - event.y))
            return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = pygame.mouse.get_pos()
            if not self._panel_rect.collidepoint(mx, my):
                self.open = False
                return True
            if self._hovered >= 0:
                mods  = pygame.key.get_mods()
                count = 10 if (mods & pygame.KMOD_SHIFT) else 1
                item_id = self._items[self._hovered]
                player_inventory.add_item(item_id, count)
            return True

        return False
