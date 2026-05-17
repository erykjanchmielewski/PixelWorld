import pygame
from constants import (
    UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_HIGHLIGHT, UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK,
    UI_RED, UI_GREEN, WHITE, BLACK
)

class Button:
    def __init__(self, x, y, w, h, text, color=None, hover_color=None):
        self.rect        = pygame.Rect(x, y, w, h)
        self.text        = text
        self.color       = color or UI_PANEL
        self.hover_color = hover_color or UI_HIGHLIGHT
        self.border_c    = UI_BORDER
        self._font       = None
        self.hovered     = False
        self.pressed     = False

    def _ensure_font(self):
        if self._font is None:
            self._font = pygame.font.SysFont("Consolas", 16, bold=True)

    def update(self, mx, my):
        self.hovered = self.rect.collidepoint(mx, my)

    def draw(self, surf: pygame.Surface):
        self._ensure_font()
        color = self.hover_color if self.hovered else self.color
        if self.pressed:
            color = UI_ACCENT_DARK
        pygame.draw.rect(surf, color, self.rect, border_radius=6)
        border = UI_ACCENT if self.hovered else self.border_c
        pygame.draw.rect(surf, border, self.rect, 2, border_radius=6)
        if self.hovered:
            inner = self.rect.inflate(-4, -4)
            sheen = pygame.Surface(inner.size, pygame.SRCALPHA)
            sheen.fill((255, 255, 255, 22))
            surf.blit(sheen, inner.topleft)
        txt = self._font.render(self.text, True, UI_ACCENT if self.hovered else UI_TEXT)
        tx  = self.rect.x + (self.rect.w - txt.get_width())  // 2
        ty  = self.rect.y + (self.rect.h - txt.get_height()) // 2
        surf.blit(txt, (tx, ty))

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
                return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pressed = False
        return False


class Slider:
    def __init__(self, x, y, w, label, value=1.0):
        self.rect     = pygame.Rect(x, y, w, 20)
        self.label    = label
        self.value    = value   # 0.0 – 1.0
        self._dragging = False
        self._font    = None

    def _ensure_font(self):
        if self._font is None:
            self._font = pygame.font.SysFont("Consolas", 14)

    def handle_event(self, event) -> bool:
        bar_rect = pygame.Rect(self.rect.x, self.rect.y + 6, self.rect.w, 8)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if bar_rect.collidepoint(event.pos):
                self._dragging = True
                self._update_value(event.pos[0])
                return True
        if event.type == pygame.MOUSEBUTTONUP:
            self._dragging = False
        if event.type == pygame.MOUSEMOTION and self._dragging:
            self._update_value(event.pos[0])
            return True
        return False

    def _update_value(self, mx):
        self.value = max(0.0, min(1.0,
            (mx - self.rect.x) / self.rect.w))

    def draw(self, surf: pygame.Surface):
        self._ensure_font()
        lbl = self._font.render(
            f"{self.label}: {int(self.value * 100)}%", True, UI_TEXT)
        surf.blit(lbl, (self.rect.x, self.rect.y - 18))

        bar_rect = pygame.Rect(self.rect.x, self.rect.y + 6, self.rect.w, 8)
        pygame.draw.rect(surf, UI_PANEL, bar_rect, border_radius=4)
        pygame.draw.rect(surf, UI_ACCENT,
                         pygame.Rect(bar_rect.x, bar_rect.y,
                                     int(bar_rect.w * self.value), bar_rect.h),
                         border_radius=4)
        pygame.draw.rect(surf, UI_BORDER, bar_rect, 1, border_radius=4)

        hx = self.rect.x + int(self.rect.w * self.value)
        pygame.draw.circle(surf, UI_ACCENT, (hx, bar_rect.centery), 9)
        pygame.draw.circle(surf, UI_BORDER, (hx, bar_rect.centery), 9, 1)
        pygame.draw.circle(surf, WHITE,     (hx, bar_rect.centery), 4)


class Toggle:
    def __init__(self, x, y, label, value=True):
        self.rect  = pygame.Rect(x, y, 48, 24)
        self.label = label
        self.value = value
        self._font = None

    def _ensure_font(self):
        if self._font is None:
            self._font = pygame.font.SysFont("Consolas", 14)

    def handle_event(self, event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                self.value = not self.value
                return True
        return False

    def draw(self, surf: pygame.Surface):
        self._ensure_font()
        lbl = self._font.render(self.label, True, UI_TEXT)
        surf.blit(lbl, (self.rect.right + 10, self.rect.y + 4))
        track_c = UI_GREEN if self.value else UI_PANEL
        pygame.draw.rect(surf, track_c, self.rect, border_radius=12)
        pygame.draw.rect(surf, UI_BORDER, self.rect, 1, border_radius=12)
        cx = self.rect.right - 14 if self.value else self.rect.left + 14
        pygame.draw.circle(surf, WHITE, (cx, self.rect.centery), 9)
        pygame.draw.circle(surf, UI_BORDER, (cx, self.rect.centery), 9, 1)
