import pygame
from constants import (
    HP_COLOR, HP_BG, HUNGER_COLOR, HUNGER_BG, WATER_COLOR, WATER_BG,
    TEMP_COLOR, TEMP_BG,
    UI_BORDER_BRIGHT, UI_TEXT_DIM, UI_ACCENT, WHITE,
)

class HUD:
    def __init__(self):
        self._font     = None
        self._font_sm  = None
        self._font_lg  = None
        self._show_fps = True
        self._show_pos = True
        self._messages: list[list] = []   # [text, timer, color]

    def _ensure_fonts(self):
        if self._font is None:
            self._font    = pygame.font.SysFont("Consolas", 17, bold=True)
            self._font_sm = pygame.font.SysFont("Consolas", 13)
            self._font_lg = pygame.font.SysFont("Consolas", 20, bold=True)

    def push_message(self, text: str, color=None, duration: float = 3.0):
        self._messages.append([text, duration, color or UI_ACCENT])

    def update(self, dt: float):
        self._messages = [m for m in self._messages
                          if (m.__setitem__(1, m[1]-dt) or m[1] > 0)]

    def draw(self, surf: pygame.Surface, player, fps: float,
             screen_w: int, screen_h: int, temperature: float = 20.0):
        self._ensure_fonts()
        self._draw_bars(surf, player, screen_h, temperature)
        if self._show_fps:
            t = self._font_sm.render(f"FPS: {int(fps)}", True, UI_TEXT_DIM)
            surf.blit(t, (8, 8))
        if self._show_pos:
            t2 = self._font_sm.render(
                f"X:{player.tile_x()}  Y:{player.tile_y()}", True, UI_TEXT_DIM)
            surf.blit(t2, (8, 24))
        self._draw_messages(surf, screen_w, screen_h)

    def _draw_bars(self, surf, player, screen_h, temperature: float = 20.0):
        bw, bh = 220, 26
        margin = 14
        base_y = screen_h - 130  # shifted up to make room for temp bar

        self._draw_one_bar(surf, margin, base_y,
                           bw, bh, player.hp, player.max_hp,
                           HP_COLOR, HP_BG,
                           f"HP  {int(player.hp)}/{player.max_hp}")
        self._draw_one_bar(surf, margin, base_y + bh + 6,
                           bw, bh, player.hunger, player.max_hunger,
                           HUNGER_COLOR, HUNGER_BG,
                           f"Glod  {int(player.hunger)}/{player.max_hunger}")
        self._draw_one_bar(surf, margin, base_y + (bh + 6) * 2,
                           bw, bh, player.water, player.max_water,
                           WATER_COLOR, WATER_BG,
                           f"Woda  {int(player.water)}/{player.max_water}")
        # Temperature bar: range -20..50°C mapped to 0..70
        temp_val = max(0.0, min(70.0, temperature + 20.0))
        # Color: cold = blue, warm = green/orange
        if temperature < 5:
            tc = ( 60, 100, 200)
        elif temperature < 15:
            tc = (100, 160, 220)
        elif temperature < 28:
            tc = ( 80, 180, 100)
        elif temperature < 38:
            tc = (220, 150,  50)
        else:
            tc = (220,  80,  30)
        self._draw_one_bar(surf, margin, base_y + (bh + 6) * 3,
                           bw, bh, temp_val, 70.0,
                           tc, TEMP_BG,
                           f"Temp  {int(temperature)}C")

    def _draw_one_bar(self, surf, x, y, w, h, val, max_val, fg, bg, label):
        # Shadow
        pygame.draw.rect(surf, (6, 6, 14), (x-2, y-2, w+4, h+4), border_radius=6)
        # Background
        pygame.draw.rect(surf, bg, (x, y, w, h), border_radius=5)
        # Fill
        fw = max(0, int(w * val / max_val))
        if fw > 0:
            pygame.draw.rect(surf, fg, (x, y, fw, h), border_radius=5)
            # Inner sheen (top strip)
            sheen = pygame.Surface((fw, max(1, h//3)), pygame.SRCALPHA)
            sheen.fill((255, 255, 255, 35))
            surf.blit(sheen, (x, y))
        # Pulsing glow when critical
        if val / max_val < 0.25:
            ov = pygame.Surface((w, h), pygame.SRCALPHA)
            ov.fill((*fg, 45))
            surf.blit(ov, (x, y))
        # Border
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (x, y, w, h), 1, border_radius=5)
        # Label
        lbl = self._font_sm.render(label, True, WHITE)
        surf.blit(lbl, (x + w//2 - lbl.get_width()//2,
                        y  + h//2 - lbl.get_height()//2))

    def _draw_messages(self, surf, sw, sh):
        y0 = sh // 2 - 80
        for msg in self._messages:
            text, timer, color = msg
            alpha = min(255, int(timer * 220))
            s = self._font_lg.render(text, True, color)
            s.set_alpha(alpha)
            surf.blit(s, (sw//2 - s.get_width()//2, y0))
            y0 += 28
