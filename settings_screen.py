import pygame
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK, UI_GREEN, UI_RED, WHITE,
)
from settings_manager import settings, REBINDABLE_ACTIONS, ACTION_LABELS, key_name
from ui_widgets import Button, Slider, Toggle

TAB_GENERAL  = 0
TAB_CONTROLS = 1


class SettingsScreen:
    def __init__(self):
        self._done       = False
        self._tab        = TAB_GENERAL
        self._rebinding  = None   # action being rebound (str or None)
        self._fonts_init = False
        self._font_title = None
        self._font       = None
        self._font_sm    = None
        self._scroll_y   = 0      # vertical scroll for controls tab
        self._build_widgets()

    def _build_widgets(self):
        sw, sh = SCREEN_WIDTH, SCREEN_HEIGHT
        cx = sw // 2

        # General tab widgets
        self.sld_music  = Slider(cx - 160, 220, 320, "Muzyka",    settings.music_vol)
        self.sld_sounds = Slider(cx - 160, 285, 320, "Dźwięki",   settings.sound_vol)
        self.tog_fps    = Toggle(cx - 160, 345, "Pokaż FPS",       settings.show_fps)
        self.tog_coords = Toggle(cx - 160, 390, "Pokaż koordynaty",settings.show_coords)

        # Tabs
        tw = 160
        self.btn_tab_gen  = Button(cx - tw - 4, 130, tw, 36, "Ogólne")
        self.btn_tab_ctrl = Button(cx + 4,       130, tw, 36, "Sterowanie")

        # Bottom
        self.btn_reset  = Button(cx - 260, sh - 70, 160, 40, "Resetuj bindy")
        self.btn_back   = Button(cx +  90, sh - 70, 160, 40, "Powrót")

    def _ensure_fonts(self):
        if not self._fonts_init:
            self._font_title = pygame.font.SysFont("Consolas", 28, bold=True)
            self._font       = pygame.font.SysFont("Consolas", 15, bold=True)
            self._font_sm    = pygame.font.SysFont("Consolas", 13)
            self._fonts_init = True

    # ── public ────────────────────────────────────────────────────────────────

    @property
    def done(self):
        return self._done

    def reset(self):
        self._done      = False
        self._rebinding = None
        self._scroll_y  = 0

    # ── events ────────────────────────────────────────────────────────────────

    def handle_event(self, event):
        sw, sh = SCREEN_WIDTH, SCREEN_HEIGHT
        mx, my = pygame.mouse.get_pos()

        # If waiting for a key rebind
        if self._rebinding:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._rebinding = None
                else:
                    settings.rebind(self._rebinding, event.key)
                    self._rebinding = None
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._save_general()
            self._done = True
            return

        # Tab buttons
        self.btn_tab_gen.update(mx, my)
        self.btn_tab_ctrl.update(mx, my)
        if self.btn_tab_gen.handle_event(event):
            self._tab = TAB_GENERAL
        if self.btn_tab_ctrl.handle_event(event):
            self._tab = TAB_CONTROLS

        # Bottom buttons
        self.btn_back.update(mx, my)
        self.btn_reset.update(mx, my)
        if self.btn_back.handle_event(event):
            self._save_general()
            self._done = True
        if self.btn_reset.handle_event(event):
            from settings_manager import DEFAULT_BINDINGS
            settings.bindings.update(DEFAULT_BINDINGS)
            settings.save()

        if self._tab == TAB_GENERAL:
            self.sld_music.handle_event(event)
            self.sld_sounds.handle_event(event)
            self.tog_fps.handle_event(event)
            self.tog_coords.handle_event(event)

        elif self._tab == TAB_CONTROLS:
            # Scroll
            if event.type == pygame.MOUSEWHEEL:
                self._scroll_y = max(0, self._scroll_y - event.y * 24)

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                row_h = 38
                panel_y0 = 178 - self._scroll_y
                for i, action in enumerate(REBINDABLE_ACTIONS):
                    ry = panel_y0 + i * row_h
                    row_rect = pygame.Rect(sw//2 - 260, ry, 520, row_h - 4)
                    if row_rect.collidepoint(mx, my):
                        self._rebinding = action
                        break

    def _save_general(self):
        settings.music_vol   = self.sld_music.value
        settings.sound_vol   = self.sld_sounds.value
        settings.show_fps    = self.tog_fps.value
        settings.show_coords = self.tog_coords.value
        settings.save()

    # ── draw ──────────────────────────────────────────────────────────────────

    def draw(self, surf: pygame.Surface):
        self._ensure_fonts()
        sw, sh = surf.get_size()
        cx = sw // 2

        # Background
        surf.fill(UI_BG)
        for y in range(0, sh, 32):
            pygame.draw.line(surf, (25, 25, 38), (0, y), (sw, y))
        for x in range(0, sw, 32):
            pygame.draw.line(surf, (25, 25, 38), (x, 0), (x, sh))

        # Title
        t = self._font_title.render("USTAWIENIA", True, UI_ACCENT)
        surf.blit(t, (cx - t.get_width()//2, 60))
        pygame.draw.line(surf, UI_ACCENT, (cx-200, 100), (cx+200, 100), 1)

        # Tab buttons
        mx, my = pygame.mouse.get_pos()
        for btn, tab_id in [(self.btn_tab_gen, TAB_GENERAL),
                            (self.btn_tab_ctrl, TAB_CONTROLS)]:
            btn.update(mx, my)
            # highlight active tab
            if tab_id == self._tab:
                pygame.draw.rect(surf, UI_ACCENT_DARK, btn.rect, border_radius=6)
                pygame.draw.rect(surf, UI_ACCENT, btn.rect, 2, border_radius=6)
                lbl = self._font.render(btn.text, True, WHITE)
            else:
                pygame.draw.rect(surf, UI_PANEL_LIGHT if btn.hovered else UI_PANEL,
                                 btn.rect, border_radius=6)
                pygame.draw.rect(surf, UI_BORDER, btn.rect, 1, border_radius=6)
                lbl = self._font.render(btn.text, True, UI_TEXT)
            surf.blit(lbl, (btn.rect.x + btn.rect.w//2 - lbl.get_width()//2,
                            btn.rect.y + btn.rect.h//2 - lbl.get_height()//2))

        # Panel background
        panel_rect = pygame.Rect(cx - 300, 170, 600, sh - 240)
        pg = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pg.fill((20, 20, 35, 220))
        surf.blit(pg, panel_rect.topleft)
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, panel_rect, 1, border_radius=8)

        # Content
        if self._tab == TAB_GENERAL:
            self._draw_general(surf, cx, sh)
        else:
            self._draw_controls(surf, cx, sh, panel_rect)

        # Bottom buttons
        self.btn_reset.update(mx, my)
        self.btn_back.update(mx, my)
        self.btn_reset.draw(surf)
        self.btn_back.draw(surf)

        # Hint
        hint = self._font_sm.render("ESC – powrót", True, UI_TEXT_DIM)
        surf.blit(hint, (cx - hint.get_width()//2, sh - 22))

        # Rebinding overlay
        if self._rebinding:
            self._draw_rebind_overlay(surf, sw, sh)

    def _draw_general(self, surf, cx, sh):
        self.sld_music.draw(surf)
        self.sld_sounds.draw(surf)
        self.tog_fps.draw(surf)
        self.tog_coords.draw(surf)

    def _draw_controls(self, surf, cx, sh, panel_rect):
        # Clip to panel
        clip_rect = panel_rect.inflate(-4, -4)
        surf.set_clip(clip_rect)

        row_h   = 38
        base_y  = 178 - self._scroll_y
        mx, my  = pygame.mouse.get_pos()

        for i, action in enumerate(REBINDABLE_ACTIONS):
            ry = base_y + i * row_h
            if ry > sh - 180:
                break
            if ry < 168:
                continue

            row_rect = pygame.Rect(cx - 260, ry, 520, row_h - 4)
            hovered  = row_rect.collidepoint(mx, my)
            bg_c     = UI_PANEL_LIGHT if hovered else UI_PANEL
            if self._rebinding == action:
                bg_c = UI_ACCENT_DARK
            pygame.draw.rect(surf, bg_c, row_rect, border_radius=5)
            pygame.draw.rect(surf, UI_ACCENT if self._rebinding == action else UI_BORDER,
                             row_rect, 1, border_radius=5)

            label = self._font_sm.render(ACTION_LABELS.get(action, action), True, UI_TEXT)
            surf.blit(label, (row_rect.x + 12, ry + (row_h - 4)//2 - label.get_height()//2))

            kname = key_name(settings.key(action))
            ksurf = self._font.render(kname, True, UI_ACCENT if hovered else UI_TEXT_DIM)
            surf.blit(ksurf, (row_rect.right - ksurf.get_width() - 12,
                              ry + (row_h - 4)//2 - ksurf.get_height()//2))

            # Divider
            if i < len(REBINDABLE_ACTIONS) - 1:
                pygame.draw.line(surf, UI_BORDER,
                                 (row_rect.x, row_rect.bottom + 1),
                                 (row_rect.right, row_rect.bottom + 1), 1)

        surf.set_clip(None)

        # Scroll hint
        hint = self._font_sm.render("Scroll, aby przewinąć • Kliknij wiersz, aby przypisać klawisz",
                                    True, UI_TEXT_DIM)
        surf.blit(hint, (cx - hint.get_width()//2, panel_rect.bottom + 5))

    def _draw_rebind_overlay(self, surf, sw, sh):
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 160))
        surf.blit(ov, (0, 0))

        bw, bh = 380, 110
        bx, by = sw//2 - bw//2, sh//2 - bh//2
        bg = pygame.Surface((bw, bh), pygame.SRCALPHA)
        bg.fill((20, 20, 40, 245))
        surf.blit(bg, (bx, by))
        pygame.draw.rect(surf, UI_ACCENT, (bx, by, bw, bh), 2, border_radius=10)

        action = self._rebinding
        label  = ACTION_LABELS.get(action, action)
        t1 = self._font.render(f"Rebind: {label}", True, UI_ACCENT)
        t2 = self._font_sm.render("Wciśnij dowolny klawisz  (ESC = anuluj)", True, UI_TEXT_DIM)
        surf.blit(t1, (bx + bw//2 - t1.get_width()//2, by + 22))
        surf.blit(t2, (bx + bw//2 - t2.get_width()//2, by + 58))
