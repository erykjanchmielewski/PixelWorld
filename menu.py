import pygame
import math
import random
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, GAME_TITLE,
    UI_BG, UI_PANEL, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK,
    WHITE, BLACK
)
from ui_widgets import Button
from save_manager import list_worlds, delete_world, format_playtime

class Star:
    def __init__(self, sw, sh):
        self.x     = random.randint(0, sw)
        self.y     = random.randint(0, sh)
        self.speed = random.uniform(8, 28)
        self.size  = random.choice([1, 1, 1, 2])
        self.alpha = random.randint(100, 255)

    def update(self, dt, sw, sh):
        self.y += self.speed * dt
        if self.y > sh:
            self.y = 0
            self.x = random.randint(0, sw)

class MainMenu:
    ACTION_NONE      = "none"
    ACTION_NEW_WORLD = "new_world"
    ACTION_LOAD      = "load"
    ACTION_SETTINGS  = "settings"
    ACTION_QUIT      = "quit"

    def __init__(self, sw: int = SCREEN_WIDTH, sh: int = SCREEN_HEIGHT):
        self.sw, self.sh = sw, sh
        self._font_title = None
        self._font_sub   = None
        self._font       = None
        self._font_sm    = None
        self._action     = self.ACTION_NONE
        self._selected_world: str | None = None

        cx = sw // 2
        btn_w, btn_h = 220, 46
        spacing      = 14

        start_y = sh // 2 + 20
        self.btn_play     = Button(cx - btn_w//2, start_y,               btn_w, btn_h, "Graj")
        self.btn_settings = Button(cx - btn_w//2, start_y + btn_h + spacing, btn_w, btn_h, "Ustawienia")
        self.btn_quit     = Button(cx - btn_w//2, start_y + (btn_h + spacing)*2, btn_w, btn_h, "Wyjście")
        self._main_btns = [self.btn_play, self.btn_settings, self.btn_quit]

        # World-select sub-screen
        self._in_world_select = False
        self._worlds:    list[dict] = []
        self._world_btns: list[Button] = []
        self._del_btns:   list[Button] = []
        self.btn_new_world = Button(cx - 110, sh - 80, 220, 40, "Nowy świat")
        self.btn_back_ws   = Button(cx - 60,  sh - 30,  120, 30, "Wstecz")

        self._stars = [Star(sw, sh) for _ in range(80)]
        self._time  = 0.0

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("Consolas", 52, bold=True)
            self._font_sub   = pygame.font.SysFont("Consolas", 18)
            self._font       = pygame.font.SysFont("Consolas", 15, bold=True)
            self._font_sm    = pygame.font.SysFont("Consolas", 12)

    def reset(self):
        self._action = self.ACTION_NONE
        self._in_world_select = False
        self._selected_world  = None

    @property
    def action(self):
        return self._action

    @property
    def selected_world(self):
        return self._selected_world

    def update(self, dt: float):
        self._time += dt
        for star in self._stars:
            star.update(dt, self.sw, self.sh)

    def _refresh_world_list(self):
        self._worlds = list_worlds()
        self._world_btns = []
        self._del_btns   = []
        cx  = self.sw // 2
        y0  = 140
        for i, w in enumerate(self._worlds):
            name = w["name"]
            pt   = format_playtime(w.get("playtime", 0))
            label = f"{name}  [{pt}]"
            self._world_btns.append(Button(cx - 200, y0 + i * 58, 340, 44, label))
            self._del_btns.append(  Button(cx + 155, y0 + i * 58,  44, 44, "X"))

    def handle_event(self, event):
        mx, my = pygame.mouse.get_pos()

        if self._in_world_select:
            for btn in self._world_btns + self._del_btns + [self.btn_new_world, self.btn_back_ws]:
                btn.update(mx, my)

            if self.btn_new_world.handle_event(event):
                self._action = self.ACTION_NEW_WORLD
            if self.btn_back_ws.handle_event(event):
                self._in_world_select = False
            for i, btn in enumerate(self._world_btns):
                if btn.handle_event(event):
                    self._selected_world = self._worlds[i]["name"]
                    self._action = self.ACTION_LOAD
            for i, btn in enumerate(self._del_btns):
                if btn.handle_event(event):
                    delete_world(self._worlds[i]["name"])
                    self._refresh_world_list()
        else:
            for btn in self._main_btns:
                btn.update(mx, my)
            if self.btn_play.handle_event(event):
                self._in_world_select = True
                self._refresh_world_list()
            if self.btn_settings.handle_event(event):
                self._action = self.ACTION_SETTINGS
            if self.btn_quit.handle_event(event):
                self._action = self.ACTION_QUIT

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self._in_world_select:
                self._in_world_select = False
            else:
                self._action = self.ACTION_QUIT

    def draw(self, surf: pygame.Surface):
        self._ensure_fonts()
        sw, sh = surf.get_size()

        # Background gradient
        surf.fill(UI_BG)
        for y in range(0, sh, 2):
            alpha = int(30 * (1 - y / sh))
            pygame.draw.line(surf, (20 + alpha, 20 + alpha//2, 40 + alpha), (0, y), (sw, y))

        # Stars
        for star in self._stars:
            a = min(255, star.alpha)
            pygame.draw.circle(surf, (a, a, min(255, a + 20)),
                               (int(star.x), int(star.y)), star.size)

        # Floating particles (pixel dust)
        rng2 = random.Random(int(self._time * 2))
        for _ in range(12):
            px2 = rng2.randint(0, sw)
            py2 = rng2.randint(0, sh)
            c   = rng2.choice([(80, 60, 140, 80), (120, 90, 200, 60), (180, 150, 255, 40)])
            ps  = pygame.Surface((3, 3), pygame.SRCALPHA)
            ps.fill(c[:3])
            ps.set_alpha(c[3] if len(c) > 3 else 80)
            surf.blit(ps, (px2, py2))

        # Title with shadow
        t_str = GAME_TITLE
        shadow = self._font_title.render(t_str, True, (10, 10, 20))
        title  = self._font_title.render(t_str, True, UI_ACCENT)
        tx = sw // 2 - title.get_width() // 2
        ty = sh // 2 - 180
        surf.blit(shadow, (tx + 3, ty + 3))
        surf.blit(title,  (tx, ty))

        sub = self._font_sub.render("Gra pixelartowa 2D – widok z góry", True, UI_TEXT_DIM)
        surf.blit(sub, (sw // 2 - sub.get_width() // 2, ty + title.get_height() + 4))

        # Decorative line
        lw = 280
        lx = sw // 2 - lw // 2
        ly = ty + title.get_height() + 36
        pygame.draw.line(surf, UI_ACCENT, (lx, ly), (lx + lw, ly), 1)

        if self._in_world_select:
            self._draw_world_select(surf)
        else:
            mx, my = pygame.mouse.get_pos()
            for btn in self._main_btns:
                btn.update(mx, my)
                btn.draw(surf)

        ver = self._font_sm.render("v0.1", True, UI_TEXT_DIM)
        surf.blit(ver, (sw - ver.get_width() - 8, sh - ver.get_height() - 6))

    def _draw_world_select(self, surf: pygame.Surface):
        sw, sh = surf.get_size()
        self._ensure_fonts()
        panel_w, panel_h = 520, min(sh - 160, 440)
        px = (sw - panel_w) // 2
        py = 100
        bg = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        bg.fill((18, 18, 32, 220))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (px, py, panel_w, panel_h), 2, border_radius=10)

        title = self._font.render("WYBIERZ ŚWIAT", True, UI_ACCENT)
        surf.blit(title, (sw // 2 - title.get_width() // 2, py + 12))
        pygame.draw.line(surf, UI_ACCENT, (px + 20, py + 36), (px + panel_w - 20, py + 36), 1)

        if not self._worlds:
            msg = self._font.render("Brak zapisanych światów. Utwórz nowy!", True, UI_TEXT_DIM)
            surf.blit(msg, (sw // 2 - msg.get_width() // 2, py + 70))
        else:
            mx, my = pygame.mouse.get_pos()
            for i, (btn, del_btn) in enumerate(zip(self._world_btns, self._del_btns)):
                btn.update(mx, my)
                del_btn.update(mx, my)
                btn.draw(surf)
                del_btn.draw(surf)

        mx, my = pygame.mouse.get_pos()
        self.btn_new_world.update(mx, my)
        self.btn_back_ws.update(mx, my)
        self.btn_new_world.draw(surf)
        self.btn_back_ws.draw(surf)
