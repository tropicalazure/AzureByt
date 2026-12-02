#!/usr/bin/env python3
"""
Generate pixel-art animation assets for ChristmasByt (64x32).

Creates 8-frame seamless animated WebP loops for:
- 'tree':    decorated Christmas tree with a sparkling star, twinkling
             ornaments, and presents underneath
- 'snowman': waving snowman in a top hat and scarf next to a little tree

Layout matches ThanksgivingByt: the scene owns x=0..25; x=27..63 is left
empty for the countdown text drawn by the .star file. A string of chasing
Christmas lights (y=0) and the snow bank (y=29..31) span the full width so
both halves read as one scene.

Run with:  uv run --with pillow python generate_art.py
"""

import os
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
FRAME_COUNT = 8
FRAME_MS = 180

# ── Color Palette ─────────────────────────────────────────────────────────────
BG_NIGHT    = (8, 14, 36)
WIRE        = (18, 52, 30)
RED         = (229, 40, 40)
DARK_RED    = (150, 18, 24)
GREEN       = (38, 150, 60)
GREEN_DK    = (20, 92, 40)
GREEN_LT    = (90, 196, 96)
GOLD        = (255, 196, 40)
GOLD_DK     = (200, 130, 20)
BLUE        = (60, 130, 255)
BLUE_DK     = (30, 70, 170)
PINK        = (255, 110, 200)
WHITE       = (250, 250, 255)
SNOW_SHADE  = (186, 210, 240)
SNOW_DEEP   = (128, 158, 204)
TRUNK       = (110, 66, 36)
TRUNK_DK    = (72, 42, 24)
COAL        = (24, 24, 30)
CARROT      = (255, 128, 20)
HAT         = (28, 26, 34)
HAT_SHINE   = (70, 68, 84)
STICK       = (120, 80, 46)
FLAKE       = (220, 232, 255)
FLAKE_DIM   = (120, 140, 190)

GROUND_Y = 29  # first snow row; everything stands on y=28

LIGHT_COLORS = [RED, GOLD, GREEN_LT, BLUE, PINK]


def put(im, x, y, col):
    if 0 <= x < 64 and 0 <= y < 32:
        im.putpixel((x, y), col)


def blit(im, sprite, ox, oy, palette):
    for y, row in enumerate(sprite):
        for x, ch in enumerate(row):
            if ch != ".":
                put(im, ox + x, oy + y, palette[ch])


# ── Shared scenery ────────────────────────────────────────────────────────────

