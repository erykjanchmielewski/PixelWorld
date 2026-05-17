"""
Pixel-art sprite generation – Terraria-style top-down look.
All tiles 32×32.  Trees use a larger 48×48 surface (SRCALPHA) so
the canopy overhangs adjacent tiles for a nicer look.
"""

import pygame
import random
import math
from constants import (
    TILE_SIZE,
    TILE_GRASS, TILE_DIRT, TILE_STONE, TILE_WATER,
    TILE_SAND, TILE_WOOD_FLOOR, TILE_STONE_WALL,
    TILE_TREE, TILE_PATH, TILE_DEEP_WATER, TILE_CHEST, TILE_STUMP,
    TILE_WOOD_WALL, TILE_STONE_BRICK, TILE_CAMPFIRE, TILE_TORCH_PLACED,
    TILE_MINE_ENTRANCE, TILE_CRAFTING_TABLE,
    TILE_COAL_ORE, TILE_IRON_ORE, TILE_APPLE_TREE,
    TILE_BERRY_BUSH, TILE_MUSHROOM_PATCH, TILE_GRAVESTONE,
    TILE_FARMLAND, TILE_CROP_WHEAT, TILE_CROP_TOMATO,
    TILE_CROP_CABBAGE, TILE_CROP_CORN, TILE_FURNACE, TILE_GOLD_ORE,
    TILE_SNOW,
)

TS = TILE_SIZE   # shorthand

_tile_cache:      dict[int, pygame.Surface] = {}
_item_cache:      dict[str, pygame.Surface] = {}
_water_frames:    list[pygame.Surface]       = []
_water_tick       = 0
_water_timer      = 0.0
_campfire_frames: list[pygame.Surface]       = []
_campfire_tick    = 0
_campfire_timer   = 0.0
_crop_cache:      dict[tuple, pygame.Surface] = {}   # (tile_id, ready) → surface

# ── helpers ───────────────────────────────────────────────────────────────────

def _s(w=TS, h=TS, alpha=False) -> pygame.Surface:
    flags = pygame.SRCALPHA if alpha else 0
    s = pygame.Surface((w, h), flags)
    if not alpha:
        s.fill((0, 0, 0))
    return s

def _px(surf, x, y, c):
    if 0 <= x < surf.get_width() and 0 <= y < surf.get_height():
        surf.set_at((x, y), c)

def _r(surf, x, y, w, h, c):
    pygame.draw.rect(surf, c, (x, y, w, h))

def _scatter(surf, rng, n, colors, min_x=0, max_x=None, min_y=0, max_y=None):
    if max_x is None: max_x = surf.get_width() - 1
    if max_y is None: max_y = surf.get_height() - 1
    for _ in range(n):
        x = rng.randint(min_x, max_x)
        y = rng.randint(min_y, max_y)
        _px(surf, x, y, rng.choice(colors))

def _lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

# ── tile sprites ──────────────────────────────────────────────────────────────

def _make_grass() -> pygame.Surface:
    rng = random.Random(1001)
    s = _s()
    BASE   = (88, 155, 68)
    DARK   = (62, 118, 45)
    BRIGHT = (118, 188, 90)
    MID    = (105, 170, 78)
    SOIL   = (108, 78, 45)
    BLADE  = (52, 175, 52)

    s.fill(BASE)

    # noise patches
    for _ in range(120):
        x, y = rng.randint(0, TS-1), rng.randint(0, TS-1)
        _px(s, x, y, rng.choice([DARK, DARK, MID, BRIGHT]))

    # slightly darker lower edge (soil hint)
    for x in range(TS):
        for y in range(TS-3, TS):
            c = s.get_at((x, y))[:3]
            mixed = _lerp_color(c, SOIL, 0.18)
            _px(s, x, y, mixed)

    # grass blades in top area
    for _ in range(14):
        bx = rng.randint(1, TS-3)
        by = rng.randint(2, 14)
        col = rng.choice([BLADE, BRIGHT, MID])
        pygame.draw.line(s, col, (bx, by+2), (bx + rng.choice([-1,0,1]), by), 1)

    # occasional tiny flower
    for _ in range(3):
        fx = rng.randint(2, TS-3)
        fy = rng.randint(4, TS-4)
        if rng.random() < 0.4:
            col = rng.choice([(230, 210, 60), (250, 200, 200), (200, 200, 250)])
            _px(s, fx, fy, col)

    return s

def _make_snow() -> pygame.Surface:
    rng = random.Random(1031)
    s = _s()
    BASE  = (218, 228, 242)
    DARK  = (178, 195, 215)
    LIGHT = (245, 250, 255)
    s.fill(BASE)
    for _ in range(120):
        x, y = rng.randint(0, TS-1), rng.randint(0, TS-1)
        _px(s, x, y, rng.choice([DARK, DARK, LIGHT, BASE, BASE]))
    # Sparkle glints
    for _ in range(18):
        sx2 = rng.randint(1, TS-2); sy2 = rng.randint(1, TS-2)
        pygame.draw.circle(s, (255, 255, 255), (sx2, sy2), 1)
    # Soft shadow patches
    for _ in range(6):
        sx2 = rng.randint(2, TS-4); sy2 = rng.randint(2, TS-4)
        pygame.draw.ellipse(s, DARK, (sx2, sy2, rng.randint(3,7), rng.randint(2,4)))
    # Subtle blue tint at bottom edge
    for x in range(TS):
        for y in range(TS-3, TS):
            c = s.get_at((x, y))[:3]
            mixed = _lerp_color(c, (160, 185, 220), 0.2)
            _px(s, x, y, mixed)
    return s

def _make_dirt() -> pygame.Surface:
    rng = random.Random(1002)
    s = _s()
    BASE  = (132, 92, 52)
    DARK  = (98,  66, 32)
    LIGHT = (162, 118, 72)
    STONE = (110, 102, 98)

    s.fill(BASE)
    _scatter(s, rng, 120, [DARK, DARK, LIGHT])

    # pebbles
    for _ in range(7):
        px2 = rng.randint(2, TS-4)
        py2 = rng.randint(2, TS-4)
        pygame.draw.ellipse(s, STONE, (px2, py2, rng.randint(2,4), rng.randint(2,3)))
        pygame.draw.ellipse(s, _lerp_color(STONE, (200,200,200), 0.35),
                            (px2, py2, rng.randint(2,4), rng.randint(2,3)), 1)

    # top edge highlight
    for x in range(TS):
        _px(s, x, 0, LIGHT)
        _px(s, x, 1, _lerp_color(LIGHT, BASE, 0.5))
    return s

