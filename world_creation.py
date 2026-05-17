"""
World creation screen – lets the player configure a new world before generating it.
"""
import pygame
import random
from constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    UI_BG, UI_PANEL, UI_PANEL_LIGHT, UI_BORDER, UI_BORDER_BRIGHT,
    UI_TEXT, UI_TEXT_DIM, UI_ACCENT, UI_ACCENT_DARK, UI_GREEN, UI_RED, UI_BLUE,
    WHITE, BLACK,
    MODE_SURVIVAL, MODE_CREATIVE, MODE_HARDCORE,
)
from ui_widgets import Button


class WorldCreationScreen:
    """
    Interactive panel for creating a new world.
    Usage:
        wcs = WorldCreationScreen()
        # each frame: wcs.update(dt); wcs.draw(surf); wcs.handle_event(evt)
        if wcs.done:
            name, mode, keep_items, seed = wcs.result
    """

    MODE_DESCS = {
        MODE_SURVIVAL: "Standardowe zasady. Możliwa utrata przedmiotów po śmierci.",
        MODE_CREATIVE: "Brak głodu/pragnienia i śmierci. Przeglądarka przedmiotów (B).",
        MODE_HARDCORE: "Głód i pragnienie 1.5× szybsze. Trudniejsze przeżycie.",
    }
    MODE_NAMES = {
        MODE_SURVIVAL: "Przetrwanie",
        MODE_CREATIVE: "Kreatywny",
        MODE_HARDCORE: "Hardcore",
    }
    MODE_COLORS = {
        MODE_SURVIVAL: (70, 180, 70),
        MODE_CREATIVE: (70, 130, 200),
        MODE_HARDCORE: (200, 60, 60),
    }

    def __init__(self, sw: int = SCREEN_WIDTH, sh: int = SCREEN_HEIGHT):
        self.sw, self.sh = sw, sh
        self.done   = False
        self.result = None  # (name, mode, keep_items, seed)

        self._font_title = None
        self._font_lbl   = None
        self._font       = None
        self._font_sm    = None

        # State
        self._world_name   = "NowySwiAt"
        self._name_active  = False
        self._mode         = MODE_SURVIVAL
        self._keep_items   = True
        self._seed_custom  = False
        self._seed_str     = str(random.randint(1, 999999))
        self._seed_active  = False

        # Panel geometry
        self._pw = 560
        self._ph = 440
        self._px = (sw - self._pw) // 2
        self._py = (sh - self._ph) // 2

        cx = self._px + self._pw // 2
        by = self._py + self._ph - 54

        # Mode buttons (side by side)
        mb_w = 148; mb_h = 48
        mb_gap = 8
        total_mb = 3 * mb_w + 2 * mb_gap
        mb_x = self._px + (self._pw - total_mb) // 2
        mb_y = self._py + 148
        modes = [MODE_SURVIVAL, MODE_CREATIVE, MODE_HARDCORE]
        self._mode_btns = []
        for i, m in enumerate(modes):
            self._mode_btns.append((m, Button(mb_x + i*(mb_w+mb_gap), mb_y, mb_w, mb_h,
                                               self.MODE_NAMES[m])))

        # Keep items toggle
        self._toggle_rect = pygame.Rect(self._px + 30, self._py + 250, 22, 22)

        # Seed toggle
        self._seed_toggle_rect = pygame.Rect(self._px + 30, self._py + 312, 22, 22)
        # Seed text field rect
        self._seed_field_rect = pygame.Rect(self._px + 60, self._py + 336, 160, 32)

        # Name field rect
        self._name_field_rect = pygame.Rect(self._px + 30, self._py + 64, self._pw - 60, 36)

        # Confirm / Back buttons
        self.btn_create = Button(cx - 120, by, 112, 42, "Stwórz")
        self.btn_back   = Button(cx +  10, by, 112, 42, "Wstecz")

        self._error_msg = ""
        self._cursor_blink = 0.0

    def _ensure_fonts(self):
        if self._font_title is None:
            self._font_title = pygame.font.SysFont("Consolas", 26, bold=True)
            self._font_lbl   = pygame.font.SysFont("Consolas", 14, bold=True)
            self._font       = pygame.font.SysFont("Consolas", 14)
            self._font_sm    = pygame.font.SysFont("Consolas", 12)

    def update(self, dt: float):
        self._cursor_blink = (self._cursor_blink + dt * 2.0) % 2.0

    def handle_event(self, event) -> bool:
        """Returns True if event consumed."""
        mx, my = pygame.mouse.get_pos()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.done = True
                self.result = None
                return True

            # World name typing
            if self._name_active:
                if event.key == pygame.K_BACKSPACE:
                    self._world_name = self._world_name[:-1]
                elif event.key == pygame.K_RETURN:
                    self._name_active = False
                elif len(self._world_name) < 32:
                    char = event.unicode
                    if char and char.isprintable():
                        self._world_name += char
                return True

            # Seed typing
            if self._seed_active and self._seed_custom:
                if event.key == pygame.K_BACKSPACE:
                    self._seed_str = self._seed_str[:-1]
                elif event.key == pygame.K_RETURN:
                    self._seed_active = False
                elif len(self._seed_str) < 12:
                    char = event.unicode
                    if char.isdigit():
                        self._seed_str += char
                return True

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Name field click
            if self._name_field_rect.collidepoint(mx, my):
                self._name_active = True
                self._seed_active = False
                return True
            else:
                self._name_active = False

            # Mode buttons
            for mode, btn in self._mode_btns:
                btn.update(mx, my)
                if btn.handle_event(event):
                    self._mode = mode
                    return True

            # Keep items toggle (survival only)
            if self._mode == MODE_SURVIVAL and self._toggle_rect.collidepoint(mx, my):
                self._keep_items = not self._keep_items
                return True

            # Seed toggle
            if self._seed_toggle_rect.collidepoint(mx, my):
                self._seed_custom = not self._seed_custom
                if not self._seed_custom:
                    self._seed_str = str(random.randint(1, 999999))
                self._seed_active = False
                return True

            # Seed field click
            if self._seed_custom and self._seed_field_rect.collidepoint(mx, my):
                self._seed_active = True
                self._name_active = False
                return True
            else:
                self._seed_active = False

            # Create button
            self.btn_create.update(mx, my)
            if self.btn_create.handle_event(event):
                name = self._world_name.strip() or "NowySwiAt"
                try:
                    seed = int(self._seed_str) if self._seed_custom and self._seed_str else None
                except ValueError:
                    seed = None
                if seed is None:
                    seed = random.randint(1, 999999)
                keep = self._keep_items if self._mode == MODE_SURVIVAL else True
                self.result = (name, self._mode, keep, seed)
                self.done = True
                return True

            # Back button
            self.btn_back.update(mx, my)
            if self.btn_back.handle_event(event):
                self.done = True
                self.result = None
                return True

        # Update button hover states
        for _, btn in self._mode_btns:
            btn.update(mx, my)
        self.btn_create.update(mx, my)
        self.btn_back.update(mx, my)
        return False

    def draw(self, surf: pygame.Surface):
        self._ensure_fonts()
        sw, sh = surf.get_size()
        px, py, pw, ph = self._px, self._py, self._pw, self._ph

        # Semi-transparent dark overlay
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 180))
        surf.blit(ov, (0, 0))

        # Panel
        bg = pygame.Surface((pw, ph), pygame.SRCALPHA)
        bg.fill((14, 14, 28, 252))
        surf.blit(bg, (px, py))
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, (px, py, pw, ph), 2, border_radius=14)
        pygame.draw.rect(surf, (60, 60, 100, 60), (px+4, py+4, pw-8, ph-8), 1, border_radius=12)

        # Title
        title = self._font_title.render("NOWY ŚWIAT", True, UI_ACCENT)
        surf.blit(title, (px + pw//2 - title.get_width()//2, py + 14))
        pygame.draw.line(surf, UI_ACCENT, (px+20, py+46), (px+pw-20, py+46), 1)

        # World name label + field
        lbl = self._font_lbl.render("Nazwa świata:", True, UI_TEXT)
        surf.blit(lbl, (px+30, py+50))
        r = self._name_field_rect
        border_c = UI_BORDER_BRIGHT if self._name_active else UI_BORDER
        pygame.draw.rect(surf, UI_PANEL_LIGHT, r, border_radius=5)
        pygame.draw.rect(surf, border_c, r, 2, border_radius=5)
        name_txt = self._world_name
        if self._name_active and int(self._cursor_blink) % 2 == 0:
            name_txt += "|"
        nt = self._font.render(name_txt, True, UI_TEXT)
        surf.blit(nt, (r.x+6, r.y + (r.h - nt.get_height())//2))

        # Mode label
        mode_lbl = self._font_lbl.render("Tryb gry:", True, UI_TEXT)
        surf.blit(mode_lbl, (px+30, py+132))

        # Mode buttons
        mx2, my2 = pygame.mouse.get_pos()
        for mode, btn in self._mode_btns:
            btn.update(mx2, my2)
            # Override colors based on selection
            is_sel = (self._mode == mode)
            col = self.MODE_COLORS[mode]
            if is_sel:
                pygame.draw.rect(surf, (*col, 255),
                                 (btn.rect.x, btn.rect.y, btn.rect.w, btn.rect.h),
                                 border_radius=6)
            else:
                pygame.draw.rect(surf, UI_PANEL,
                                 (btn.rect.x, btn.rect.y, btn.rect.w, btn.rect.h),
                                 border_radius=6)
                pygame.draw.rect(surf, (*col, 200),
                                 (btn.rect.x, btn.rect.y, btn.rect.w, btn.rect.h), 2,
                                 border_radius=6)
            label_c = BLACK if is_sel else UI_TEXT
            lf = self._font_lbl.render(self.MODE_NAMES[mode], True, label_c)
            surf.blit(lf, (btn.rect.x + btn.rect.w//2 - lf.get_width()//2,
                           btn.rect.y + btn.rect.h//2 - lf.get_height()//2))

        # Mode description
        desc = self.MODE_DESCS.get(self._mode, "")
        desc_col = self.MODE_COLORS.get(self._mode, UI_TEXT_DIM)
        dlines = []
        words = desc.split()
        line = ""
        for w in words:
            test = (line + " " + w).strip()
            tw = self._font_sm.render(test, True, (0,0,0))
            if tw.get_width() > pw - 60:
                dlines.append(line)
                line = w
            else:
                line = test
        if line:
            dlines.append(line)
        for i, dl in enumerate(dlines):
            dt = self._font_sm.render(dl, True, desc_col)
            surf.blit(dt, (px+30, py+204 + i*16))

        # Keep items toggle (survival only)
        if self._mode == MODE_SURVIVAL:
            tr = self._toggle_rect
            pygame.draw.rect(surf, UI_PANEL_LIGHT, tr, border_radius=3)
            pygame.draw.rect(surf, UI_BORDER_BRIGHT, tr, 1, border_radius=3)
            if self._keep_items:
                pygame.draw.rect(surf, UI_GREEN,
                                 (tr.x+3, tr.y+3, tr.w-6, tr.h-6), border_radius=2)
            ki_lbl = self._font.render("Zezwól na utratę itemów po śmierci", True, UI_TEXT)
            surf.blit(ki_lbl, (tr.x + tr.w + 8, tr.y + (tr.h - ki_lbl.get_height())//2))
            note = self._font_sm.render(
                "(jeśli włączone: zachowasz przedmioty po śmierci)" if self._keep_items
                else "(wyłączone: tracisz przedmioty po śmierci)", True, UI_TEXT_DIM)
            surf.blit(note, (tr.x + tr.w + 8, tr.y + tr.h))

        # Seed section
        seed_y = py + 312
        sr = self._seed_toggle_rect
        pygame.draw.rect(surf, UI_PANEL_LIGHT, sr, border_radius=3)
        pygame.draw.rect(surf, UI_BORDER_BRIGHT, sr, 1, border_radius=3)
        if self._seed_custom:
            pygame.draw.rect(surf, UI_ACCENT,
                             (sr.x+3, sr.y+3, sr.w-6, sr.h-6), border_radius=2)
        seed_lbl = self._font.render("Własny seed:", True, UI_TEXT)
        surf.blit(seed_lbl, (sr.x + sr.w + 8, sr.y + (sr.h - seed_lbl.get_height())//2))

        if self._seed_custom:
            fr = self._seed_field_rect
            border_c2 = UI_BORDER_BRIGHT if self._seed_active else UI_BORDER
            pygame.draw.rect(surf, UI_PANEL_LIGHT, fr, border_radius=4)
            pygame.draw.rect(surf, border_c2, fr, 1, border_radius=4)
            seed_display = self._seed_str
            if self._seed_active and int(self._cursor_blink) % 2 == 0:
                seed_display += "|"
            st = self._font.render(seed_display or "...", True, UI_TEXT)
            surf.blit(st, (fr.x+6, fr.y + (fr.h - st.get_height())//2))
        else:
            rand_note = self._font_sm.render(f"Losowy seed: {self._seed_str}", True, UI_TEXT_DIM)
            surf.blit(rand_note, (sr.x + sr.w + 8, sr.y + sr.h + 2))

        # Confirm / Back buttons
        self.btn_create.draw(surf)
        self.btn_back.draw(surf)