def draw_lights(im, frame_idx):
    """String of lights across the top edge; colors chase left to right."""
    for x in range(64):
        if x % 3 == 1:
            col = LIGHT_COLORS[(x // 3 - frame_idx) % len(LIGHT_COLORS)]
        else:
            col = WIRE
        put(im, x, 0, col)


def draw_snow_bank(im, frame_idx):
    for x in range(64):
        put(im, x, GROUND_Y, WHITE)
        put(im, x, GROUND_Y + 1, SNOW_SHADE)
        put(im, x, GROUND_Y + 2, SNOW_DEEP)
    # A few glints in the snow that wink on alternate beats.
    for i, gx in enumerate((5, 18, 33, 47, 60)):
        if (frame_idx + i) % 4 == 0:
            put(im, gx, GROUND_Y + 1, WHITE)


def draw_snowfall(im, frame_idx):
    """Flakes drifting down behind the scene (24px travel = seamless 8-frame loop)."""
    flakes = ((1, 2, FLAKE), (6, 14, FLAKE_DIM), (11, 7, FLAKE), (17, 19, FLAKE_DIM),
              (21, 4, FLAKE), (24, 12, FLAKE_DIM), (3, 21, FLAKE_DIM), (14, 1, FLAKE))
    for i, (x0, y0, col) in enumerate(flakes):
        ly = 2 + (y0 + frame_idx * 3) % 24
        lx = x0 + (1 if (frame_idx + i) % 8 < 4 else 0)
        put(im, lx, ly, col)


def draw_tree(im, cx, top, tiers, frame_idx, ornaments, snowy=True):
    """Layered evergreen. tiers = [(rows, start_halfwidth), ...] stacked from top."""
    y = top
    for rows, hw0 in tiers:
        for i in range(rows):
            hw = hw0 + i
            last = i == rows - 1
            for dx in range(-hw, hw + 1):
                if last and snowy and abs(dx) >= hw - 1:
                    col = WHITE  # snow resting on the branch tips
                elif last or dx == hw:
                    col = GREEN_DK
                elif dx == -hw:
                    col = GREEN_LT
                else:
                    col = GREEN
                put(im, cx + dx, y, col)
            y += 1
    # Ornaments twinkle to white on a staggered beat.
    for i, (dx, dy, col) in enumerate(ornaments):
        lit = (frame_idx + i * 3) % 8 in (0, 1)
        put(im, cx + dx, top + dy, WHITE if lit else col)
    return y  # first row below the tree


def draw_star(im, cx, top, frame_idx):
    star = [
        "..Y..",
        "YYYYY",
        ".YYY.",
        ".Y.Y.",
    ]
    blit(im, star, cx - 2, top, {"Y": GOLD})
    put(im, cx, top + 1, WHITE if frame_idx in (0, 1, 4, 5) else GOLD)
    # Sparkle rays on part of the loop.
    if frame_idx in (2, 3):
        for sx, sy in ((cx - 3, top - 1), (cx + 3, top - 1), (cx - 3, top + 3), (cx + 3, top + 3)):
            put(im, sx, sy, FLAKE)


def draw_present(im, x, y, w, h, box, box_dk, ribbon):
    for px in range(x, x + w):
        for py in range(y, y + h):
            put(im, px, py, box_dk if px == x + w - 1 else box)
    rx = x + w // 2
    for py in range(y, y + h):
        put(im, rx, py, ribbon)
    for px in range(x, x + w):
        put(im, px, y + 1, ribbon)
    # Bow on top.
    put(im, rx - 1, y - 1, ribbon)
    put(im, rx + 1, y - 1, ribbon)


# ── Scenes ────────────────────────────────────────────────────────────────────

def scene_tree(im, frame_idx):
    cx = 12
    draw_star(im, cx, 3, frame_idx)
    ornaments = [
        (-1, 3, RED), (1, 5, BLUE), (-2, 6, GOLD),
        (1, 8, PINK), (-3, 9, RED), (3, 10, GOLD), (-1, 11, BLUE),
        (-2, 13, GOLD), (3, 14, RED), (-6, 15, BLUE), (0, 15, PINK),
        (6, 16, RED), (-4, 17, PINK), (2, 17, BLUE),
    ]
    # Tree body starts just under the star: rows y=7..23.
    bottom = draw_tree(im, cx, 7, [(5, 0), (5, 2), (7, 3)], frame_idx, ornaments)
    for py in range(bottom, GROUND_Y):
        put(im, cx - 1, py, TRUNK)
        put(im, cx, py, TRUNK)
        put(im, cx + 1, py, TRUNK_DK)
    draw_present(im, 3, 23, 7, 6, RED, DARK_RED, GOLD)
    draw_present(im, 15, 25, 6, 4, BLUE, BLUE_DK, WHITE)
    draw_present(im, 21, 26, 4, 3, GREEN, GREEN_DK, RED)


def fill_circle(im, cx, cy, r, col, shade):
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            d2 = dx * dx + dy * dy
            if d2 <= r * r:
                # Shade the lower-right rim.
                put(im, x, y, shade if (dx + dy) > r * 0.75 else col)


def scene_snowman(im, frame_idx):
    # Little tree on the right side of the scene.
    draw_star(im, 20, 9, frame_idx)
    mini = [(-1, 2, RED), (1, 4, GOLD), (-2, 6, BLUE), (2, 8, PINK), (-1, 10, GOLD), (3, 11, RED)]
    bottom = draw_tree(im, 20, 13, [(4, 0), (4, 1), (5, 2)], frame_idx, mini)
    for py in range(bottom, GROUND_Y):
        put(im, 20, py, TRUNK)

    cx = 8
    # Body: three snowballs stacked on the bank.
    fill_circle(im, cx, 24.5, 4.6, WHITE, SNOW_SHADE)
    fill_circle(im, cx, 16.5, 3.7, WHITE, SNOW_SHADE)
    fill_circle(im, cx, 10.5, 2.9, WHITE, SNOW_SHADE)

    # Coal buttons.
    put(im, cx, 15, COAL)
    put(im, cx, 17, COAL)
    put(im, cx, 23, COAL)

    # Face: eyes (blink on frame 6), carrot nose, smile.
    if frame_idx != 6:
        put(im, cx - 1, 9, COAL)
        put(im, cx + 1, 9, COAL)
    put(im, cx + 1, 10, CARROT)
    put(im, cx + 2, 10, CARROT)
    put(im, cx + 3, 10, CARROT)
    put(im, cx - 1, 12, COAL)
    put(im, cx, 12, COAL)
    put(im, cx + 1, 12, COAL)

    # Top hat with a red band.
    for px in range(cx - 3, cx + 4):
        put(im, px, 7, HAT)
    for py in range(3, 7):
        for px in range(cx - 2, cx + 3):
            put(im, px, py, HAT_SHINE if px == cx - 1 else HAT)
    for px in range(cx - 2, cx + 3):
        put(im, px, 6, RED)

    # Scarf with a tail that flaps.
    for px in range(cx - 3, cx + 4):
        put(im, px, 13, RED)
    flap = 1 if frame_idx in (2, 3, 6, 7) else 0
    put(im, cx - 2, 14, DARK_RED)
    put(im, cx - 2 - flap, 15, RED)

    # Stick arms: left one rests, right one waves.
    for sx, sy in ((cx - 4, 16), (cx - 5, 15), (cx - 6, 14), (cx - 7, 13)):
        put(im, sx, sy, STICK)
    if frame_idx in (0, 1, 4, 5):
        arm = ((cx + 4, 15), (cx + 5, 14), (cx + 6, 13), (cx + 7, 12), (cx + 7, 11))
    else:
        arm = ((cx + 4, 16), (cx + 5, 15), (cx + 6, 15), (cx + 7, 14), (cx + 8, 14))
    for sx, sy in arm:
        put(im, sx, sy, STICK)


def mirror(halves):
    """Portraits are symmetric: each row is its left half up to the center column."""
    return [row + row[-2::-1] for row in halves]


# ── Rudolph portrait ──────────────────────────────────────────────────────────

FUR       = (140, 84, 44)
FUR_DK    = (92, 54, 28)
MUZZLE    = (222, 184, 135)
ANTLER    = (214, 190, 150)
NOSE      = (255, 30, 40)
NOSE_GLOW = (255, 150, 140)

RUDOLPH = mirror([
    ".a..a.......",
    ".aa.a.......",
    "..aaa..a....",
    "...aa.aa....",
    "....aaa.....",
    ".....aa.....",
    "..bb..aBBBBB",
    ".btTb.BBBBBB",
    "..btTbBBBBBB",
    "...bbBBBBBBB",
    ".....BBBBBBB",
    ".....BWKBBBB",
    ".....BKKBBBB",
    ".....BBBBBBB",
    "......BBBttt",
    "......BBtttt",
    "......BtttNN",
    "......BttNNN",
    "......btttNN",
    "......bttKtt",
    ".......btKKK",
    "........bttt",
    "......RRRRRR",
    ".....BBBBBRG",
    "...BBBBBBttt",
    "..BBBBBBtttt",
    ".BBBBBBBtttt",
])
RUDOLPH_PALETTE = {
    "a": ANTLER, "B": FUR, "b": FUR_DK, "t": MUZZLE, "T": (240, 170, 160),
    "W": WHITE, "K": COAL, "N": NOSE, "R": RED, "G": GOLD,
}


def scene_rudolph(im, frame_idx):
    ox, oy = 1, 2  # 23 wide, center column lands on x=12
    blit(im, RUDOLPH, ox, oy, RUDOLPH_PALETTE)
    cx = ox + 11

    # Blink on frame 6.
    if frame_idx == 6:
        for ex in (cx - 5, cx - 4, cx + 4, cx + 5):
            put(im, ex, oy + 11, FUR)
            put(im, ex, oy + 12, FUR_DK)

    # The nose pulses: bright frames light up the muzzle around it.
    bright = frame_idx in (0, 1, 2, 4, 5)
    put(im, cx - 1, oy + 16, NOSE_GLOW if bright else NOSE)  # highlight
    if bright:
        for gx, gy in ((cx - 3, oy + 17), (cx + 3, oy + 17), (cx - 2, oy + 15),
                       (cx + 2, oy + 15), (cx, oy + 15), (cx - 2, oy + 19), (cx + 2, oy + 19)):
            put(im, gx, gy, NOSE_GLOW)

    # Bell on the collar jingles side to side.
    put(im, cx, oy + 23, FUR)
    put(im, cx + (1 if frame_idx % 4 < 2 else -1), oy + 23, GOLD)


# ── Santa portrait + Christmas Day entrance ───────────────────────────────────

SKIN    = (255, 206, 172)
CHEEK   = (255, 132, 132)
SNOSE   = (240, 150, 128)
MOUTH   = (120, 20, 30)

SANTA = mirror([
    "..........WW",
    ".........WWW",
    "..........WW",
    "..........RR",
    ".........rRR",
    "........rRRR",
    ".......rRRRR",
    "......rRRRRR",
    ".....rRRRRRR",
    "....WWWWWWWW",
    "...WwWWWWWWW",
    "....SSWWSSSS",
    "...SSSSKSSSS",
    "...SPPSSSSNN",
    "..WWSSSWWWWW",
    ".WWWWWWWWWMM",
    ".WWWWWWWWWWW",
    ".WwWWWWWWWWW",
    "..WWWWWWWWWW",
    "..WwWWWWWWWW",
    "....WWWWWWWW",
    ".RRR.WWWWWWW",
    "RRRRRRWWWWWW",
    "RRRRRRRWWWWW",
    "RRRRRRRRWWWW",
    "rRRRRRRRRWWW",
    "rRRRRRRRRRWW",
    "rRRRRRRRRRRW",
])
SANTA_PALETTE = {
    "W": WHITE, "w": SNOW_SHADE, "R": RED, "r": DARK_RED, "S": SKIN,
    "P": CHEEK, "K": COAL, "N": SNOSE, "M": MOUTH,
}

SLEIGH = [
    "..........a.a.",
    "..R......a.bb.",
    "RRR....bbbbbbN",
    "RRRR...b.b.b..",
    "GGGGG.........",
]
SLEIGH_PALETTE = {"R": RED, "G": GOLD, "a": ANTLER, "b": FUR, "N": NOSE}

INTRO_FLY = 10                  # sleigh crosses the whole display
INTRO_FLASH = 2                 # white flash + starburst
RISE = [26, 18, 11, 6, 2, 0, -1, 0]  # Santa pops up out of the snow bank
SANTA_INTRO = INTRO_FLY + INTRO_FLASH + len(RISE)  # 20 frames before the text shows
SANTA_HOLD = 96                 # ~11.5s of jolly Santa at 120ms per frame


def draw_santa(im, ox, oy, mouth_open=False, wink=False):
    blit(im, SANTA, ox, oy, SANTA_PALETTE)
    cx = ox + 11
    if not mouth_open:
        for mx in range(cx - 1, cx + 2):
            put(im, mx, oy + 15, WHITE)
    if wink:
        put(im, cx + 4, oy + 12, SKIN)
        put(im, cx + 3, oy + 12, COAL)
        put(im, cx + 5, oy + 12, COAL)


def santa_frame(i):
    im = Image.new("RGB", (64, 32), BG_NIGHT)
    draw_snowfall(im, i)
    ox, oy = 1, 1

    if i < INTRO_FLY:
        # Sleigh streaks across the sky, leaving a sparkle trail.
        sx = -14 + i * 9
        sy = 6 - (i % 3 == 1)
        for t in range(1, 4):
            put(im, sx - t * 4, sy + 3, GOLD if t == 1 else GOLD_DK)
            put(im, sx - t * 4 + 2, sy + 1, FLAKE)
        blit(im, SLEIGH, sx, sy, SLEIGH_PALETTE)
    elif i < INTRO_FLY + INTRO_FLASH:
        k = i - INTRO_FLY
        if k == 0:
            im = Image.new("RGB", (64, 32), (255, 250, 225))
        else:
            # Starburst where Santa is about to appear.
            cx, cy = 12, 16
            for r in range(2, 13, 2):
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    put(im, cx + dx * r, cy + dy * r, GOLD if r % 4 else WHITE)
    elif i < SANTA_INTRO:
        draw_santa(im, ox, oy + RISE[i - INTRO_FLY - INTRO_FLASH], mouth_open=True)
    else:
        h = (i - SANTA_INTRO) % 16
        # "HO! HO! HO!" then a wink.
        draw_santa(im, ox, oy, mouth_open=h in (0, 2, 4), wink=h in (10, 11))
        # Sparkles twinkle around him.
        for j, (sx, sy) in enumerate(((1, 4), (23, 6), (2, 17), (24, 15), (20, 2))):
            if (h + j * 3) % 6 < 2:
                put(im, sx, sy, GOLD)

    draw_lights(im, i)
    draw_snow_bank(im, i)
    return im


SCENES = {"tree": scene_tree, "snowman": scene_snowman, "rudolph": scene_rudolph}


def draw_frame(frame_idx, style="tree"):
    im = Image.new("RGB", (64, 32), BG_NIGHT)
    draw_snowfall(im, frame_idx)
    SCENES[style](im, frame_idx)
    draw_lights(im, frame_idx)
    draw_snow_bank(im, frame_idx)
    return im


def save_webp(name, frames):
    out_path = os.path.join(ROOT, f"christmas_{name}.webp")
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_MS,
        loop=0,
        lossless=True,
    )
    print(f"Generated {out_path} ({len(frames)} frames, {os.path.getsize(out_path)} bytes)")


def build_all():
    for style in SCENES:
        save_webp(style, [draw_frame(i, style) for i in range(FRAME_COUNT)])
    save_webp("santa", [santa_frame(i) for i in range(SANTA_INTRO + SANTA_HOLD)])


if __name__ == "__main__":
    build_all()