def _make_stone() -> pygame.Surface:
    rng = random.Random(1003)
    s = _s()
    BASE   = (105, 108, 118)
    DARK   = (72,  75,  85)
    LIGHT  = (148, 152, 162)
    CRACK  = (55,  58,  68)
    SHINE  = (180, 185, 195)

    s.fill(BASE)
    _scatter(s, rng, 100, [DARK, DARK, LIGHT, BASE])

    # block pattern (large cracks)
    patterns = [
        [(0, TS//2, TS, 1, CRACK)],
        [(TS//3, 0, 1, TS//2, CRACK)],
        [(2*TS//3, TS//2, 1, TS//2, CRACK)],
    ]
    for pat in patterns:
        for x, y, w, h, c in pat:
            _r(s, x, y, w, h, c)

    # small jagged crack detail
    for _ in range(3):
        sx2 = rng.randint(2, TS-8)
        sy2 = rng.randint(2, TS-8)
        ex2 = sx2 + rng.randint(3, 8)
        ey2 = sy2 + rng.randint(-3, 3)
        pygame.draw.line(s, CRACK, (sx2, sy2), (ex2, ey2), 1)

    # shine pixels (top-left lighting)
    _scatter(s, rng, 15, [SHINE], 0, TS//2, 0, TS//2)
    return s

def _make_water_frame(phase: int) -> pygame.Surface:
    rng = random.Random(1004 + phase * 17)
    s = _s()
    DEEP   = (28, 88, 172)
    MID    = (48, 130, 215)
    SURF   = (78, 165, 245)
    FOAM   = (148, 210, 255)
    SPARK  = (220, 240, 255)

    # gradient fill deep→mid
    for y in range(TS):
        t = y / TS
        row_c = _lerp_color(MID, DEEP, t * 0.6)
        for x in range(TS):
            _px(s, x, y, row_c)

    # animated wave lines
    for band in range(3):
        base_y = (band * 11 + phase * 4) % TS
        for x in range(TS):
            wy = (base_y + int(3 * __import__('math').sin((x + phase * 5) * 0.35))) % TS
            _px(s, x, wy, SURF)
            _px(s, x, (wy + 1) % TS, MID)

    # foam specks
    _scatter(s, rng, 12, [FOAM], 0, TS-1, 0, TS//2)

    # sparkle pixels (animated)
    for _ in range(4):
        spx = (rng.randint(0, TS-1) + phase * 7) % TS
        spy = (rng.randint(0, TS-1) + phase * 3) % TS
        _px(s, spx, spy, SPARK)

    return s

def _make_sand() -> pygame.Surface:
    rng = random.Random(1005)
    s = _s()
    BASE  = (198, 178, 120)
    DARK  = (165, 145, 90)
    LIGHT = (225, 208, 148)
    RIP   = (185, 165, 108)  # ripple color

    s.fill(BASE)
    _scatter(s, rng, 90, [DARK, LIGHT, RIP])

    # subtle diagonal dune shadows
    for i in range(0, TS, 8):
        pygame.draw.line(s, RIP, (i, 0), (0, i), 1)
        pygame.draw.line(s, LIGHT, (i+1, 0), (1, i+1), 1)

    _scatter(s, rng, 8, [DARK], 0, TS-1, 0, TS-1)  # pebbles
    return s

def _make_wood_floor() -> pygame.Surface:
    rng = random.Random(1006)
    s = _s()
    BASE   = (152, 108, 56)
    DARK   = (112, 76,  32)
    LIGHT  = (178, 135, 78)
    GRAIN  = (132, 92,  44)
    KNOT   = (88,  58,  22)

    s.fill(BASE)

    # horizontal planks every 8px
    for row in range(0, TS, 8):
        pygame.draw.line(s, DARK, (0, row), (TS, row), 1)
        pygame.draw.line(s, LIGHT, (0, row+1), (TS, row+1), 1)

    # vertical plank separators (offset per row)
    offsets = [0, 16, 8, 24]
    for row_i, row in enumerate(range(0, TS, 8)):
        ox = offsets[row_i % 4]
        for col in range(0, TS + 1, 16):
            x = (col + ox) % TS
            pygame.draw.line(s, DARK, (x, row), (x, row + 7), 1)

    # grain texture
    _scatter(s, rng, 40, [GRAIN, LIGHT])

    # knot circles
    for _ in range(2):
        kx = rng.randint(4, TS-5)
        ky = rng.randint(4, TS-5)
        pygame.draw.ellipse(s, KNOT, (kx, ky, 4, 3))
        pygame.draw.ellipse(s, GRAIN, (kx+1, ky+1, 2, 1))

    return s

def _make_stone_wall() -> pygame.Surface:
    rng = random.Random(1007)
    s = _s()
    BASE   = (55, 58, 68)
    DARK   = (35, 38, 48)
    LIGHT  = (82, 86, 98)
    MORTAR = (28, 30, 38)

    s.fill(BASE)

    # brick rows at y=0..11, 12..23, 24..31
    brick_rows = [(0, 11), (12, 23), (24, 31)]
    col_offsets = [0, 12, 6]
    for row_i, (y0, y1) in enumerate(brick_rows):
        ox = col_offsets[row_i % 3]
        # horizontal mortar line
        pygame.draw.line(s, MORTAR, (0, y0), (TS, y0), 1)
        # vertical mortar columns
        for col in range(0, TS + 1, 12):
            x = (col + ox) % TS
            pygame.draw.line(s, MORTAR, (x, y0+1), (x, y1), 1)
        # brick highlights
        for col in range(0, TS, 12):
            bx = (col + ox) % TS
            pygame.draw.line(s, LIGHT, (bx+1, y0+2), (bx+8, y0+2), 1)
            pygame.draw.line(s, DARK,  (bx+1, y1-1), (bx+8, y1-1), 1)

    _scatter(s, rng, 30, [DARK, LIGHT])
    # top border darkness
    pygame.draw.rect(s, DARK, (0, 0, TS, 2))
    return s

def _make_tree() -> pygame.Surface:
    """80×80 SRCALPHA – lush canopy made of overlapping leaf clusters + detailed trunk."""
    W   = 80
    s   = pygame.Surface((W, W), pygame.SRCALPHA)
    rng = random.Random(1008)

    # Palette
    SHADOW  = (8,   32,  6,  120)
    LEAF_BK = (18,  62,  14, 255)   # darkest, back/shadow leaves
    LEAF_D  = (28,  88,  22, 255)
    LEAF_M  = (44, 120,  36, 255)
    LEAF_L  = (65, 152,  50, 255)
    LEAF_H  = (92, 185,  68, 255)   # lit top
    LEAF_S  = (118,215,  88, 255)   # specular spots
    TRUNK   = (88,  54,  20, 255)
    TRUNK_L = (122, 82,  38, 255)
    BARK    = (62,  36,  10, 255)
    ROOT    = (72,  44,  16, 255)

    cx, cy = 40, 34   # canopy centre

    # ── Ground shadow ─────────────────────────────────────────────────────────
    pygame.draw.ellipse(s, SHADOW, (cx-18, cy+16, 38, 12))

    # ── Leaf clusters (back to front) ─────────────────────────────────────────
    # Back layer: dark clusters around perimeter
    back_centres = [
        (-16,-10),(0,-18),(16,-10),(20,0),(16,10),(0,14),(-16,10),(-20,0)
    ]
    for (dx,dy) in back_centres:
        pygame.draw.ellipse(s, LEAF_BK,
                            (cx+dx-8, cy+dy-7, 16, 13))
        pygame.draw.ellipse(s, LEAF_D,
                            (cx+dx-6, cy+dy-5, 12, 10))

    # Mid layer
    for (dx,dy) in [(-10,-8),(5,-12),(14,-4),(12,6),(0,10),(-12,5)]:
        pygame.draw.ellipse(s, LEAF_M, (cx+dx-8, cy+dy-7, 16, 13))
        pygame.draw.ellipse(s, LEAF_L, (cx+dx-5, cy+dy-5, 10,  9))

    # Main body fill
    pygame.draw.ellipse(s, LEAF_M, (cx-18, cy-14, 36, 28))
    pygame.draw.ellipse(s, LEAF_L, (cx-14, cy-11, 28, 22))

    # Front clusters (lighter, higher up = lit)
    front_centres = [(-8,-6),(2,-10),(10,-6),(8,2),(0,6),(-8,2)]
    for (dx,dy) in front_centres:
        pygame.draw.ellipse(s, LEAF_L, (cx+dx-6, cy+dy-5, 12,10))
        pygame.draw.ellipse(s, LEAF_H, (cx+dx-4, cy+dy-3,  8, 7))

    # Bright top highlight cluster
    pygame.draw.ellipse(s, LEAF_H, (cx-7, cy-9, 14, 11))
    pygame.draw.ellipse(s, LEAF_S, (cx-4, cy-8,  8,  7))
    pygame.draw.circle(s, LEAF_S,  (cx, cy-6), 3)

    # ── Individual pixel leaf details ─────────────────────────────────────────
    for _ in range(55):
        lx = cx + rng.randint(-20, 20)
        ly = cy + rng.randint(-16, 14)
        col = rng.choice([LEAF_D, LEAF_M, LEAF_L, LEAF_H, LEAF_BK, LEAF_S])
        sz  = rng.choice([1,1,1,2,2,3])
        if sz == 1:
            _px(s, lx, ly, col)
        else:
            pygame.draw.ellipse(s, col, (lx, ly, sz+1, sz))

    # ── Trunk ─────────────────────────────────────────────────────────────────
    tx, ty = cx-5, cy+12
    _r(s, tx,   ty,    10, 22, TRUNK)
    _r(s, tx+1, ty+1,   4, 20, TRUNK_L)
    _r(s, tx+5, ty+2,   2, 16, BARK)
    # Bark lines
    for i in range(0, 20, 4):
        bx0 = rng.randint(tx, tx+3)
        pygame.draw.line(s, BARK, (bx0, ty+i), (bx0+3, ty+i+3), 1)
    # Roots
    for (rdx, rdy, rdx2, rdy2) in [(-6,18,-9,24),(8,18,11,24),(-2,22,-3,28),(4,22,5,28)]:
        pygame.draw.line(s, ROOT, (cx+rdx, ty+rdy), (cx+rdx2, ty+rdy2), 2)
        pygame.draw.line(s, TRUNK_L, (cx+rdx, ty+rdy), (cx+rdx+1, ty+rdy+2), 1)

    return s

def _make_stump() -> pygame.Surface:
    rng = random.Random(1009)
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    OUTER  = (92,  60, 25, 255)
    MID    = (125, 88, 42, 255)
    INNER  = (155, 112, 62, 255)
    RINGS  = (108, 74,  32, 255)
    GRAIN  = (82,  52,  18, 255)
    SAP    = (195, 160, 85, 255)

    cx, cy, r = TS//2, TS//2, 12
    pygame.draw.ellipse(s, (18, 55, 14, 120), (cx-r+2, cy-r+5, r*2, r+4))  # shadow
    pygame.draw.circle(s, OUTER,  (cx, cy), r)
    pygame.draw.circle(s, MID,    (cx, cy), r-2)
    pygame.draw.circle(s, INNER,  (cx, cy), r-5)
    pygame.draw.circle(s, RINGS,  (cx, cy), r-7)
    pygame.draw.circle(s, MID,    (cx, cy), r-9)

    # grain lines across surface
    for angle_deg in range(0, 180, 30):
        import math
        angle = math.radians(angle_deg)
        dx = int(math.cos(angle) * (r-2))
        dy = int(math.sin(angle) * (r-2))
        pygame.draw.line(s, GRAIN, (cx-dx, cy-dy), (cx+dx, cy+dy), 1)

    # sap drop
    _px(s, cx+2, cy-3, SAP)
    _px(s, cx+2, cy-2, SAP)

    # outline
    pygame.draw.circle(s, OUTER, (cx, cy), r, 1)
    return s

def _make_path() -> pygame.Surface:
    rng = random.Random(1010)
    s = _s()
    BASE  = (165, 138, 88)
    DARK  = (138, 112, 65)
    LIGHT = (192, 165, 108)
    PEBBLE= (120, 110, 100)

    s.fill(BASE)
    _scatter(s, rng, 80, [DARK, LIGHT])

    # worn wheel track lines
    for ox in [7, 22]:
        pygame.draw.line(s, DARK, (ox, 0), (ox, TS), 2)
        pygame.draw.line(s, LIGHT, (ox+1, 0), (ox+1, TS), 1)

    # pebbles
    for _ in range(6):
        px2 = rng.randint(1, TS-3)
        py2 = rng.randint(1, TS-3)
        pygame.draw.ellipse(s, PEBBLE, (px2, py2, 3, 2))
    return s

def _make_deep_water() -> pygame.Surface:
    s = _make_water_frame(0)
    ov = pygame.Surface((TS, TS), pygame.SRCALPHA)
    ov.fill((0, 0, 25, 90))
    s.blit(ov, (0, 0))
    return s

def _make_chest() -> pygame.Surface:
    s = _s()
    rng = random.Random(2001)

    # ── Colors ──────────────────────────────────────────────────────────────
    OUTLINE   = (42,  24,   5)
    WOOD_DARK = (88,  52,  14)
    WOOD_MID  = (145, 92,  32)
    WOOD_LITE = (188, 132, 58)
    WOOD_PLNK = (165, 108, 42)
    LID_TOP   = (205, 155, 72)
    METAL     = (88,  78,  52)
    METAL_L   = (148, 135, 95)
    METAL_D   = (55,  48,  28)
    LOCK_GOLD = (228, 195, 68)
    LOCK_DARK = (155, 128, 35)
    RIVET     = (215, 185, 72)
    HINGE     = (72,  62,  40)

    s.fill(OUTLINE)

    # ── Body (lower 20px) ────────────────────────────────────────────────────
    # Wood panel with vertical planks
    _r(s, 2, 13, 28, 17, WOOD_MID)
    # Vertical plank dividers
    for bx in range(2, 30, 7):
        pygame.draw.line(s, WOOD_DARK, (bx, 13), (bx, 29), 1)
        pygame.draw.line(s, WOOD_LITE, (bx+1, 13), (bx+1, 29), 1)
    # Horizontal grain lines
    for gy in range(16, 30, 5):
        pygame.draw.line(s, WOOD_DARK, (3, gy), (29, gy), 1)
    # Bottom highlight
    _r(s, 2, 28, 28, 2, WOOD_DARK)

    # ── Metal corner brackets (body) ─────────────────────────────────────────
    for bx in [1, 27]:
        pygame.draw.line(s, METAL,   (bx, 13), (bx, 30), 1)
        pygame.draw.line(s, METAL_L, (bx+1, 14), (bx+1, 28), 1)
    # Horizontal metal band mid-body
    _r(s, 2, 19, 28, 3, METAL)
    pygame.draw.line(s, METAL_L, (2, 20), (29, 20), 1)

    # ── Lid (upper 10px) ─────────────────────────────────────────────────────
    _r(s, 2, 3, 28, 10, WOOD_PLNK)
    # Lid plank lines
    for bx in range(2, 30, 9):
        pygame.draw.line(s, WOOD_DARK, (bx, 3), (bx, 12), 1)
    # Top highlight (light comes from top)
    _r(s, 2, 3, 28, 2, LID_TOP)
    # Bottom edge of lid (shadow)
    pygame.draw.line(s, METAL_D, (2, 12), (29, 12), 1)
    # Metal hinge on lid top
    for hx in [5, 15, 25]:
        pygame.draw.rect(s, HINGE, (hx, 2, 3, 2))
        pygame.draw.rect(s, METAL_L, (hx+1, 2, 1, 1))

    # ── Metal frame dividing lid/body ─────────────────────────────────────────
    _r(s, 1, 12, 30, 2, METAL)
    pygame.draw.line(s, METAL_L, (1, 12), (30, 12), 1)

    # ── Lock (center) ─────────────────────────────────────────────────────────
    # Hasp plate
    pygame.draw.rect(s, METAL, (12, 8, 8, 7), border_radius=1)
    pygame.draw.rect(s, METAL_L, (13, 9, 6, 5), border_radius=1)
    # Keyhole
    pygame.draw.circle(s, LOCK_GOLD, (16, 11), 2)
    pygame.draw.rect(s,  LOCK_GOLD, (15, 11, 2, 2))
    pygame.draw.circle(s, LOCK_DARK, (16, 11), 1)
    # Lock rivets
    for rx2, ry2 in [(12,8),(19,8),(12,14),(19,14)]:
        pygame.draw.circle(s, RIVET, (rx2, ry2), 1)

    # ── Corner metal caps ─────────────────────────────────────────────────────
    for cx2, cy2 in [(2,3),(28,3),(2,28),(28,28)]:
        pygame.draw.rect(s, METAL, (cx2-1, cy2-1, 3, 3))
        pygame.draw.circle(s, RIVET, (cx2, cy2), 1)

    # ── Scratch/wear detail ───────────────────────────────────────────────────
    for _ in range(8):
        wx = rng.randint(3, 28)
        wy = rng.randint(14, 27)
        _px(s, wx, wy, WOOD_LITE)

    # ── Outline ───────────────────────────────────────────────────────────────
    pygame.draw.rect(s, OUTLINE, (0, 0, TS, TS), 2)
    return s

# ── Buildable tile sprites ────────────────────────────────────────────────────

def _make_wood_wall() -> pygame.Surface:
    rng = random.Random(3001)
    s = _s()
    PLANK  = (118, 78, 32)
    DARK   = (78, 46, 14)
    LIGHT  = (155, 108, 52)
    GRAIN  = (95, 60, 22)
    NAIL   = (188, 168, 118)

    s.fill(DARK)
    # Horizontal plank bands
    band_heights = [0, 11, 22]
    for by in band_heights:
        bh = 10 if by < 22 else 9
        _r(s, 1, by+1, TS-2, bh, PLANK)
        # Plank top edge highlight
        pygame.draw.line(s, LIGHT, (1, by+1), (TS-2, by+1), 1)
        # Plank bottom shadow
        pygame.draw.line(s, DARK,  (1, by+bh), (TS-2, by+bh), 1)
        # Grain texture
        for _ in range(8):
            gx = rng.randint(2, TS-4)
            gy = rng.randint(by+2, by+bh-1)
            pygame.draw.line(s, GRAIN, (gx, gy), (gx+rng.randint(2,5), gy), 1)
        # Nails on each plank
        for nx in [4, TS-5]:
            cy2 = by + bh//2
            pygame.draw.circle(s, NAIL, (nx, cy2), 1)
    # Vertical wood supports on sides
    pygame.draw.line(s, DARK,  (0,  0), (0,  TS), 2)
    pygame.draw.line(s, DARK,  (TS-1,0),(TS-1,TS), 2)
    pygame.draw.line(s, LIGHT, (1,  0), (1,  TS), 1)
    return s

def _make_stone_brick() -> pygame.Surface:
    rng = random.Random(3002)
    s = _s()
    BRICK  = (158, 85, 48)
    MORTAR = (105, 92, 82)
    LIGHT  = (185, 110, 68)
    DARK   = (118, 55, 28)
    SHADOW = (88, 38, 18)

    s.fill(MORTAR)
    # Two rows of bricks with offset pattern
    brick_defs = [
        # (x, y, w, h)  row0
        (1, 1, 14, 13), (17, 1, 13, 13),
        # row1 (offset)
        (1, 16, 8, 14), (11, 16, 13, 14), (26, 16, 5, 14),
    ]
    for (bx, by, bw, bh) in brick_defs:
        pygame.draw.rect(s, BRICK, (bx, by, bw, bh))
        # Highlight top-left
        pygame.draw.line(s, LIGHT, (bx, by), (bx+bw-2, by), 1)
        pygame.draw.line(s, LIGHT, (bx, by), (bx, by+bh-2), 1)
        # Shadow bottom-right
        pygame.draw.line(s, SHADOW, (bx, by+bh-1), (bx+bw-1, by+bh-1), 1)
        pygame.draw.line(s, SHADOW, (bx+bw-1, by), (bx+bw-1, by+bh-1), 1)
        # Random surface noise
        for _ in range(4):
            rx2 = rng.randint(bx+1, bx+bw-3)
            ry2 = rng.randint(by+1, by+bh-3)
            _px(s, rx2, ry2, rng.choice([LIGHT, DARK]))
    pygame.draw.rect(s, MORTAR, (0, 0, TS, TS), 1)
    return s

def _make_campfire_frame(frame: int) -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    rng = random.Random(3003 + frame * 97)
    LOG   = (108, 65, 22, 255)
    LOG_L = (148, 95, 40, 255)
    ASH   = (72,  68, 62, 255)
    COAL  = (38,  35, 30, 255)
    glow_a = (180, 200, 210, 195)[frame]
    GLOW  = (200, 110, 30, glow_a)
    F1    = (255, 130, 20, 255)
    F2    = (255, (200, 210, 195, 205)[frame], 40, 255)
    F3    = (255, 240, 120, 255)

    # Ash pit base (static)
    pygame.draw.ellipse(s, ASH,  (6, 18, 20, 10))
    pygame.draw.ellipse(s, COAL, (8, 20, 16,  7))

    # Crossed logs (static)
    pygame.draw.line(s, LOG,   (4, 25), (27, 15), 4)
    pygame.draw.line(s, LOG_L, (5, 24), (27, 14), 2)
    pygame.draw.line(s, LOG,   (4, 15), (27, 25), 4)
    pygame.draw.line(s, LOG_L, (5, 15), (27, 24), 2)

    # Glow halo – shifts per frame
    gx, gy = [(0,0),(-1,-1),(0,-1),(1,0)][frame]
    pygame.draw.ellipse(s, GLOW, (8+gx, 10+gy, 16, 12))

    # Flame shapes per frame
    flame_data = [
        ([(16, 4),(20,11),(17,13),(16,11),(15,13),(12,11)],
         [(16, 6),(19,11),(16,12),(13,11)],
         [(16, 8),(18,11),(16,12),(14,11)], (16,8)),
        ([(15, 3),(19,10),(16,12),(14,10),(13,12),(11,10)],
         [(15, 5),(18,10),(15,11),(12,10)],
         [(15, 7),(17,10),(14,11),(13,10)], (15,7)),
        ([(16, 5),(21,12),(18,13),(16,12),(14,13),(11,12)],
         [(16, 7),(20,12),(16,13),(12,12)],
         [(16, 9),(19,12),(16,13),(13,12)], (16,9)),
        ([(17, 3),(21,10),(18,12),(17,10),(16,13),(14,10)],
         [(17, 5),(20,10),(17,11),(15,10)],
         [(17, 7),(19,10),(17,11),(15,10)], (17,7)),
    ]
    pts_outer, pts_mid, pts_inner, core = flame_data[frame]
    pygame.draw.polygon(s, F1, pts_outer)
    pygame.draw.polygon(s, F2, pts_mid)
    pygame.draw.polygon(s, F3, pts_inner)
    pygame.draw.circle(s, (255, 255, 200, 255), core, 2)

    # Sparks
    for _ in range(6):
        spx = rng.randint(11, 21)
        spy = rng.randint(4, 10)
        pygame.draw.circle(s, (255, rng.randint(140, 220), 30, 200), (spx, spy), 1)
    return s


def _make_campfire() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    rng = random.Random(3003)
    LOG   = (108, 65, 22, 255)
    LOG_L = (148, 95, 40, 255)
    ASH   = (72,  68, 62, 255)
    COAL  = (38,  35, 30, 255)
    GLOW  = (200, 110, 30, 200)
    F1    = (255, 130, 20, 255)
    F2    = (255, 200, 40, 255)
    F3    = (255, 240,120, 255)

    # Ash pit base
    pygame.draw.ellipse(s, ASH,  (6, 18, 20, 10))
    pygame.draw.ellipse(s, COAL, (8, 20, 16,  7))

    # Crossed logs
    pygame.draw.line(s, LOG,   (4, 25), (27, 15), 4)
    pygame.draw.line(s, LOG_L, (5, 24), (27, 14), 2)
    pygame.draw.line(s, LOG,   (4, 15), (27, 25), 4)
    pygame.draw.line(s, LOG_L, (5, 15), (27, 24), 2)

    # Glow halo
    pygame.draw.ellipse(s, GLOW, (8, 10, 16, 12))

    # Flame layers
    pts_outer = [(16, 4), (20, 11), (17, 13), (16, 11), (15, 13), (12, 11)]
    pygame.draw.polygon(s, F1, pts_outer)
    pts_mid   = [(16, 6), (19, 11), (16, 12), (13, 11)]
    pygame.draw.polygon(s, F2, pts_mid)
    pts_inner = [(16, 8), (18, 11), (16, 12), (14, 11)]
    pygame.draw.polygon(s, F3, pts_inner)
    pygame.draw.circle(s, (255, 255, 200, 255), (16, 8), 2)

    # Spark pixels (animated feel via random placement)
    for _ in range(6):
        spx = rng.randint(11, 21)
        spy = rng.randint(4, 10)
        pygame.draw.circle(s, (255, rng.randint(140,220), 30, 200), (spx, spy), 1)
    return s

def _make_torch_placed() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    cx = TS // 2
    # Ground mount
    pygame.draw.rect(s, (88, 62, 28, 255), (cx-2, 26, 4, 5))
    # Stick
    pygame.draw.line(s, (112, 72, 28, 255), (cx, 12), (cx, 26), 3)
    pygame.draw.line(s, (148, 105, 48, 255), (cx+1, 13), (cx+1, 25), 1)
    # Glow aura
    pygame.draw.circle(s, (255, 180, 50, 60), (cx, 10), 9)
    pygame.draw.circle(s, (255, 200, 80, 40), (cx, 10), 13)
    # Outer flame
    pts = [(cx, 4), (cx+5, 10), (cx, 9), (cx-5, 10)]
    pygame.draw.polygon(s, (255, 120, 18, 255), pts)
    # Mid flame
    pts2 = [(cx, 6), (cx+3, 10), (cx, 9), (cx-3, 10)]
    pygame.draw.polygon(s, (255, 200, 45, 255), pts2)
    # Core
    pygame.draw.circle(s, (255, 250, 160, 255), (cx, 8), 1)
    return s

# ── water animation ───────────────────────────────────────────────────────────

def update_water(dt: float):
    global _water_timer, _water_tick
    _water_timer += dt
    if _water_timer >= 0.35:
        _water_timer = 0.0
        _water_tick  = (_water_tick + 1) % len(_water_frames)
        _tile_cache[TILE_WATER] = _water_frames[_water_tick]

# ── campfire animation ────────────────────────────────────────────────────────

def update_campfire(dt: float):
    global _campfire_timer, _campfire_tick
    _campfire_timer += dt
    if _campfire_timer >= 0.12:
        _campfire_timer = 0.0
        _campfire_tick  = (_campfire_tick + 1) % len(_campfire_frames)

def get_campfire_sprite() -> pygame.Surface:
    if _campfire_frames:
        return _campfire_frames[_campfire_tick]
    return _tile_cache.get(TILE_CAMPFIRE, _tile_cache[TILE_GRASS])

# ── init ──────────────────────────────────────────────────────────────────────

def init_sprites():
    global _water_frames, _campfire_frames
    _tile_cache[TILE_SNOW]         = _make_snow()
    _tile_cache[TILE_GRASS]        = _make_grass()
    _tile_cache[TILE_DIRT]         = _make_dirt()
    _tile_cache[TILE_STONE]        = _make_stone()
    _tile_cache[TILE_SAND]         = _make_sand()
    _tile_cache[TILE_WOOD_FLOOR]   = _make_wood_floor()
    _tile_cache[TILE_STONE_WALL]   = _make_stone_wall()
    _tile_cache[TILE_TREE]         = _make_tree()
    _tile_cache[TILE_STUMP]        = _make_stump()
    _tile_cache[TILE_PATH]         = _make_path()
    _tile_cache[TILE_DEEP_WATER]   = _make_deep_water()
    _tile_cache[TILE_CHEST]        = _make_chest()
    _tile_cache[TILE_WOOD_WALL]    = _make_wood_wall()
    _tile_cache[TILE_STONE_BRICK]  = _make_stone_brick()
    _tile_cache[TILE_TORCH_PLACED]   = _make_torch_placed()
    _tile_cache[TILE_MINE_ENTRANCE]  = _make_mine_entrance()
    _tile_cache[TILE_CRAFTING_TABLE] = _make_crafting_table()
    _tile_cache[TILE_COAL_ORE]       = _make_coal_ore_tile()
    _tile_cache[TILE_IRON_ORE]       = _make_iron_ore_tile()
    _tile_cache[TILE_GOLD_ORE]       = _make_gold_ore_tile()
    _tile_cache[TILE_APPLE_TREE]     = _make_apple_tree()
    _tile_cache[TILE_BERRY_BUSH]     = _make_berry_bush_tile()
    _tile_cache[TILE_MUSHROOM_PATCH] = _make_mushroom_patch_tile()
    _tile_cache[TILE_GRAVESTONE]     = _make_gravestone_tile()
    _tile_cache[TILE_FARMLAND]       = _make_farmland_tile()
    _tile_cache[TILE_FURNACE]        = _make_furnace_tile()
    _water_frames = [_make_water_frame(i) for i in range(4)]
    _tile_cache[TILE_WATER] = _water_frames[0]
    _campfire_frames = [_make_campfire_frame(i) for i in range(4)]
    _tile_cache[TILE_CAMPFIRE] = _campfire_frames[0]
    # Crop sprites (growing + ready) per crop type
    _STEM = (72, 138, 42, 255)
    _crop_cache[(TILE_CROP_WHEAT,   False)] = _make_crop_growing((88, 175, 55, 255), _STEM)
    _crop_cache[(TILE_CROP_TOMATO,  False)] = _make_crop_growing((72, 155, 38, 255), _STEM)
    _crop_cache[(TILE_CROP_CABBAGE, False)] = _make_crop_growing((58, 148, 32, 255), _STEM)
    _crop_cache[(TILE_CROP_CORN,    False)] = _make_crop_growing((80, 158, 42, 255), _STEM)
    _crop_cache[(TILE_CROP_WHEAT,   True)]  = _make_crop_ready_wheat()
    _crop_cache[(TILE_CROP_TOMATO,  True)]  = _make_crop_ready_tomato()
    _crop_cache[(TILE_CROP_CABBAGE, True)]  = _make_crop_ready_cabbage()
    _crop_cache[(TILE_CROP_CORN,    True)]  = _make_crop_ready_corn()
    _init_item_sprites()

def get_tile_sprite(tile_id: int) -> pygame.Surface:
    return _tile_cache.get(tile_id, _tile_cache[TILE_GRASS])

def get_crop_sprite(tile_id: int, ready: bool) -> pygame.Surface:
    return _crop_cache.get((tile_id, ready), _tile_cache[TILE_GRASS])

def get_item_sprite(item_id: str) -> pygame.Surface:
    return _item_cache.get(item_id, _item_cache.get("unknown"))

# ── item sprites (22×22 SRCALPHA) ────────────────────────────────────────────

SZ = 22   # item sprite size

def _is() -> pygame.Surface:
    return pygame.Surface((SZ, SZ), pygame.SRCALPHA)

def _outline(s, pts, fill, border, w=1):
    pygame.draw.polygon(s, fill, pts)
    pygame.draw.polygon(s, border, pts, w)

# ── Resources ─────────────────────────────────────────────────────────────────

def _make_wood_item():
    """Log cross-section from above: concentric rings + grain lines."""
    s = _is()
    cx, cy = 11, 11
    # Bark ring
    pygame.draw.circle(s, (62, 34, 10, 255), (cx, cy), 9)
    # Sapwood ring
    pygame.draw.circle(s, (128, 82, 32, 255), (cx, cy), 8)
    # Heartwood rings
    for r2, c in [(6,(158,105,45,255)),(4,(175,122,55,255)),(2,(190,138,65,255))]:
        pygame.draw.circle(s, c, (cx, cy), r2)
    # Center
    pygame.draw.circle(s, (205, 158, 78, 255), (cx, cy), 1)
    # Radial grain lines
    import math as _m
    for ang in range(0, 360, 40):
        a = _m.radians(ang)
        ex = cx + int(_m.cos(a)*7)
        ey = cy + int(_m.sin(a)*7)
        pygame.draw.line(s, (98, 58, 22, 180), (cx, cy), (ex, ey), 1)
    # Knot
    pygame.draw.circle(s, (88, 52, 18, 255), (cx+3, cy-2), 1)
    return s

def _make_stone_item():
    """Angular rock with light top-left facets."""
    s = _is()
    pts = [(11,1),(19,5),(20,14),(15,20),(6,20),(1,14),(2,5)]
    _outline(s, pts, (118, 120, 130, 255), (55, 58, 68, 255))
    # Highlight facets (top-left light)
    pygame.draw.polygon(s, (158, 162, 172, 255), [(11,1),(19,5),(15,9),(6,7)])
    pygame.draw.polygon(s, (178, 182, 192, 255), [(11,1),(15,9),(9,10),(6,7)])
    # Shadow facets (bottom-right)
    pygame.draw.polygon(s, (85, 88, 98, 255), [(15,9),(20,14),(15,20),(9,10)])
    # Small crack detail
    pygame.draw.line(s, (55, 58, 68, 255), (8, 8), (12, 14), 1)
    return s

def _make_dirt_item():
    s = _is()
    pts = [(3,4),(10,2),(18,4),(20,12),(18,18),(10,20),(3,18),(1,11)]
    _outline(s, pts, (132, 92, 52, 255), (82, 52, 22, 255))
    # Texture
    for x2,y2,c in [(7,7,(162,118,72,255)),(13,13,(162,118,72,255)),
                     (5,14,(100,68,32,255)),(14,7,(108,72,38,255))]:
        pygame.draw.circle(s, c, (x2,y2), 1)
    # Dirt pebble
    pygame.draw.circle(s, (108, 78, 42, 255), (9, 11), 2)
    pygame.draw.circle(s, (148, 108, 62, 255), (8, 10), 1)
    return s

# ── Consumables ───────────────────────────────────────────────────────────────

def _make_torch_item():
    s = _is()
    # Handle – wrapped cloth
    _r(s, 9, 12, 4, 8, (112, 72, 28, 255))
    _r(s, 10,13, 2, 6, (145, 98, 45, 255))
    for wy in range(13, 20, 2):
        pygame.draw.line(s, (85, 52, 18, 255), (9, wy), (12, wy), 1)
    # Wick
    pygame.draw.line(s, (72, 48, 20, 255), (11, 10), (11, 12), 1)
    # Outer flame
    pygame.draw.polygon(s, (255, 120, 15, 255), [(11,2),(16,9),(11,8),(6,9)])
    # Mid flame
    pygame.draw.polygon(s, (255, 195, 40, 255), [(11,4),(15,9),(11,8),(7,9)])
    # Inner flame core
    pygame.draw.polygon(s, (255, 240, 120, 255), [(11,5),(14,9),(11,8),(8,9)])
    # Hot center
    pygame.draw.circle(s, (255, 255, 200, 255), (11, 7), 1)
    return s

def _make_bread_item():
    s = _is()
    # Main loaf body
    pygame.draw.ellipse(s, (185, 132, 48, 255), (1, 5, 20, 13))
    # Crust top dome
    pygame.draw.ellipse(s, (210, 158, 68, 255), (2, 4, 18, 10))
    pygame.draw.ellipse(s, (228, 182, 88, 255), (4, 5, 14, 7))
    # Score marks (bakery slashes)
    for i, (ax,ay,bx,by) in enumerate([(5,7,9,5),(9,8,13,6),(13,9,17,7)]):
        pygame.draw.line(s, (148, 95, 28, 255), (ax,ay), (bx,by), 1)
    # Bottom crust shadow
    pygame.draw.ellipse(s, (145, 98, 32, 255), (2, 14, 18, 4))
    # Outline
    pygame.draw.ellipse(s, (118, 75, 22, 255), (1, 5, 20, 13), 1)
    return s

def _make_apple_item():
    s = _is()
    # Body (slightly heart-shaped top)
    pygame.draw.circle(s, (205, 42, 42, 255), (11, 13), 8)
    # Indent at top
    pygame.draw.circle(s, (0, 0, 0, 0), (11, 6), 2)
    # Back-fill the top gap
    pygame.draw.circle(s, (205, 42, 42, 255), (11, 7), 3)
    # Highlight (specular)
    pygame.draw.ellipse(s, (245, 115, 115, 255), (6, 8, 5, 4))
    pygame.draw.circle(s, (255, 175, 175, 255), (8, 9), 1)
    # Shadow bottom
    pygame.draw.ellipse(s, (158, 25, 25, 255), (5, 16, 12, 4))
    # Stem
    pygame.draw.line(s, (75, 45, 12, 255), (11, 5), (12, 2), 2)
    # Leaf
    pygame.draw.ellipse(s, (60, 145, 38, 255), (12, 1, 6, 4))
    pygame.draw.ellipse(s, (48, 118, 30, 255), (12, 1, 6, 4), 1)
    pygame.draw.line(s, (48, 118, 30, 255), (13, 3), (17, 3), 1)
    # Outline
    pygame.draw.circle(s, (148, 22, 22, 255), (11, 13), 8, 1)
    return s

def _make_fish_item():
    s = _is()
    # Body (horizontal)
    pygame.draw.ellipse(s, (65, 138, 195, 255), (1, 7, 15, 9))
    # Tail fin
    pygame.draw.polygon(s, (48, 105, 162, 255), [(15,7),(21,5),(21,16),(15,15)])
    pygame.draw.polygon(s, (65, 138, 195, 255), [(15,9),(21,7),(21,14),(15,13)])
    # Dorsal fin
    pygame.draw.polygon(s, (38, 88, 145, 255), [(5,7),(10,4),(14,7)])
    # Scale pattern
    for sx2, sy2 in [(4,10),(7,9),(10,10),(6,12),(9,12)]:
        pygame.draw.arc(s, (82, 158, 215, 150), (sx2,sy2,3,2), 0, 3.14, 1)
    # Belly lighter
    pygame.draw.ellipse(s, (135, 188, 228, 255), (2, 12, 11, 3))
    # Eye
    pygame.draw.circle(s, (20, 20, 30, 255), (4, 10), 2)
    pygame.draw.circle(s, (255, 255, 255, 200), (3, 9), 1)
    # Mouth line
    pygame.draw.line(s, (38, 88, 145, 255), (1, 12), (2, 10), 1)
    # Outline
    pygame.draw.ellipse(s, (38, 88, 145, 255), (1, 7, 15, 9), 1)
    return s

def _make_water_flask():
    s = _is()
    # Flask body (rounded rectangle)
    pygame.draw.rect(s, (72, 148, 215, 255), (5, 6, 12, 14), border_radius=4)
    # Glass highlight
    pygame.draw.rect(s, (148, 205, 245, 255), (6, 7, 4, 10), border_radius=2)
    pygame.draw.line(s, (200, 230, 255, 255), (7, 8), (7, 15), 1)
    # Water level inside
    pygame.draw.rect(s, (42, 105, 178, 255), (5, 14, 12, 6), border_radius=3)
    pygame.draw.line(s, (65, 135, 205, 255), (6, 14), (15, 14), 1)
    # Neck + cork
    pygame.draw.rect(s, (88, 88, 98, 255), (7, 3, 8, 4), border_radius=1)
    pygame.draw.rect(s, (112, 112, 125, 255), (8, 4, 6, 2))
    pygame.draw.rect(s, (155, 118, 62, 255), (8, 2, 6, 3), border_radius=1)  # cork
    # Outline
    pygame.draw.rect(s, (32, 88, 155, 255), (5, 6, 12, 14), border_radius=4, width=1)
    return s

# ── Weapons ───────────────────────────────────────────────────────────────────

def _make_sword_sprite(blade_base, blade_hi, blade_edge, guard_c, grip_c, pommel_c):
    s = _is()
    # Blade (diagonal)
    pygame.draw.line(s, blade_base, (4, 19), (17, 6), 3)
    # Fuller (blood groove)
    pygame.draw.line(s, blade_hi,   (5, 18), (16, 7), 1)
    # Blade edge (sharp side)
    pygame.draw.line(s, blade_edge, (3, 19), (16, 6), 1)
    # Tip
    pygame.draw.circle(s, blade_edge, (17, 5), 1)
    # Crossguard
    pygame.draw.line(s, guard_c, (2, 14), (10, 14), 3)
    pygame.draw.line(s, (235, 210, 80, 255), (3, 13), (9, 13), 1)
    # Grip
    pygame.draw.line(s, grip_c, (1, 17), (5, 17), 3)
    for gx in range(1, 6):
        _px(s, gx, 18, (max(0,grip_c[0]-30), max(0,grip_c[1]-30), max(0,grip_c[2]-30), 255))
    # Pommel
    pygame.draw.circle(s, pommel_c, (1, 19), 2)
    pygame.draw.circle(s, (235, 210, 80, 255), (1, 19), 1)
    return s

def _make_wooden_sword():
    return _make_sword_sprite(
        (155, 112, 52, 255), (185, 145, 78, 255), (210, 172, 95, 255),
        (188, 158, 60, 255), (118, 75, 30, 255), (145, 95, 38, 255))

def _make_stone_sword():
    return _make_sword_sprite(
        (118, 120, 132, 255), (152, 155, 168, 255), (185, 188, 200, 255),
        (195, 168, 52, 255), (98, 62, 22, 255), (165, 138, 48, 255))

# ── Tools ─────────────────────────────────────────────────────────────────────

def _make_axe_sprite(handle_c, handle_h, blade_c, blade_h, blade_edge):
    s = _is()
    # Handle – thick wooden shaft with grain
    pygame.draw.line(s, handle_c, (2, 21), (13, 9), 4)
    pygame.draw.line(s, handle_h, (3, 20), (13, 10), 2)
    pygame.draw.line(s, (max(0,handle_c[0]-25), max(0,handle_c[1]-25), max(0,handle_c[2]-25), 255),
                     (2, 21), (10, 14), 1)
    # Handle grain lines
    for i in range(3):
        gx = 4 + i * 3; gy = 18 - i * 3
        pygame.draw.line(s, handle_h, (gx, gy), (gx+2, gy-2), 1)
    # Axe head – wide realistic shape
    pts_head = [(11, 3), (20, 5), (21, 8), (21, 15), (20, 17), (11, 15), (9, 12), (9, 8)]
    pygame.draw.polygon(s, blade_c, pts_head)
    # Blade bevel (lighter wedge toward cutting edge)
    pts_bevel = [(16, 5), (21, 7), (21, 15), (16, 15)]
    pygame.draw.polygon(s, blade_h, pts_bevel)
    # Cutting edge – bright highlight
    pygame.draw.line(s, blade_edge, (21, 6), (21, 16), 2)
    pygame.draw.line(s, blade_h,    (20, 7), (20, 15), 1)
    # Poll (back weight)
    pygame.draw.rect(s, (max(0,blade_c[0]-25), max(0,blade_c[1]-25), max(0,blade_c[2]-25), 255),
                     (9, 7, 4, 7))
    # Head top bevel shadow
    pygame.draw.polygon(s, (max(0,blade_c[0]-45), max(0,blade_c[1]-45), max(0,blade_c[2]-45), 255),
                         [(11,3), (20,5), (17,6), (11,5)])
    # Collar where handle meets head
    pygame.draw.rect(s, (max(0,blade_c[0]-20), max(0,blade_c[1]-20), max(0,blade_c[2]-20), 255),
                     (10, 8, 3, 5))
    # Outline
    pygame.draw.polygon(s, (30, 22, 8, 255), pts_head, 1)
    return s

def _make_wood_axe():
    return _make_axe_sprite(
        (115,78,35,255),(148,105,52,255),
        (155,112,52,255),(185,145,78,255),(215,195,155,255))

def _make_stone_axe():
    return _make_axe_sprite(
        (115,78,35,255),(148,105,52,255),
        (115,118,128,255),(148,152,165,255),(210,215,225,255))

def _make_pickaxe_sprite(handle_c, handle_h, head_c, head_h):
    s = _is()
    # Handle – thick angled shaft with grain
    pygame.draw.line(s, handle_c, (6, 21), (13, 10), 4)
    pygame.draw.line(s, handle_h, (7, 20), (13, 11), 2)
    pygame.draw.line(s, (max(0,handle_c[0]-30), max(0,handle_c[1]-30), max(0,handle_c[2]-30), 255),
                     (6, 21), (11, 14), 1)
    # Grain lines
    for i in range(3):
        gx = 7 + i*2; gy = 18 - i*3
        pygame.draw.line(s, handle_h, (gx, gy), (gx+1, gy-2), 1)
    # Head – thicker bar spanning full width
    pygame.draw.line(s, head_c, (1, 10), (20, 5), 4)
    pygame.draw.line(s, head_h, (2, 9), (20, 4), 2)
    # Top highlight on head bar
    pygame.draw.line(s, (min(255,head_h[0]+20), min(255,head_h[1]+20), min(255,head_h[2]+20), 255),
                     (3, 8), (19, 4), 1)
    # Left pick tip – pointed downward
    pts_left = [(1, 10), (0, 14), (3, 13), (4, 11)]
    pygame.draw.polygon(s, head_c, pts_left)
    pygame.draw.line(s, head_h, (0, 14), (3, 13), 1)
    pygame.draw.line(s, (min(255,head_h[0]+30), min(255,head_h[1]+30), min(255,head_h[2]+30), 255),
                     (1, 14), (3, 12), 1)
    # Right adze tip – flat blade angled
    pts_right = [(19, 5), (21, 6), (21, 10), (18, 9)]
    pygame.draw.polygon(s, head_c, pts_right)
    pygame.draw.line(s, head_h, (21, 6), (21, 10), 2)
    pygame.draw.line(s, (min(255,head_h[0]+30), min(255,head_h[1]+30), min(255,head_h[2]+30), 255),
                     (21, 6), (21, 8), 1)
    # Center collar / socket where handle connects
    coll_c = (max(0,head_c[0]-30), max(0,head_c[1]-30), max(0,head_c[2]-30), 255)
    pygame.draw.rect(s, coll_c, (10, 6, 5, 6))
    pygame.draw.rect(s, head_c, (11, 7, 3, 4))
    # Outline
    pygame.draw.line(s, (30, 22, 8, 255), (1, 11), (20, 6), 1)
    return s

def _make_wood_pickaxe():
    return _make_pickaxe_sprite(
        (115,78,35,255),(148,105,52,255),
        (155,112,52,255),(190,150,82,255))

def _make_stone_pickaxe():
    return _make_pickaxe_sprite(
        (115,78,35,255),(148,105,52,255),
        (115,118,128,255),(158,162,175,255))

# ── Shovels ───────────────────────────────────────────────────────────────────

def _make_shovel_sprite(handle_c, handle_h, blade_c, blade_h):
    s = _is()
    # Handle – long vertical staff
    pygame.draw.line(s, handle_c, (11, 21), (11, 7), 3)
    pygame.draw.line(s, handle_h, (12, 20), (12, 8), 1)
    pygame.draw.line(s, (max(0,handle_c[0]-25), max(0,handle_c[1]-25), max(0,handle_c[2]-25), 255),
                     (10, 21), (10, 8), 1)
    # Grip knob at top
    pygame.draw.ellipse(s, handle_c, (8, 2, 6, 5))
    pygame.draw.ellipse(s, handle_h, (9, 3, 4, 3))
    # Shovel blade (T-shaped spade)
    pts_blade = [(5, 7), (17, 7), (17, 10), (13, 16), (11, 17), (9, 16), (5, 10)]
    pygame.draw.polygon(s, blade_c, pts_blade)
    # Blade highlight (center panel lighter)
    pts_hi = [(7, 8), (15, 8), (14, 11), (11, 15), (8, 11)]
    pygame.draw.polygon(s, blade_h, pts_hi)
    # Blade edge – thin bright cutting edge at bottom
    pygame.draw.line(s, (min(255,blade_h[0]+40), min(255,blade_h[1]+40), min(255,blade_h[2]+40), 255),
                     (9, 16), (13, 16), 1)
    # Shadow on blade sides
    shd = (max(0,blade_c[0]-40), max(0,blade_c[1]-40), max(0,blade_c[2]-40), 255)
    pygame.draw.line(s, shd, (5, 7), (5, 10), 2)
    pygame.draw.line(s, shd, (17, 7), (17, 10), 2)
    # Outline
    pygame.draw.polygon(s, (30, 22, 8, 255), pts_blade, 1)
    return s

def _make_wood_shovel():
    return _make_shovel_sprite(
        (115,78,35,255),(148,105,52,255),
        (145,105,45,255),(180,138,70,255))

def _make_stone_shovel():
    return _make_shovel_sprite(
        (115,78,35,255),(148,105,52,255),
        (112,115,125,255),(152,156,168,255))

# ── Hoes ──────────────────────────────────────────────────────────────────────

def _make_hoe_sprite(handle_c, handle_h, blade_c, blade_h):
    s = _is()
    # Handle – long diagonal shaft
    pygame.draw.line(s, handle_c, (3, 21), (16, 5), 3)
    pygame.draw.line(s, handle_h, (4, 20), (16, 6), 1)
    pygame.draw.line(s, (max(0,handle_c[0]-25), max(0,handle_c[1]-25), max(0,handle_c[2]-25), 255),
                     (3, 21), (14, 7), 1)
    # Grain details
    for i in range(4):
        gx = 5 + i*3; gy = 18 - i*4
        pygame.draw.line(s, handle_h, (gx, gy), (gx+2, gy-2), 1)
    # Hoe head – horizontal blade at top
    pts_blade = [(11, 4), (21, 4), (21, 8), (18, 9), (14, 8), (11, 7)]
    pygame.draw.polygon(s, blade_c, pts_blade)
    # Blade highlight
    pts_hi = [(12, 5), (20, 5), (20, 7), (15, 7), (12, 6)]
    pygame.draw.polygon(s, blade_h, pts_hi)
    # Cutting edge (bottom of blade)
    edge_c = (min(255,blade_h[0]+35), min(255,blade_h[1]+35), min(255,blade_h[2]+35), 255)
    pygame.draw.line(s, edge_c, (14, 8), (21, 8), 1)
    # Top of blade – shadow
    shd = (max(0,blade_c[0]-35), max(0,blade_c[1]-35), max(0,blade_c[2]-35), 255)
    pygame.draw.line(s, shd, (11, 4), (21, 4), 1)
    # Tines at bottom of blade
    for tx2, ty2 in [(15,8),(17,8),(19,8)]:
        pygame.draw.line(s, blade_c, (tx2, ty2), (tx2, ty2+3), 2)
        pygame.draw.line(s, edge_c,  (tx2+1, ty2+1), (tx2+1, ty2+3), 1)
    # Collar
    coll = (max(0,blade_c[0]-20), max(0,blade_c[1]-20), max(0,blade_c[2]-20), 255)
    pygame.draw.rect(s, coll, (13, 6, 3, 3))
    # Outline
    pygame.draw.polygon(s, (30, 22, 8, 255), pts_blade, 1)
    return s

def _make_wood_hoe():
    return _make_hoe_sprite(
        (115,78,35,255),(148,105,52,255),
        (145,105,45,255),(180,138,70,255))

def _make_stone_hoe():
    return _make_hoe_sprite(
        (115,78,35,255),(148,105,52,255),
        (112,115,125,255),(152,156,168,255))

# ── Seeds ─────────────────────────────────────────────────────────────────────

def _make_seed_item(pkt_c, pkt_h, seed_c, seed_h, label_dots):
    """Small seed packet with seeds visible."""
    s = _is()
    # Packet body (small envelope/bag shape)
    pts = [(3,5),(19,5),(21,18),(11,20),(1,18)]
    pygame.draw.polygon(s, pkt_c, pts)
    # Packet flap (top fold)
    pts_flap = [(3,5),(11,2),(19,5),(11,8)]
    pygame.draw.polygon(s, pkt_h, pts_flap)
    pygame.draw.line(s, (max(0,pkt_c[0]-30), max(0,pkt_c[1]-30), max(0,pkt_c[2]-30), 255),
                     (3,5),(19,5), 1)
    # Seeds scattered on packet
    for sx2, sy2 in label_dots:
        pygame.draw.ellipse(s, seed_c, (sx2, sy2, 3, 2))
        pygame.draw.ellipse(s, seed_h, (sx2, sy2, 2, 1))
    # Fold lines
    pygame.draw.line(s, (max(0,pkt_c[0]-40), max(0,pkt_c[1]-40), max(0,pkt_c[2]-40), 255),
                     (3,5),(21,18), 1)
    pygame.draw.line(s, (max(0,pkt_c[0]-40), max(0,pkt_c[1]-40), max(0,pkt_c[2]-40), 255),
                     (19,5),(1,18), 1)
    # Outline
    pygame.draw.polygon(s, (20, 15, 5, 255), pts, 1)
    return s

def _make_wheat_seed():
    return _make_seed_item(
        (195,175,80,255),(225,210,120,255),
        (148,118,35,255),(185,158,68,255),
        [(6,10),(10,8),(14,10),(8,14),(13,14),(17,11)])

def _make_tomato_seed():
    return _make_seed_item(
        (188,80,60,255),(225,120,100,255),
        (215,45,30,255),(240,100,80,255),
        [(6,10),(10,8),(15,10),(8,14),(13,14),(17,11)])

def _make_cabbage_seed():
    return _make_seed_item(
        (80,165,70,255),(120,210,100,255),
        (42,108,32,255),(72,148,52,255),
        [(6,10),(10,8),(14,10),(8,14),(12,14),(16,12)])

def _make_corn_seed():
    return _make_seed_item(
        (215,165,45,255),(245,205,90,255),
        (195,145,18,255),(230,188,55,255),
        [(6,10),(10,8),(14,10),(18,10),(8,14),(12,14),(16,12)])

# ── Toxic mushroom ────────────────────────────────────────────────────────────

def _make_toxic_mushroom_item():
    s = _is()
    STEM   = (178, 165, 188, 255); STEM_D = (145, 130, 158, 255)
    CAP    = (88,  35, 118, 255);  CAP_L  = (120, 60, 155, 255)
    SPOT   = (168, 228, 55,  255)  # toxic green spots
    GLOW   = (130, 220, 50,  80)
    # Glow aura
    pygame.draw.ellipse(s, GLOW, (2, 4, 18, 16))
    # Stem
    pygame.draw.rect(s, STEM,   (8, 13, 6, 8))
    pygame.draw.rect(s, STEM_D, (8, 13, 2, 8))
    pygame.draw.line(s, (210,195,220,255), (12,13),(12,20), 1)
    # Cap – dark purple
    pygame.draw.ellipse(s, CAP, (2, 5, 18, 12))
    pygame.draw.ellipse(s, CAP_L, (4, 6, 14, 8))
    # Toxic green spots
    for bx2, by2 in [(5,8),(10,6),(15,8),(7,10),(13,10)]:
        pygame.draw.circle(s, SPOT, (bx2, by2), 2)
        pygame.draw.circle(s, (200, 255, 80, 255), (bx2-1, by2-1), 1)
    # Drip of green liquid at cap edge
    pygame.draw.line(s, (100, 200, 40, 255), (7, 16), (7, 18), 1)
    pygame.draw.circle(s, (120, 215, 50, 255), (7, 19), 1)
    # Outline
    pygame.draw.ellipse(s, (52, 18, 75, 255), (2, 5, 18, 12), 1)
    return s

# ── Iron ore item ─────────────────────────────────────────────────────────────

def _make_iron_ore_item():
    s = _is()
    pts = [(11,1),(18,4),(20,11),(16,19),(9,20),(2,16),(1,9),(5,3)]
    _outline(s, pts, (115, 118, 128, 255), (55, 58, 68, 255))
    # Iron streaks (orange-red)
    pygame.draw.polygon(s, (168, 88, 42, 255), [(8,5),(14,7),(12,13),(7,10)])
    pygame.draw.polygon(s, (195,118,62,255), [(9,6),(13,8),(11,12),(8,9)])
    # Stone base highlights
    pygame.draw.polygon(s, (155, 158, 168, 255), [(11,1),(18,4),(14,7),(8,5)])
    # Iron shimmer
    pygame.draw.line(s, (225, 148, 88, 255), (9, 7), (13, 10), 1)
    pygame.draw.line(s, (245, 170, 105, 255), (10, 7), (12, 9), 1)
    # Dark shadow
    pygame.draw.polygon(s, (75, 78, 88, 255), [(14,7),(20,11),(16,19),(12,13)], 0)
    return s

# ── Ranged ────────────────────────────────────────────────────────────────────

def _make_bow_item():
    s = _is()
    BOW  = (138, 95, 40, 255)
    BOW_L= (175, 130, 62, 255)
    STR  = (215, 205, 185, 255)
    # Bow limb (arc from top to bottom)
    points = [(15,2),(18,5),(19,8),(19,11),(18,14),(15,17),(13,19)]
    pygame.draw.lines(s, BOW, False, points, 3)
    pygame.draw.lines(s, BOW_L, False, [(p[0]-1,p[1]) for p in points[1:-1]], 1)
    # String
    pygame.draw.line(s, STR, (15, 2), (15, 19), 1)
    # Notch nocks
    pygame.draw.circle(s, BOW, (15, 2), 2)
    pygame.draw.circle(s, BOW, (15, 19), 2)
    # Grip wrap
    _r(s, 14, 9, 4, 4, (118, 72, 28, 255))
    for gy in range(9,13):
        pygame.draw.line(s, (88, 52, 18, 255), (14,gy),(17,gy),1)
    return s

def _make_arrow_item():
    s = _is()
    # Shaft
    pygame.draw.line(s, (155, 122, 68, 255), (3, 19), (18, 4), 2)
    pygame.draw.line(s, (185, 152, 92, 255), (4, 18), (17, 5), 1)
    # Steel arrowhead
    pygame.draw.polygon(s, (185, 188, 200, 255), [(18,4),(15,3),(14,6),(17,7)])
    pygame.draw.polygon(s, (215, 218, 228, 255), [(18,4),(16,3),(15,5)])
    pygame.draw.polygon(s, (120, 122, 132, 255), [(18,4),(15,3),(14,6),(17,7)], 1)
    # Fletching (feathers)
    pygame.draw.polygon(s, (215, 185, 148, 255), [(3,19),(1,16),(5,16),(4,19)])
    pygame.draw.polygon(s, (235, 210, 175, 255), [(3,19),(4,16),(6,17)])
    # Nock
    _px(s, 3, 19, (88, 52, 18, 255))
    return s

def _make_berry_item():
    s = _is()
    # Stem + leaves
    pygame.draw.line(s, (82, 52, 18, 255), (11, 18), (11, 13), 2)
    pygame.draw.ellipse(s, (48, 128, 32, 255), (4, 8, 8, 5))
    pygame.draw.ellipse(s, (48, 128, 32, 255), (10, 6, 8, 5))
    pygame.draw.ellipse(s, (65, 155, 42, 255), (5, 9, 6, 3))
    # Berries
    for bx, by, c in [(8,11,(215,45,45,255)),(14,11,(215,45,45,255)),
                      (11,8,(230,55,55,255)),(9,14,(195,38,38,255)),(13,14,(195,38,38,255))]:
        pygame.draw.circle(s, c, (bx, by), 3)
        pygame.draw.circle(s, (255, 100, 100, 255), (bx-1, by-1), 1)
        pygame.draw.circle(s, (140, 18, 18, 255), (bx, by), 3, 1)
    return s

def _make_mushroom_item():
    s = _is()
    STEM   = (228, 215, 185, 255); STEM_D = (195, 180, 148, 255)
    CAP    = (198, 50, 40,  255); CAP_L  = (228, 82, 65,  255)
    SPOT   = (240, 232, 218, 255)
    # Stem
    pygame.draw.rect(s, STEM,   (8, 13, 6, 8))
    pygame.draw.rect(s, STEM_D, (8, 13, 2, 8))
    # Cap
    pygame.draw.ellipse(s, CAP, (3, 6, 16, 10))
    pygame.draw.ellipse(s, CAP_L, (5, 7, 12, 7))
    for bx, by in [(6,8),(10,7),(14,8),(8,9),(12,9)]:
        pygame.draw.circle(s, SPOT, (bx, by), 2)
    pygame.draw.ellipse(s, (180, 165, 140, 255), (4, 14, 14, 3))
    pygame.draw.ellipse(s, (145, 28, 22, 255), (3, 6, 16, 10), 1)
    return s

def _make_cooked_fish_item():
    s = _is()
    # Golden body
    pygame.draw.ellipse(s, (195, 138, 45, 255), (1, 7, 15, 9))
    pygame.draw.polygon(s, (165, 112, 32, 255), [(15,7),(21,5),(21,16),(15,15)])
    pygame.draw.polygon(s, (215, 165, 72, 255), [(15,9),(21,7),(21,14),(15,13)])
    pygame.draw.ellipse(s, (218, 170, 75, 255), (2, 8, 11, 6))
    for gx in [4, 8, 12]:
        pygame.draw.line(s, (125, 80, 18, 255), (gx, 8), (gx+2, 14), 1)
    # Cooked eye (white)
    pygame.draw.circle(s, (235, 220, 190, 255), (4, 10), 2)
    pygame.draw.circle(s, (80, 60, 30, 255), (4, 10), 1)
    # Steam
    for sx2, sy2 in [(8, 5), (12, 4)]:
        pygame.draw.arc(s, (200, 200, 200, 160), (sx2-2, sy2-2, 4, 4), 0, 3.14, 1)
    pygame.draw.ellipse(s, (138, 88, 22, 255), (1, 7, 15, 9), 1)
    return s

def _make_coal_ore_tile() -> pygame.Surface:
    """32×32 – stone tile with black coal flecks."""
    rng = random.Random(1018)
    s = _make_stone()   # start from stone base
    COAL  = (22, 20, 26)
    COAL_L= (45, 42, 52)
    # Scatter coal flecks
    for _ in range(18):
        x = rng.randint(2, TS-3)
        y = rng.randint(2, TS-3)
        w2 = rng.randint(2, 5)
        h2 = rng.randint(2, 4)
        pygame.draw.ellipse(s, COAL, (x, y, w2, h2))
    for _ in range(8):
        x = rng.randint(3, TS-4)
        y = rng.randint(3, TS-4)
        pygame.draw.circle(s, COAL_L, (x, y), 1)
    return s

def _make_gold_ore_tile() -> pygame.Surface:
    """32×32 – stone tile with golden veins."""
    rng = random.Random(1026)
    s = _make_stone()
    GOLD  = (210, 185, 30)
    GOLD_L= (245, 225, 90)
    for _ in range(5):
        x1 = rng.randint(3, TS//2)
        y1 = rng.randint(3, TS-4)
        x2 = x1 + rng.randint(3, 8)
        y2 = y1 + rng.randint(-2, 2)
        pygame.draw.line(s, GOLD,   (x1, y1), (x2, y2), 2)
        pygame.draw.line(s, GOLD_L, (x1+1, y1), (x2-1, y2), 1)
    for _ in range(6):
        x = rng.randint(4, TS-5)
        y = rng.randint(4, TS-5)
        pygame.draw.ellipse(s, GOLD, (x, y, rng.randint(2, 4), rng.randint(2, 3)))
    for _ in range(4):
        x = rng.randint(4, TS-5)
        y = rng.randint(4, TS-5)
        pygame.draw.circle(s, GOLD_L, (x, y), 1)
    return s

def _make_iron_ore_tile() -> pygame.Surface:
    """32×32 – stone tile with orange-red iron streaks."""
    rng = random.Random(1019)
    s = _make_stone()
    IRON  = (168, 88, 42)
    IRON_L= (210, 128, 72)
    IRON_H= (235, 155, 90)
    # Iron veins / streaks
    for _ in range(5):
        x1 = rng.randint(3, TS//2)
        y1 = rng.randint(3, TS-4)
        x2 = x1 + rng.randint(4, 10)
        y2 = y1 + rng.randint(-3, 3)
        pygame.draw.line(s, IRON, (x1, y1), (x2, y2), 2)
        pygame.draw.line(s, IRON_L, (x1+1, y1), (x2-1, y2), 1)
    for _ in range(8):
        x = rng.randint(4, TS-5)
        y = rng.randint(4, TS-5)
        pygame.draw.ellipse(s, IRON, (x, y, rng.randint(2,4), rng.randint(2,3)))
    for _ in range(4):
        x = rng.randint(4, TS-5)
        y = rng.randint(4, TS-5)
        pygame.draw.circle(s, IRON_H, (x, y), 1)
    return s

def _make_apple_tree() -> pygame.Surface:
    """48×48 SRCALPHA – tree with visible red apples."""
    rng = random.Random(1020)
    TRUNK   = (88, 52, 22)
    TRUNK_L = (118, 75, 32)
    BARK    = (62, 35, 10)
    CANOPY  = (52, 128, 42)
    CANOPY_L= (72, 158, 55)
    CANOPY_D= (32, 95, 25)
    APPLE   = (215, 38, 38)
    APPLE_L = (245, 88, 88)
    APPLE_D = (158, 22, 22)

    s = pygame.Surface((48, 48), pygame.SRCALPHA)
    # Trunk
    pygame.draw.rect(s, TRUNK, (21, 30, 6, 18))
    pygame.draw.line(s, TRUNK_L, (22, 30), (22, 47), 2)
    pygame.draw.line(s, BARK, (21, 30), (21, 47), 1)
    # Roots
    pygame.draw.line(s, BARK, (21, 44), (16, 48), 2)
    pygame.draw.line(s, BARK, (27, 44), (32, 48), 2)
    # Main canopy – layered circles
    for r2, cx2, cy2, c in [
        (18, 24, 22, CANOPY_D),
        (16, 24, 20, CANOPY),
        (14, 22, 18, CANOPY),
        (12, 26, 19, CANOPY_L),
        (10, 22, 22, CANOPY_L),
    ]:
        pygame.draw.circle(s, c, (cx2, cy2), r2)
    # Random leaf texture
    for _ in range(60):
        lx = rng.randint(6, 42); ly = rng.randint(4, 36)
        if math.hypot(lx-24, ly-20) < 16:
            pygame.draw.circle(s, rng.choice([CANOPY, CANOPY_L, CANOPY_D]), (lx,ly), 1)
    # Apples
    for ax2, ay2 in [(14,16),(20,12),(28,13),(33,18),(15,24),(30,24),(24,28),(19,21),(29,19)]:
        if math.hypot(ax2-24, ay2-20) < 15:
            pygame.draw.circle(s, APPLE, (ax2, ay2), 2)
            pygame.draw.circle(s, APPLE_L, (ax2-1, ay2-1), 1)
            _px(s, ax2, ay2-2, (72, 45, 12, 255))  # stem
    return s

def _make_berry_bush_tile() -> pygame.Surface:
    """32×32 – green bush with red berries on grass."""
    rng = random.Random(1021)
    s = _make_grass()
    BUSH   = (42, 108, 32)
    BUSH_L = (65, 148, 48)
    BUSH_D = (25, 72, 18)
    BERRY  = (215, 38, 38)
    BERRY_L= (245, 88, 88)
    # Bush body – cluster of rounded shapes
    for cx2, cy2, r2 in [(10,20,8),(16,18,9),(22,20,8),(13,24,6),(20,23,6)]:
        pygame.draw.circle(s, BUSH, (cx2, cy2), r2)
    for cx2, cy2, r2 in [(11,19,6),(16,17,7),(21,19,6)]:
        pygame.draw.circle(s, BUSH_L, (cx2, cy2), r2)
    for cx2, cy2, r2 in [(8,22,4),(14,26,4),(22,25,4)]:
        pygame.draw.circle(s, BUSH_D, (cx2, cy2), r2)
    # Berries
    for bx2, by2 in [(8,18),(13,16),(19,15),(24,18),(11,22),(17,21),(23,22),(16,26)]:
        pygame.draw.circle(s, BERRY, (bx2, by2), 2)
        pygame.draw.circle(s, BERRY_L, (bx2-1, by2-1), 1)
    return s

def _make_mushroom_patch_tile() -> pygame.Surface:
    """32×32 – mushrooms growing on grass."""
    rng = random.Random(1022)
    s = _make_grass()
    STEM   = (215, 198, 165)
    CAP    = (195, 48, 38)
    CAP_L  = (228, 80, 62)
    SPOT   = (240, 228, 210)

    # Three mushrooms of varying sizes
    for mx2, my2, scale in [(8, 28, 1.0),(16, 25, 1.3),(24, 27, 0.8)]:
        sh2 = int(7 * scale); sw2 = int(4 * scale)
        cw2 = int(12 * scale); ch2 = int(7 * scale)
        # Stem
        pygame.draw.rect(s, STEM, (mx2-sw2//2, my2-sh2, sw2, sh2))
        pygame.draw.line(s, (180,162,130), (mx2-sw2//2+1, my2-sh2), (mx2-sw2//2+1, my2-1), 1)
        # Cap
        pygame.draw.ellipse(s, CAP, (mx2-cw2//2, my2-sh2-ch2//2, cw2, ch2))
        pygame.draw.ellipse(s, CAP_L, (mx2-cw2//2+1, my2-sh2-ch2//2+1, cw2-3, ch2-3))
        # Spots
        for spx2, spy2 in [(mx2-3, my2-sh2-2),(mx2+1, my2-sh2-3),(mx2-1,my2-sh2)]:
            pygame.draw.circle(s, SPOT, (spx2, spy2), max(1,int(scale)))
    return s

def _make_gravestone_tile() -> pygame.Surface:
    """32×32 – stone gravestone on grass."""
    rng = random.Random(1023)
    s = _make_grass()
    STONE  = (115, 118, 128)
    STONE_L= (148, 152, 165)
    STONE_D= (78, 82, 92)
    CROSS  = (180, 182, 195)
    TEXT   = (88, 92, 105)

    # Stone base/slab
    pygame.draw.rect(s, STONE_D, (9, 28, 14, 3))
    pygame.draw.rect(s, STONE,   (9, 29, 14, 2))
    # Main stone body (rounded top)
    pts = [(11,6),(16,4),(21,6),(22,25),(10,25)]
    pygame.draw.polygon(s, STONE, pts)
    # Arch top
    pygame.draw.circle(s, STONE, (16, 8), 6)
    # Highlights
    pygame.draw.line(s, STONE_L, (12, 8), (12, 24), 2)
    pygame.draw.line(s, STONE_L, (16, 4), (16, 7), 1)
    # Shadow right side
    pygame.draw.line(s, STONE_D, (21, 8), (21, 25), 2)
    # Cross carved into stone
    pygame.draw.line(s, TEXT, (16, 10), (16, 20), 2)
    pygame.draw.line(s, TEXT, (12, 14), (20, 14), 2)
    pygame.draw.line(s, CROSS, (16, 10), (16, 19), 1)
    pygame.draw.line(s, CROSS, (12, 13), (20, 13), 1)
    # Moss patches
    for _ in range(6):
        mx2 = rng.randint(11, 20); my2 = rng.randint(18, 24)
        pygame.draw.circle(s, (48, 98, 32), (mx2, my2), 1)
    # Outline
    pygame.draw.polygon(s, STONE_D, pts, 1)
    pygame.draw.circle(s, STONE_D, (16, 8), 6, 1)
    return s

def _make_farmland_tile() -> pygame.Surface:
    rng = random.Random(1024)
    s = _s()
    BASE  = (88, 55, 28)
    DARK  = (62, 35, 14)
    LIGHT = (118, 78, 42)
    FURROW= (48, 28, 10)
    s.fill(BASE)
    _scatter(s, rng, 60, [DARK, LIGHT])
    for row in range(4, TS, 8):
        pygame.draw.line(s, FURROW, (0, row), (TS, row), 2)
        pygame.draw.line(s, LIGHT, (0, row-1), (TS, row-1), 1)
    return s

def _make_crop_growing(color_top, color_stem) -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    cx = TS // 2
    pygame.draw.line(s, color_stem, (cx, TS-4), (cx, TS//2+2), 2)
    pygame.draw.line(s, color_stem, (cx, TS//2+4), (cx-4, TS//2+8), 1)
    pygame.draw.line(s, color_stem, (cx, TS//2+4), (cx+4, TS//2+8), 1)
    pygame.draw.ellipse(s, color_top, (cx-4, TS//2-2, 9, 7))
    pygame.draw.ellipse(s, (min(255,color_top[0]+30), min(255,color_top[1]+30),
                            min(255,color_top[2]+30), 255),
                        (cx-2, TS//2, 5, 4))
    return s

def _make_crop_ready_wheat() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    STALK = (162, 130, 40, 255); HEAD = (210, 180, 50, 255); HEAD_L = (240, 215, 90, 255)
    for ox in [-6, 0, 6]:
        cx = TS//2 + ox
        pygame.draw.line(s, STALK, (cx, TS-3), (cx, 10), 2)
        pygame.draw.ellipse(s, HEAD, (cx-2, 3, 5, 10))
        pygame.draw.ellipse(s, HEAD_L, (cx-1, 4, 3, 7))
        for gy in range(5, 12, 3):
            pygame.draw.line(s, HEAD, (cx+2, gy), (cx+5, gy-1), 1)
            pygame.draw.line(s, HEAD, (cx-2, gy), (cx-5, gy-1), 1)
    return s

def _make_crop_ready_tomato() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    STEM = (72, 120, 30, 255); LEAF = (52, 140, 38, 255); TOM = (215, 45, 35, 255); TOM_L = (245, 95, 80, 255)
    pygame.draw.line(s, STEM, (TS//2, TS-3), (TS//2, 8), 2)
    for ox, oy in [(-5, 14), (5, 14), (0, 10)]:
        pygame.draw.ellipse(s, LEAF, (TS//2+ox-4, oy, 8, 5))
    for tx2, ty2 in [(10, 18), (18, 16), (14, 22)]:
        pygame.draw.circle(s, TOM, (tx2, ty2), 4)
        pygame.draw.circle(s, TOM_L, (tx2-1, ty2-1), 2)
    return s

def _make_crop_ready_cabbage() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    BASE = (52, 140, 38, 255); LIGHT = (88, 185, 62, 255); DARK = (28, 95, 20, 255)
    pygame.draw.circle(s, DARK, (TS//2, TS//2+2), 11)
    pygame.draw.circle(s, BASE, (TS//2, TS//2+2), 10)
    for angle in range(0, 360, 45):
        a = math.radians(angle)
        ex = TS//2 + int(math.cos(a)*9)
        ey = TS//2+2 + int(math.sin(a)*9)
        pygame.draw.ellipse(s, BASE, (ex-4, ey-3, 8, 6))
    pygame.draw.circle(s, LIGHT, (TS//2-2, TS//2), 5)
    return s

def _make_crop_ready_corn() -> pygame.Surface:
    s = pygame.Surface((TS, TS), pygame.SRCALPHA)
    STALK = (72, 130, 38, 255); LEAF = (88, 160, 48, 255)
    EAR = (218, 182, 40, 255); EAR_L = (245, 215, 80, 255); EAR_D = (178, 142, 20, 255)
    pygame.draw.line(s, STALK, (TS//2, TS-2), (TS//2, 4), 3)
    for lx, ly in [(TS//2-2, 20), (TS//2+2, 14)]:
        pygame.draw.ellipse(s, LEAF, (lx-6, ly, 12, 5))
    pygame.draw.rect(s, EAR, (TS//2-4, 8, 8, 16), border_radius=3)
    pygame.draw.rect(s, EAR_L, (TS//2-2, 9, 4, 14))
    for ky in range(10, 22, 3):
        pygame.draw.line(s, EAR_D, (TS//2-4, ky), (TS//2+4, ky), 1)
    pygame.draw.line(s, (180, 220, 120, 255), (TS//2, 8), (TS//2-3, 4), 1)
    return s

def _make_furnace_tile() -> pygame.Surface:
    s = _s()
    STONE  = (88,  88, 100)
    STONE_L= (120, 120, 135)
    STONE_D= (58,  58,  70)
    MOUTH  = (15,  10,   8)
    FIRE   = (220, 100,  20)
    FIRE_L = (255, 180,  50)
    METAL  = (155, 145, 120)
    s.fill(STONE)
    _scatter(s, random.Random(2050), 40, [STONE_D, STONE_L])
    # Stone brick pattern
    for by in [0, 10, 20]:
        pygame.draw.line(s, STONE_D, (0, by), (TS, by), 1)
    for bx in [0, 16]:
        pygame.draw.line(s, STONE_D, (bx, 0), (bx, 10), 1)
    for bx in [8, 24]:
        pygame.draw.line(s, STONE_D, (bx, 10), (bx, 20), 1)
    for bx in [0, 16]:
        pygame.draw.line(s, STONE_D, (bx, 20), (bx, TS), 1)
    # Furnace mouth (dark arch)
    pygame.draw.rect(s, STONE_D, (8, 4, 16, 20))
    pygame.draw.ellipse(s, MOUTH, (8, 4, 16, 12))
    pygame.draw.rect(s, MOUTH, (8, 10, 16, 14))
    # Fire inside
    pygame.draw.ellipse(s, FIRE, (11, 14, 10, 8))
    pygame.draw.ellipse(s, FIRE_L, (13, 15, 6, 5))
    pygame.draw.polygon(s, FIRE_L, [(16, 10), (19, 16), (16, 15), (13, 16)])
    # Metal grate bar
    _r(s, 9, 18, 14, 2, METAL)
    pygame.draw.line(s, (185, 175, 148), (9, 18), (22, 18), 1)
    # Top chimney
    pygame.draw.rect(s, STONE_D, (12, 0, 8, 4))
    pygame.draw.rect(s, STONE, (13, 1, 6, 3))
    pygame.draw.rect(s, STONE_D, (0, 0, TS, TS), 1)
    return s

def _make_mine_entrance() -> pygame.Surface:
    """32×32 – cave archway entrance with mine tracks."""
    import math as _m
    s = _s()
    BASE   = (78, 82, 92)
    DARK   = (48, 52, 62)
    LIGHT  = (118, 122, 135)
    INSIDE = (10,  8,  18)
    FRAME  = (52, 56, 68)
    RAIL   = (135, 112, 58)
    TIE    = (95,  70,  30)

    s.fill(BASE)
    # Stone texture
    rng2 = random.Random(9001)
    for _ in range(80):
        _px(s, rng2.randint(0,TS-1), rng2.randint(0,TS-1),
            rng2.choice([DARK, DARK, LIGHT, BASE]))

    # Dark interior (arch + rectangle below)
    arch_cx, arch_cy = TS//2, 18
    arch_rx, arch_ry = 10, 9
    for y in range(4, TS):
        for x in range(3, TS-3):
            dx = x - arch_cx; dy = y - arch_cy
            if dy <= 0:
                if dx*dx/arch_rx**2 + dy*dy/arch_ry**2 <= 1.0:
                    _px(s, x, y, INSIDE)
            else:
                if abs(dx) <= arch_rx - 1:
                    _px(s, x, y, INSIDE)

    # Stone arch frame
    for angle_d in range(180, 361, 3):
        a = _m.radians(angle_d)
        fx = arch_cx + int(_m.cos(a) * arch_rx)
        fy = arch_cy + int(_m.sin(a) * arch_ry)
        if 0 <= fx < TS and 0 <= fy < TS:
            _px(s, fx, fy, FRAME)
        fx2 = arch_cx + int(_m.cos(a) * (arch_rx+1))
        fy2 = arch_cy + int(_m.sin(a) * (arch_ry+1))
        if 0 <= fx2 < TS and 0 <= fy2 < TS:
            _px(s, fx2, fy2, LIGHT)
    # Vertical sides of frame
    pygame.draw.line(s, FRAME, (arch_cx-arch_rx, arch_cy), (arch_cx-arch_rx, TS-1), 2)
    pygame.draw.line(s, FRAME, (arch_cx+arch_rx, arch_cy), (arch_cx+arch_rx, TS-1), 2)
    pygame.draw.line(s, LIGHT, (arch_cx-arch_rx+2, arch_cy), (arch_cx-arch_rx+2, TS-1), 1)

    # Mine rail tracks (inside cave, fading to dark)
    for ry2 in [24, 26]:
        pygame.draw.line(s, RAIL, (arch_cx-6, ry2), (arch_cx+6, ry2), 1)
    # Cross ties
    for xt in range(arch_cx-5, arch_cx+6, 4):
        pygame.draw.line(s, TIE, (xt, 23), (xt, 27), 1)

    # Top stone blocks
    for bx in range(0, TS, 8):
        pygame.draw.line(s, DARK, (bx, 0), (bx, 4), 1)
    pygame.draw.line(s, DARK, (0, 2), (TS, 2), 1)
    return s


def _make_crafting_table() -> pygame.Surface:
    """32×32 – wooden workbench with tools."""
    s = _s()
    TOP    = (172, 125, 55)
    TOP_L  = (205, 158, 82)
    TOP_D  = (132, 92, 32)
    SIDE   = (142, 98, 38)
    SIDE_D = (105, 68, 22)
    LEG    = (105, 68, 22)
    METAL  = (168, 165, 175)
    METAL_D= (112, 108, 118)
    HANDLE = (125, 82, 32)
    GRID   = (155, 108, 48)

    # Legs
    _r(s, 2,  25, 5, 7, LEG)
    _r(s, 25, 25, 5, 7, LEG)
    pygame.draw.line(s, TOP_D, (2,25),(2,31),1)
    pygame.draw.line(s, TOP_D, (25,25),(25,31),1)

    # Table side face
    _r(s, 1, 17, 30, 9, SIDE)
    pygame.draw.line(s, SIDE_D, (1,17),(30,17),1)
    pygame.draw.line(s, SIDE_D, (1,25),(30,25),1)
    # Side grain lines
    for gy in range(18, 25, 2):
        pygame.draw.line(s, SIDE_D, (3,gy),(28,gy),1)

    # Table top surface
    _r(s, 1, 4, 30, 14, TOP)
    # Top highlight
    _r(s, 1, 4, 30, 2, TOP_L)
    # Grid (work surface)
    for x in range(1, 31, 10):
        pygame.draw.line(s, GRID, (x, 4), (x, 17), 1)
    for y in range(4, 18, 7):
        pygame.draw.line(s, GRID, (1, y), (30, y), 1)
    # Corner wear marks
    for cx2, cy2 in [(2,5),(28,5),(2,15),(28,15)]:
        _px(s, cx2, cy2, TOP_D)

    # Tool 1: small axe (upper-left of surface)
    pygame.draw.line(s, HANDLE, (5,15),(10,8), 2)
    pygame.draw.polygon(s, METAL, [(10,8),(14,6),(13,11),(10,10)])
    pygame.draw.line(s, METAL_D, (14,6),(13,11),1)

    # Tool 2: saw blade (right side of surface)
    pygame.draw.line(s, HANDLE, (18,16),(26,8), 2)
    for i in range(5):
        px2 = 19+i*2; py2 = 15-i
        pygame.draw.line(s, METAL, (px2,py2),(px2+1,py2-1),1)
        _px(s, px2, py2+1, METAL_D)

    # Outline
    pygame.draw.rect(s, TOP_D, (1, 4, 30, 28), 1)
    return s


def _make_crafting_table_item():
    s = _is()
    TOP = (172,125,55,255); TOP_L=(205,158,82,255); TOP_D=(132,92,32,255)
    SIDE=(142,98,38,255); METAL=(168,165,175,255); HANDLE=(125,82,32,255)
    _r(s, 2,10,18,10,SIDE); _r(s,2,4,18,7,TOP); _r(s,2,4,18,2,TOP_L)
    for x in [2,8,14]: pygame.draw.line(s,TOP_D,(x,4),(x,13),1)
    for y in [4,8,13]: pygame.draw.line(s,TOP_D,(2,y),(19,y),1)
    pygame.draw.line(s,HANDLE,(5,18),(9,11),2)
    pygame.draw.polygon(s,METAL,[(9,11),(14,9),(13,13),(10,13)])
    pygame.draw.rect(s,TOP_D,(2,4,18,17),1)
    return s

def _make_chest_item_sprite():
    s = _is()
    OUT=(42,24,5,255); WM=(145,92,32,255); WL=(188,132,58,255)
    LT=(205,155,72,255); MT=(88,78,52,255); LG=(228,195,68,255)
    pygame.draw.rect(s,OUT,(2,9,18,12),border_radius=1)
    _r(s,2,9,18,12,WM); pygame.draw.line(s,WL,(3,10),(18,10),1)
    for bx in [2,8,14]: pygame.draw.line(s,OUT,(bx,9),(bx,20),1)
    _r(s,2,3,18,7,WM); _r(s,2,3,18,2,LT)
    pygame.draw.rect(s,MT,(1,9,20,2)); pygame.draw.line(s,WL,(1,9),(20,9),1)
    pygame.draw.rect(s,LG,(8,5,6,5),border_radius=1)
    pygame.draw.circle(s,LG,(11,8),2); pygame.draw.circle(s,OUT,(11,8),1)
    pygame.draw.rect(s,OUT,(2,3,18,18),1)
    return s

def _make_wood_wall_item():
    s = _is()
    PLANK=(118,78,32,255); DARK=(78,46,14,255); LIGHT=(155,108,52,255); NAIL=(188,168,118,255)
    s.fill((0,0,0,0))
    _r(s,1,1,20,20,DARK)
    for by in [1,8,15]:
        bh=6 if by<15 else 5
        _r(s,2,by+1,18,bh,PLANK)
        pygame.draw.line(s,LIGHT,(2,by+1),(19,by+1),1)
        pygame.draw.line(s,DARK,(2,by+bh),(19,by+bh),1)
    for nx in [4,17]:
        for ny in [4,11,17]:
            pygame.draw.circle(s,NAIL,(nx,ny),1)
    pygame.draw.rect(s,DARK,(1,1,20,20),1)
    return s

def _make_stone_brick_item():
    s = _is()
    BRICK=(158,85,48,255); MORTAR=(105,92,82,255); LIGHT=(185,110,68,255); SHD=(88,38,18,255)
    pygame.draw.rect(s,MORTAR,(1,1,20,20))
    for bx,by,bw,bh in [(1,1,9,8),(11,1,9,8),(1,11,5,9),(7,11,8,9),(16,11,5,9)]:
        pygame.draw.rect(s,BRICK,(bx,by,bw,bh))
        pygame.draw.line(s,LIGHT,(bx,by),(bx+bw-2,by),1)
        pygame.draw.line(s,LIGHT,(bx,by),(bx,by+bh-2),1)
        pygame.draw.line(s,SHD,(bx,by+bh-1),(bx+bw-1,by+bh-1),1)
        pygame.draw.line(s,SHD,(bx+bw-1,by),(bx+bw-1,by+bh-1),1)
    pygame.draw.rect(s,MORTAR,(1,1,20,20),1)
    return s

def _make_campfire_item():
    s = _is()
    LOG=(108,65,22,255); ASH=(72,68,62,255)
    F1=(255,130,20,255); F2=(255,200,40,255); F3=(255,240,120,255)
    pygame.draw.ellipse(s,ASH,(3,14,16,6))
    pygame.draw.line(s,LOG,(3,17),(15,11),3); pygame.draw.line(s,LOG,(3,11),(15,17),3)
    pygame.draw.polygon(s,F1,[(11,2),(15,9),(11,8),(7,9)])
    pygame.draw.polygon(s,F2,[(11,4),(14,9),(11,8),(8,9)])
    pygame.draw.polygon(s,F3,[(11,6),(13,9),(11,8),(9,9)])
    pygame.draw.circle(s,(255,255,200,255),(11,6),1)
    return s

def _make_furnace_item_sprite():
    s = _is()
    STONE=(88,88,100,255); STONE_L=(120,120,135,255); STONE_D=(58,58,70,255)
    MOUTH=(15,10,8,255); FIRE=(220,100,20,255); FIRE_L=(255,180,50,255)
    METAL=(155,145,120,255)
    pygame.draw.rect(s,STONE,(2,2,18,19),border_radius=2)
    _scatter(s,random.Random(2051),12,[STONE_D,STONE_L],2,19,2,20)
    pygame.draw.rect(s,STONE_D,(5,4,12,11)); pygame.draw.ellipse(s,MOUTH,(5,4,12,8))
    pygame.draw.rect(s,MOUTH,(5,8,12,7))
    pygame.draw.ellipse(s,FIRE,(7,12,8,5)); pygame.draw.ellipse(s,FIRE_L,(9,13,4,3))
    pygame.draw.polygon(s,FIRE_L,[(11,8),(13,12),(11,11),(9,12)])
    _r(s,6,15,10,2,METAL); pygame.draw.line(s,(185,175,148,255),(6,15),(15,15),1)
    pygame.draw.rect(s,STONE_D,(2,2,18,19),1)
    return s

def _make_iron_ingot_item():
    s = _is()
    BASE=(148,145,158,255); LIGHT=(195,192,208,255); DARK=(95,92,105,255); SHINE=(220,218,230,255)
    pts=[(4,6),(18,6),(20,11),(18,16),(4,16),(2,11)]
    _outline(s,pts,BASE,DARK)
    pygame.draw.polygon(s,LIGHT,[(4,6),(18,6),(16,9),(6,9)])
    pygame.draw.polygon(s,SHINE,[(6,7),(14,7),(12,9),(8,9)])
    pygame.draw.polygon(s,DARK,[(6,13),(16,13),(18,16),(4,16)])
    pygame.draw.line(s,SHINE,(6,8),(14,8),1)
    return s

def _make_wheat_item():
    s = _is()
    STALK=(148,118,35,255); HEAD=(210,178,48,255); HEAD_L=(240,215,88,255)
    pygame.draw.line(s,STALK,(11,20),(11,5),2)
    pygame.draw.ellipse(s,HEAD,(8,2,7,10))
    pygame.draw.ellipse(s,HEAD_L,(9,3,5,7))
    for gy in range(4,11,3):
        pygame.draw.line(s,HEAD,(11,gy),(14,gy-1),1)
        pygame.draw.line(s,HEAD,(11,gy),(8,gy-1),1)
    pygame.draw.ellipse(s,(52,128,32,255),(3,13,9,5))
    pygame.draw.ellipse(s,(52,128,32,255),(10,16,9,5))
    return s

def _make_tomato_item():
    s = _is()
    pygame.draw.circle(s,(210,45,38,255),(11,13),8)
    pygame.draw.ellipse(s,(245,100,85,255),(6,9,5,4))
    pygame.draw.circle(s,(255,165,160,255),(8,10),1)
    pygame.draw.ellipse(s,(162,25,22,255),(5,17,12,4))
    pygame.draw.line(s,(75,120,28,255),(11,5),(11,2),2)
    pygame.draw.ellipse(s,(60,148,38,255),(8,1,7,5))
    pygame.draw.ellipse(s,(48,120,30,255),(8,1,7,5),1)
    pygame.draw.circle(s,(148,22,18,255),(11,13),8,1)
    return s

def _make_cabbage_item():
    s = _is()
    BASE=(52,140,38,255); LIGHT=(90,185,65,255); DARK=(28,95,20,255); VN=(65,160,48,255)
    pygame.draw.circle(s,DARK,(11,12),9)
    pygame.draw.circle(s,BASE,(11,12),8)
    for ang in range(0,360,50):
        a=math.radians(ang); ex=11+int(math.cos(a)*8); ey=12+int(math.sin(a)*8)
        pygame.draw.ellipse(s,BASE,(ex-4,ey-3,8,6))
    pygame.draw.circle(s,LIGHT,(9,10),5)
    pygame.draw.circle(s,VN,(11,12),3)
    pygame.draw.circle(s,DARK,(11,12),9,1)
    return s

def _make_corn_item():
    s = _is()
    LEAF=(72,140,38,255); EAR=(218,185,42,255); EAR_L=(245,218,82,255); EAR_D=(175,140,18,255)
    pygame.draw.line(s,(72,130,38,255),(11,21),(11,4),2)
    pygame.draw.ellipse(s,LEAF,(2,12,10,5)); pygame.draw.ellipse(s,LEAF,(10,9,10,5))
    pygame.draw.rect(s,EAR,(7,5,8,14),border_radius=3)
    pygame.draw.rect(s,EAR_L,(8,6,5,12))
    for ky in range(7,18,3): pygame.draw.line(s,EAR_D,(7,ky),(15,ky),1)
    pygame.draw.line(s,(180,220,120,255),(11,5),(9,2),1)
    pygame.draw.rect(s,EAR_D,(7,5,8,14),1)
    return s

def _make_coal_item():
    s = _is()
    pts = [(11,1),(18,4),(20,11),(16,19),(9,20),(2,16),(1,9),(5,3)]
    _outline(s, pts, (30, 28, 32, 255), (18, 16, 20, 255))
    pygame.draw.polygon(s, (55, 52, 60, 255), [(11,1),(18,4),(15,8),(8,6)])
    pygame.draw.polygon(s, (72, 68, 78, 255), [(11,1),(15,8),(10,9),(8,6)])
    pygame.draw.line(s, (95, 90, 108, 255), (10, 3), (15, 5), 1)
    pygame.draw.line(s, (15, 14, 18, 255), (8, 10), (14, 16), 1)
    return s

# ── New item sprites ──────────────────────────────────────────────────────────

def _make_gold_ore_item():
    s = _is()
    pts = [(11,1),(18,4),(20,11),(16,19),(9,20),(2,16),(1,9),(5,3)]
    _outline(s, pts, (115, 118, 128, 255), (55, 58, 68, 255))
    pygame.draw.polygon(s, (195, 175, 30, 255), [(8,5),(14,7),(12,13),(7,10)])
    pygame.draw.polygon(s, (225, 205, 60, 255), [(9,6),(13,8),(11,12),(8,9)])
    pygame.draw.polygon(s, (155, 158, 168, 255), [(11,1),(18,4),(14,7),(8,5)])
    pygame.draw.line(s, (245, 230, 100, 255), (9,7),(13,10), 1)
    pygame.draw.line(s, (255, 248, 128, 255), (10,7),(12,9), 1)
    pygame.draw.polygon(s, (75, 78, 88, 255), [(14,7),(20,11),(16,19),(12,13)])
    return s

def _make_gold_ingot_item():
    s = _is()
    GOLD  = (215, 190, 40, 255)
    GOLD_L= (245, 225, 100, 255)
    GOLD_D= (165, 138, 22, 255)
    SHINE = (255, 250, 180, 255)
    pts = [(4,6),(18,6),(20,11),(18,16),(4,16),(2,11)]
    _outline(s, pts, GOLD, GOLD_D)
    pygame.draw.polygon(s, GOLD_L, [(4,6),(18,6),(16,9),(6,9)])
    pygame.draw.polygon(s, SHINE,  [(6,7),(14,7),(12,9),(8,9)])
    pygame.draw.polygon(s, GOLD_D, [(6,13),(16,13),(18,16),(4,16)])
    pygame.draw.line(s, SHINE, (6,8),(14,8), 1)
    return s

def _make_golden_sword():
    return _make_sword_sprite(
        (205, 185, 35, 255), (235, 220, 80, 255), (255, 248, 140, 255),
        (205, 185, 35, 255), (118, 78, 35, 255), (185, 160, 30, 255))

def _make_rope_item():
    s = _is()
    C  = (148, 108, 55, 255)
    CL = (178, 138, 78, 255)
    pygame.draw.circle(s, C,  (11,11), 8, 3)
    pygame.draw.circle(s, CL, (11,11), 5, 2)
    pygame.draw.circle(s, C,  (11,11), 3, 1)
    pygame.draw.line(s, C, (11,3),(16,1), 2)
    pygame.draw.line(s, CL,(12,3),(17,1), 1)
    return s

def _make_bone_item():
    s = _is()
    W = (232, 225, 210, 255); WL = (250, 245, 235, 255); WD = (200, 195, 180, 255)
    pygame.draw.line(s, W, (5,18),(17,6), 3)
    pygame.draw.line(s, WL,(6,17),(16,7), 1)
    pygame.draw.circle(s, W, (5,18), 3)
    pygame.draw.circle(s, W, (6,17), 2)
    pygame.draw.circle(s, W, (17,5), 3)
    pygame.draw.circle(s, W, (16,7), 2)
    pygame.draw.circle(s, WD,(5,18), 3, 1)
    pygame.draw.circle(s, WD,(17,5), 3, 1)
    return s

def _make_leather_item():
    s = _is()
    pts = [(3,5),(10,2),(18,4),(20,12),(18,18),(10,20),(3,17),(1,10)]
    pygame.draw.polygon(s, (142, 88, 42, 255), pts)
    pygame.draw.polygon(s, (175, 115, 65, 255), [(5,6),(14,4),(17,8),(15,15),(6,16)])
    for gy in [8, 11, 14]:
        pygame.draw.line(s, (115, 68, 28, 255), (5,gy),(15,gy-2), 1)
    pygame.draw.polygon(s, (98, 58, 18, 255), pts, 1)
    return s

def _make_raw_meat_item():
    s = _is()
    pygame.draw.ellipse(s, (215, 105, 95, 255), (2, 6, 18, 12))
    pygame.draw.ellipse(s, (235, 145, 130, 255), (4, 8, 12, 8))
    pygame.draw.line(s, (245, 215, 200, 255), (5,10),(14,9), 1)
    pygame.draw.line(s, (245, 215, 200, 255), (6,13),(13,12), 1)
    pygame.draw.line(s, (232, 225, 210, 255), (14,13),(20,19), 3)
    pygame.draw.circle(s, (232, 225, 210, 255), (20,19), 2)
    pygame.draw.circle(s, (232, 225, 210, 255), (14,13), 2)
    pygame.draw.line(s, (175, 42, 42, 255), (6,17),(6,19), 1)
    pygame.draw.circle(s, (175, 42, 42, 255), (6,20), 1)
    pygame.draw.ellipse(s, (175, 65, 55, 255), (2, 6, 18, 12), 1)
    return s

def _make_cooked_meat_item():
    s = _is()
    pygame.draw.ellipse(s, (158, 78, 32, 255), (2, 6, 18, 12))
    pygame.draw.ellipse(s, (195, 108, 52, 255), (4, 8, 12, 8))
    pygame.draw.line(s, (232, 225, 210, 255), (14,13),(20,19), 3)
    pygame.draw.circle(s, (232, 225, 210, 255), (20,19), 2)
    pygame.draw.circle(s, (232, 225, 210, 255), (14,13), 2)
    pygame.draw.line(s, (108, 48, 18, 255), (4,9),(12,11), 1)
    pygame.draw.line(s, (108, 48, 18, 255), (4,12),(12,14), 1)
    pygame.draw.ellipse(s, (108, 48, 18, 255), (2, 6, 18, 12), 1)
    return s

def _make_wine_item():
    s = _is()
    pygame.draw.rect(s, (128, 22, 42, 255), (5, 7, 12, 13), border_radius=3)
    pygame.draw.rect(s, (165, 45, 65, 255), (6, 8, 4, 10), border_radius=2)
    pygame.draw.rect(s, (95, 12, 30, 255),  (5, 14, 12, 6), border_radius=2)
    pygame.draw.rect(s, (110, 18, 35, 255), (7, 4, 8, 4), border_radius=1)
    pygame.draw.rect(s, (155, 118, 62, 255),(8, 2, 6, 3), border_radius=1)
    pygame.draw.rect(s, (68, 8, 22, 255),   (5, 7, 12, 13), border_radius=3, width=1)
    pygame.draw.rect(s, (215, 205, 170, 255),(6,10,10,6))
    pygame.draw.line(s, (128, 22, 42, 255), (7,12),(14,12), 1)
    pygame.draw.line(s, (128, 22, 42, 255), (7,14),(14,14), 1)
    return s

def _make_crossbow_item():
    s = _is()
    BOW   = (138,  95,  40, 255)
    BOW_L = (175, 130,  62, 255)
    MET   = (158, 160, 175, 255)
    MET_L = (210, 212, 225, 255)
    STR   = (215, 205, 185, 255)
    pygame.draw.line(s, BOW, (2,13),(18,13), 4)
    pygame.draw.line(s, BOW_L,(3,12),(17,12), 2)
    pygame.draw.line(s, MET, (8,5),(8,21), 3)
    pygame.draw.line(s, MET_L,(9,6),(9,20), 1)
    pygame.draw.line(s, STR, (8,5),(8,21), 1)
    pygame.draw.rect(s, MET, (11,11,4,4))
    pygame.draw.rect(s, MET_L,(12,12,2,2))
    return s

def _make_bolt_item():
    s = _is()
    pygame.draw.line(s, (125, 92, 38, 255), (4,18),(16,6), 2)
    pygame.draw.line(s, (158,122, 65, 255), (5,17),(15,7), 1)
    pygame.draw.polygon(s, (188,190,202,255),[(16,6),(13,5),(12,8),(15,9)])
    pygame.draw.polygon(s, (215,218,230,255),[(16,6),(14,5),(13,7)])
    pygame.draw.polygon(s, (195,175,148,255),[(4,18),(2,15),(6,15),(5,18)])
    _px(s, 4, 18, (88,52,18,255))
    return s

def _make_bandage_item():
    s = _is()
    pygame.draw.ellipse(s, (245,240,225,255),(4, 8,14,12))
    pygame.draw.ellipse(s, (215,210,195,255),(4, 8,14,12), 1)
    for gy in [10,13,16]:
        pygame.draw.line(s, (215,210,195,255),(4,gy),(17,gy),1)
    pygame.draw.line(s, (210, 42, 42, 255),(11,10),(11,16),2)
    pygame.draw.line(s, (210, 42, 42, 255),(8, 13),(14,13),2)
    pygame.draw.rect(s, (245,240,225,255),(16,9,5,4))
    pygame.draw.rect(s, (215,210,195,255),(16,9,5,4),1)
    return s

def _make_herbal_medicine_item():
    s = _is()
    pygame.draw.rect(s, ( 65,155, 65,255),(5, 7,12,13),border_radius=3)
    pygame.draw.rect(s, (100,195,100,255),(6, 8, 4,10),border_radius=2)
    pygame.draw.rect(s, ( 42,128, 42,255),(5,14,12, 6),border_radius=2)
    pygame.draw.line(s, ( 65,155, 65,255),(6,14),(15,14),1)
    pygame.draw.rect(s, ( 55,125, 55,255),(7, 4, 8, 4),border_radius=1)
    pygame.draw.rect(s, (155,118, 62,255),(8, 2, 6, 3),border_radius=1)
    pygame.draw.rect(s, ( 32, 98, 32,255),(5, 7,12,13),border_radius=3,width=1)
    pygame.draw.line(s, (245,240,120,255),(11,9),(11,13),1)
    pygame.draw.line(s, (245,240,120,255),(9,11),(13,11),1)
    return s

def _make_wood_floor_item():
    s = _is()
    BASE  = (155, 108, 52, 255); DARK = (118, 78, 32, 255)
    LIGHT = (185, 138, 72, 255); GRN  = (135, 95, 42, 255)
    _r(s, 1, 1, 20, 9, BASE)
    pygame.draw.line(s, LIGHT, (1,1),(20,1), 1)
    pygame.draw.line(s, DARK, (1,9),(20,9), 1)
    _r(s, 1, 11, 20, 9, BASE)
    pygame.draw.line(s, LIGHT, (1,11),(20,11), 1)
    pygame.draw.line(s, DARK, (1,19),(20,19), 1)
    for gx in [5, 11, 16]:
        pygame.draw.line(s, GRN, (gx,2),(gx,8), 1)
        pygame.draw.line(s, GRN, (gx,12),(gx,18), 1)
    pygame.draw.line(s, DARK, (1,10),(20,10), 1)
    pygame.draw.rect(s, DARK, (1,1,20,19), 1)
    return s

def _make_unknown():
    s = _is()
    _r(s, 2, 2, 18, 18, (175, 48, 175, 255))
    pygame.draw.rect(s, (215, 100, 215, 255), (2, 2, 18, 18), 1)
    return s

def _init_item_sprites():
    _item_cache["wood"]           = _make_wood_item()
    _item_cache["stone"]          = _make_stone_item()
    _item_cache["dirt"]           = _make_dirt_item()
    _item_cache["torch"]          = _make_torch_item()
    _item_cache["bread"]          = _make_bread_item()
    _item_cache["apple"]          = _make_apple_item()
    _item_cache["fish"]           = _make_fish_item()
    _item_cache["wooden_sword"]   = _make_wooden_sword()
    _item_cache["stone_sword"]    = _make_stone_sword()
    _item_cache["bow"]            = _make_bow_item()
    _item_cache["arrow"]          = _make_arrow_item()
    _item_cache["water_flask"]    = _make_water_flask()
    _item_cache["wood_axe"]       = _make_wood_axe()
    _item_cache["stone_axe"]      = _make_stone_axe()
    _item_cache["wood_pickaxe"]   = _make_wood_pickaxe()
    _item_cache["stone_pickaxe"]  = _make_stone_pickaxe()
    _item_cache["berry"]          = _make_berry_item()
    _item_cache["mushroom"]       = _make_mushroom_item()
    _item_cache["cooked_fish"]    = _make_cooked_fish_item()
    _item_cache["coal"]           = _make_coal_item()
    # New items
    _item_cache["iron_ore"]       = _make_iron_ore_item()
    _item_cache["wood_shovel"]    = _make_wood_shovel()
    _item_cache["stone_shovel"]   = _make_stone_shovel()
    _item_cache["wood_hoe"]       = _make_wood_hoe()
    _item_cache["stone_hoe"]      = _make_stone_hoe()
    _item_cache["wheat_seed"]     = _make_wheat_seed()
    _item_cache["tomato_seed"]    = _make_tomato_seed()
    _item_cache["cabbage_seed"]   = _make_cabbage_seed()
    _item_cache["corn_seed"]      = _make_corn_seed()
    _item_cache["toxic_mushroom"]  = _make_toxic_mushroom_item()
    # Missing item textures
    _item_cache["crafting_table"]  = _make_crafting_table_item()
    _item_cache["chest_item"]      = _make_chest_item_sprite()
    _item_cache["wood_wall"]       = _make_wood_wall_item()
    _item_cache["stone_brick"]     = _make_stone_brick_item()
    _item_cache["campfire"]        = _make_campfire_item()
    # Furnace + smelting
    _item_cache["furnace_item"]    = _make_furnace_item_sprite()
    _item_cache["iron_ingot"]      = _make_iron_ingot_item()
    # Iron tools
    _item_cache["iron_sword"]      = _make_sword_sprite(
        (175,178,195,255),(210,212,225,255),(235,238,248,255),
        (195,168,52,255),(98,62,22,255),(165,138,48,255))
    _item_cache["iron_axe"]        = _make_axe_sprite(
        (115,78,35,255),(148,105,52,255),
        (175,178,192,255),(210,212,228,255),(240,242,252,255))
    _item_cache["iron_pickaxe"]    = _make_pickaxe_sprite(
        (115,78,35,255),(148,105,52,255),
        (175,178,192,255),(210,212,228,255))
    _item_cache["iron_shovel"]     = _make_shovel_sprite(
        (115,78,35,255),(148,105,52,255),
        (175,178,192,255),(210,212,228,255))
    _item_cache["iron_hoe"]        = _make_hoe_sprite(
        (115,78,35,255),(148,105,52,255),
        (175,178,192,255),(210,212,228,255))
    # Crop harvests
    _item_cache["wheat"]           = _make_wheat_item()
    _item_cache["tomato"]          = _make_tomato_item()
    _item_cache["cabbage"]         = _make_cabbage_item()
    _item_cache["corn"]            = _make_corn_item()
    # Gold items
    _item_cache["gold_ore"]        = _make_gold_ore_item()
    _item_cache["gold_ingot"]      = _make_gold_ingot_item()
    _item_cache["golden_sword"]    = _make_golden_sword()
    # New resources
    _item_cache["rope"]            = _make_rope_item()
    _item_cache["bone"]            = _make_bone_item()
    _item_cache["leather"]         = _make_leather_item()
    _item_cache["raw_meat"]        = _make_raw_meat_item()
    _item_cache["cooked_meat"]     = _make_cooked_meat_item()
    _item_cache["wine"]            = _make_wine_item()
    # Crossbow
    _item_cache["crossbow"]        = _make_crossbow_item()
    _item_cache["bolt"]            = _make_bolt_item()
    # Healing
    _item_cache["bandage"]         = _make_bandage_item()
    _item_cache["herbal_medicine"] = _make_herbal_medicine_item()
    _item_cache["wood_floor"]      = _make_wood_floor_item()
    _item_cache["unknown"]         = _make_unknown()

# ── player sprites ────────────────────────────────────────────────────────────

_player_frames: list[pygame.Surface] = []

def _make_player_frame(walk: int) -> pygame.Surface:
    """24×32 SRCALPHA top-down character – improved art."""
    s = pygame.Surface((24, 32), pygame.SRCALPHA)

    SKIN    = (232, 190, 145, 255)
    SKIN_SH = (192, 148, 108, 255)
    HAIR    = (52,  30,  10,  255)
    HAIR_L  = (88,  55,  20,  255)
    SHIRT   = (52,  90,  180, 255)
    SHIRT_D = (30,  60,  138, 255)
    SHIRT_L = (88, 128, 218, 255)
    PANTS   = (40,  50,  118, 255)
    PANTS_D = (25,  32,  82,  255)
    PANTS_L = (60,  75,  148, 255)
    BELT    = (58,  36,  12,  255)
    BUCKLE  = (185, 155, 52,  255)
    SHOES   = (45,  28,  14,  255)
    SHOES_L = (72,  50,  26,  255)
    EYE_W   = (245, 245, 252, 255)
    EYE_B   = (55,  88,  168, 255)
    EYE_P   = (18,  18,  22,  255)
    OUTLINE = (14,  11,   7,  210)

    leg_off = [0, 2, 0, -2][walk % 4]
    arm_off = leg_off // 2

    # Ground shadow
    sh_s = pygame.Surface((18, 4), pygame.SRCALPHA)
    pygame.draw.ellipse(sh_s, (0, 0, 0, 52), (0, 0, 18, 4))
    s.blit(sh_s, (3, 29))

    # Shoes
    _r(s, 4,  27 + leg_off//2, 6, 4, SHOES)
    _r(s, 14, 27 - leg_off//2, 6, 4, SHOES)
    pygame.draw.line(s, SHOES_L, (5,  27+leg_off//2),  (8,  27+leg_off//2),  1)
    pygame.draw.line(s, SHOES_L, (15, 27-leg_off//2), (18, 27-leg_off//2), 1)

    # Pants
    _r(s, 4,  19 + leg_off//2, 6, 9, PANTS)
    _r(s, 14, 19 - leg_off//2, 6, 9, PANTS)
    pygame.draw.line(s, PANTS_D, (4,  20+leg_off//2), (4,  26+leg_off//2), 1)
    pygame.draw.line(s, PANTS_D, (14, 20-leg_off//2), (14, 26-leg_off//2), 1)
    pygame.draw.line(s, PANTS_L, (7,  19+leg_off//2), (7,  27+leg_off//2), 1)
    pygame.draw.line(s, PANTS_L, (17, 19-leg_off//2), (17, 27-leg_off//2), 1)

    # Belt + buckle
    _r(s, 3, 19, 18, 2, BELT)
    _r(s, 10, 19, 4, 2, BUCKLE)
    _px(s, 11, 19, (220, 195, 88, 255))

    # Body / shirt
    _r(s, 3, 10, 18, 10, SHIRT)
    _r(s, 3, 10, 18, 2, SHIRT_L)                        # shoulder highlight
    pygame.draw.line(s, SHIRT_D, (3,  16), (20, 16), 1) # horizontal fold
    pygame.draw.line(s, SHIRT_D, (11, 12), (11, 19), 1) # button line
    # V-collar
    pygame.draw.polygon(s, SKIN, [(10, 10), (14, 10), (13, 13), (11, 13)])

    # Left arm + hand
    _r(s, 0, 11 + arm_off, 3, 8, SHIRT)
    pygame.draw.line(s, SHIRT_D, (0, 15+arm_off), (0, 17+arm_off), 1)
    _r(s, 0, 18 + arm_off, 3, 4, SKIN)
    _px(s, 0, 21 + arm_off, SKIN_SH)

    # Right arm + hand
    _r(s, 21, 11 - arm_off, 3, 8, SHIRT)
    pygame.draw.line(s, SHIRT_D, (23, 15-arm_off), (23, 17-arm_off), 1)
    _r(s, 21, 18 - arm_off, 3, 4, SKIN)
    _px(s, 23, 21 - arm_off, SKIN_SH)

    # Head
    _r(s, 4, 1, 16, 10, SKIN)
    _px(s, 4, 5, SKIN_SH); _px(s, 4, 6, SKIN_SH)   # jaw shadows
    _px(s, 19, 5, SKIN_SH); _px(s, 19, 6, SKIN_SH)

    # Hair
    _r(s, 4, 1, 16, 3, HAIR)    # crown
    _r(s, 4, 1, 3, 9, HAIR)     # left side
    _r(s, 17, 1, 3, 6, HAIR)    # right side
    _r(s, 6, 1, 5, 1, HAIR_L)   # highlights
    _r(s, 13, 1, 4, 1, HAIR_L)
    _px(s, 4, 8, HAIR); _px(s, 19, 8, HAIR)  # sideburns

    # Left eye
    _r(s, 7, 5, 4, 3, EYE_W)
    _r(s, 8, 5, 2, 3, EYE_B)
    _r(s, 8, 6, 2, 2, EYE_P)
    _px(s, 9, 5, (255, 255, 255, 220))
    pygame.draw.line(s, (100, 80, 55, 160), (7, 5), (10, 5), 1)

    # Right eye
    _r(s, 13, 5, 4, 3, EYE_W)
    _r(s, 14, 5, 2, 3, EYE_B)
    _r(s, 14, 6, 2, 2, EYE_P)
    _px(s, 15, 5, (255, 255, 255, 220))
    pygame.draw.line(s, (100, 80, 55, 160), (13, 5), (16, 5), 1)

    # Eyebrows
    pygame.draw.line(s, HAIR, (7, 4), (10, 4), 1)
    pygame.draw.line(s, HAIR, (13, 4), (16, 4), 1)

    # Nose
    _px(s, 11, 7, SKIN_SH)
    _px(s, 12, 8, SKIN_SH)

    # Mouth
    pygame.draw.line(s, (168, 110, 80, 255), (9, 9), (14, 9), 1)
    _px(s, 9, 10, SKIN_SH); _px(s, 14, 10, SKIN_SH)

    # Cheek blush
    _px(s, 7, 8,  (220, 148, 128, 80))
    _px(s, 16, 8, (220, 148, 128, 80))

    # Outlines
    pygame.draw.rect(s, OUTLINE, (4, 1, 16, 10), 1)
    pygame.draw.rect(s, OUTLINE, (3, 10, 18, 10), 1)

    return s

def init_player_sprites():
    global _player_frames
    _player_frames = [_make_player_frame(i) for i in range(4)]

def get_player_sprite(frame: int) -> pygame.Surface:
    if not _player_frames:
        init_player_sprites()
    return _player_frames[frame % 4]
