"""Procedural asset generator for Thanos vs Thor (sprites, portraits, backdrops, audio).

Generates crisp pixel-art Thor animation frames matching Thanos's existing style,
HUD portraits, cosmic battlefield & intro backdrops, and synthesized OGG audio.
"""
from __future__ import annotations

import math
import pathlib
import random
import shutil
import struct
import subprocess
import tempfile
import wave
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "assets" / "platformer"
AUDIO_DIR = ROOT / "assets" / "audio"
IMG_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# 1. Pixel-Art Thor Sprites & Mjölnir (matching Thanos's 70x70 pixel style)
# ---------------------------------------------------------------------------
THOR_PALETTE = {
    ".": (0, 0, 0, 0),
    "O": (16, 12, 28, 255),      # Dark crisp outline
    "H": (244, 198, 76, 255),    # Golden blonde hair
    "h": (186, 134, 34, 255),    # Hair shadow
    "S": (244, 198, 164, 255),   # Skin
    "s": (200, 148, 114, 255),   # Skin shadow
    "E": (130, 238, 255, 255),   # Glowing lightning eyes
    "R": (206, 36, 48, 255),     # Cape crimson
    "r": (138, 20, 34, 255),     # Cape shadow
    "A": (90, 108, 138, 255),    # Asgardian armor mid
    "a": (52, 64, 88, 255),      # Armor dark
    "L": (188, 206, 228, 255),   # Silver plate highlight
    "M": (146, 160, 184, 255),   # Silver mid / Uru metal
    "D": (34, 40, 58, 255),      # Dark pants / undersuit
    "B": (108, 70, 40, 255),     # Leather handle / boots
    "b": (68, 42, 24, 255),      # Dark leather
    "G": (240, 190, 58, 255),    # Gold trim
    "C": (96, 224, 255, 255),    # Electric accent
}


def render_pixel_art(rows: list[str], palette: dict[str, tuple[int, int, int, int]], scale: int = 2, canvas: tuple[int, int] = (70, 70), offset_y: int = 0) -> Image.Image:
    h = len(rows)
    w = max(len(r) for r in rows)
    sprite = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            col = palette.get(ch, (0, 0, 0, 0))
            if col[3] == 0:
                continue
            for dy in range(scale):
                for dx in range(scale):
                    sprite.putpixel((x * scale + dx, y * scale + dy), col)
    out = Image.new("RGBA", canvas, (0, 0, 0, 0))
    ox = (canvas[0] - sprite.width) // 2
    oy = canvas[1] - sprite.height + offset_y
    out.alpha_composite(sprite, (ox, oy))
    return out


def build_thor_frame(leg_pose: str = "idle", arm_pose: str = "idle", cape_flare: int = 0) -> Image.Image:
    """Assemble a crisp 35x35 logical-pixel Thor frame scaled 2x to 70x70."""
    # Start with clean pixel grid
    W, H = 35, 35
    grid = [["." for _ in range(W)] for _ in range(H)]

    def px(x: int, y: int, c: str) -> None:
        if 0 <= x < W and 0 <= y < H:
            grid[y][x] = c

    def rect(x: int, y: int, w: int, h: int, c: str) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                px(xx, yy, c)

    # Flowing crimson cape behind body
    for y in range(11, 29):
        flare = int(((y - 11) / 18.0) * (4 + cape_flare))
        left_x = max(2, 10 - flare)
        right_x = 18 if y < 22 else 15
        for x in range(left_x, right_x):
            col = "R" if (x + y) % 5 != 0 else "r"
            if x <= left_x + 1:
                col = "r"
            px(x, y, col)

    # Head (x: 13..23, y: 4..14)
    # Blonde flowing hair back
    rect(11, 6, 4, 9, "h")
    rect(12, 4, 10, 4, "H")
    rect(13, 3, 8, 2, "H")
    # Face
    rect(14, 7, 9, 6, "S")
    rect(14, 7, 2, 5, "s")
    # Brow & glowing cyan eyes
    rect(15, 8, 3, 1, "h")
    rect(19, 8, 3, 1, "h")
    rect(16, 9, 2, 1, "E")
    rect(20, 9, 2, 1, "E")
    # Beard / chin
    rect(14, 11, 9, 3, "H")
    rect(15, 13, 7, 1, "h")
    rect(17, 11, 4, 1, "s")  # mouth shadow
    # Winged silver helm accent / hair side
    rect(12, 6, 2, 3, "L")
    rect(11, 5, 2, 2, "L")
    rect(22, 6, 2, 3, "H")

    # Torso & Asgardian armor (x: 12..23, y: 14..23)
    rect(12, 14, 11, 9, "A")
    rect(12, 14, 11, 2, "a")
    # Iconic 6 silver armor discs
    for dx, dy in [(14, 16), (19, 16), (14, 19), (19, 19), (14, 21), (19, 21)]:
        rect(dx, dy, 2, 2, "L")
        px(dx + 1, dy + 1, "M")
    # Gold clasp / belt
    rect(12, 14, 2, 2, "G")
    rect(21, 14, 2, 2, "G")
    rect(12, 22, 11, 2, "b")
    rect(16, 22, 3, 2, "G")
    # Center tunic seam
    rect(17, 15, 1, 7, "a")

    # Back arm (left side of sprite)
    if arm_pose == "jump":
        rect(9, 11, 3, 6, "S")
        rect(10, 14, 2, 2, "R")
    elif arm_pose == "fall":
        rect(8, 13, 4, 5, "S")
        rect(8, 13, 2, 2, "R")
    else:
        bx = 9 if arm_pose == "walk0" else (11 if arm_pose == "walk2" else 10)
        rect(bx, 15, 3, 6, "A")
        rect(bx, 19, 3, 2, "S")

    # Legs & boots
    if leg_pose == "idle":
        rect(13, 24, 4, 6, "D")
        rect(18, 24, 4, 6, "D")
        rect(13, 29, 5, 4, "B")
        rect(18, 29, 5, 4, "B")
        rect(13, 29, 5, 1, "M")
        rect(18, 29, 5, 1, "M")
    elif leg_pose == "walk0":
        rect(11, 24, 4, 6, "D")
        rect(19, 24, 4, 6, "D")
        rect(10, 29, 5, 4, "B")
        rect(20, 29, 5, 4, "B")
        rect(10, 29, 5, 1, "M")
        rect(20, 29, 5, 1, "M")
    elif leg_pose == "walk1":
        rect(14, 24, 4, 6, "D")
        rect(17, 24, 4, 6, "D")
        rect(14, 29, 5, 4, "B")
        rect(18, 29, 4, 4, "B")
        rect(14, 29, 5, 1, "M")
    elif leg_pose == "walk2":
        rect(18, 24, 4, 6, "D")
        rect(11, 24, 4, 6, "D")
        rect(19, 29, 5, 4, "B")
        rect(10, 29, 5, 4, "B")
        rect(19, 29, 5, 1, "M")
        rect(10, 29, 5, 1, "M")
    elif leg_pose == "walk3":
        rect(13, 24, 4, 6, "D")
        rect(17, 24, 4, 6, "D")
        rect(13, 29, 4, 4, "B")
        rect(17, 29, 5, 4, "B")
        rect(17, 29, 5, 1, "M")
    elif leg_pose == "jump":
        rect(12, 24, 4, 5, "D")
        rect(19, 23, 4, 5, "D")
        rect(11, 28, 5, 4, "B")
        rect(20, 26, 5, 4, "B")
        rect(11, 28, 5, 1, "M")
        rect(20, 26, 5, 1, "M")
    elif leg_pose == "fall":
        rect(11, 24, 4, 6, "D")
        rect(19, 24, 4, 6, "D")
        rect(10, 29, 5, 4, "B")
        rect(20, 29, 5, 4, "B")
        rect(10, 29, 5, 1, "M")
        rect(20, 29, 5, 1, "M")

    # Front arm + shoulder pauldrons
    rect(22, 14, 3, 3, "L")
    if arm_pose == "jump":
        rect(23, 10, 3, 6, "S")
        rect(23, 12, 3, 2, "M")
    elif arm_pose == "fall":
        rect(23, 13, 4, 5, "S")
        rect(24, 15, 3, 2, "M")
    else:
        fy = 16 if arm_pose != "walk2" else 15
        rect(22, fy, 4, 4, "A")
        rect(24, fy + 2, 3, 3, "S")

    # Automatic crisp 1px dark outline around non-transparent pixels
    outlined = [row[:] for row in grid]
    for y in range(H):
        for x in range(W):
            if grid[y][x] == ".":
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < W and 0 <= ny < H and grid[ny][nx] != ".":
                        outlined[y][x] = "O"
                        break

    rows = ["".join(r) for r in outlined]
    return render_pixel_art(rows, THOR_PALETTE, scale=2, canvas=(70, 70))


def build_mjolnir() -> Image.Image:
    art = [
        "....OOOOOOOOO..",
        "...OMLLLLLLMMO.",
        "...OMLMMMMMMMO.",
        "...OMMCLLCMMMO.",
        "...OMMMMMMMaMO.",
        "...OaaaaaaaaaO.",
        "....OOOOBBOOO..",
        ".......OBbO....",
        ".......OBBO....",
        ".......OBbO....",
        ".......OBBO....",
        ".......OBbO....",
        "......OOBBOO...",
        "......OLLLLOO..",
        ".......OOOO....",
    ]
    return render_pixel_art(art, THOR_PALETTE, scale=2, canvas=(36, 36), offset_y=-3)


def build_portraits() -> None:
    """Create bold 128x128 cinematic HUD portraits for Thanos and Thor."""
    def make_portrait(is_thanos: bool) -> Image.Image:
        size = 128
        img = Image.new("RGBA", (size, size), (12, 10, 24, 255))
        draw = ImageDraw.Draw(img)

        # Atmospheric radial backdrop
        for r in range(72, 0, -2):
            t = 1.0 - r / 72.0
            if is_thanos:
                col = (int(28 + 135 * t), int(12 + 30 * t), int(48 + 150 * t), 255)
            else:
                col = (int(12 + 35 * t), int(24 + 135 * t), int(56 + 175 * t), 255)
            draw.ellipse((64 - r, 60 - r, 64 + r, 60 + r), fill=col)

        if is_thanos:
            # Shoulders / gold armor
            draw.polygon([(8, 128), (22, 86), (106, 86), (120, 128)], fill=(198, 146, 34, 255), outline=(22, 14, 34, 255))
            draw.polygon([(36, 92), (92, 92), (102, 128), (26, 128)], fill=(238, 186, 56, 255))
            draw.rectangle((46, 98, 82, 128), fill=(118, 72, 22, 255))
            # Head
            draw.rounded_rectangle((28, 16, 100, 102), radius=28, fill=(134, 72, 178, 255), outline=(22, 12, 34, 255), width=4)
            # Helmet brow ridges
            draw.arc((30, 16, 98, 62), 180, 360, fill=(178, 118, 226, 255), width=8)
            draw.polygon([(34, 48), (62, 56), (58, 64), (32, 56)], fill=(78, 36, 116, 255))
            draw.polygon([(94, 48), (66, 56), (70, 64), (96, 56)], fill=(78, 36, 116, 255))
            # Glowing eyes
            draw.polygon([(40, 56), (56, 59), (55, 65), (41, 63)], fill=(255, 244, 152, 255))
            draw.polygon([(88, 56), (72, 59), (73, 65), (87, 63)], fill=(255, 244, 152, 255))
            # Frown & iconic ribbed chin
            draw.arc((44, 73, 84, 92), 195, 345, fill=(58, 26, 86, 255), width=4)
            for cx in (46, 56, 66, 76):
                draw.line((cx, 82, cx, 99), fill=(72, 34, 108, 255), width=3)
            # Rim light
            draw.arc((28, 16, 100, 102), 205, 335, fill=(238, 162, 255, 220), width=3)
            # Tiny Infinity Stone shimmer
            stones = [(217, 70, 239), (56, 189, 248), (239, 68, 68), (249, 115, 22), (34, 197, 94), (253, 224, 71)]
            for i, sc in enumerate(stones):
                sx = 29 + i * 14
                draw.ellipse((sx - 3, 112 - 3, sx + 3, 112 + 3), fill=(*sc, 255))
        else:
            # Red cape backdrop
            draw.polygon([(4, 128), (18, 72), (110, 72), (124, 128)], fill=(176, 28, 42, 255))
            # Armor shoulders
            draw.polygon([(16, 128), (26, 86), (102, 86), (112, 128)], fill=(62, 78, 112, 255), outline=(14, 18, 32, 255))
            draw.ellipse((32, 92, 54, 114), fill=(198, 218, 238, 255), outline=(44, 58, 84, 255), width=2)
            draw.ellipse((74, 92, 96, 114), fill=(198, 218, 238, 255), outline=(44, 58, 84, 255), width=2)
            # Long blonde hair back
            draw.polygon([(22, 34), (106, 34), (110, 104), (18, 104)], fill=(198, 146, 38, 255))
            # Face
            draw.rounded_rectangle((36, 26, 92, 96), radius=20, fill=(242, 194, 158, 255), outline=(24, 18, 30, 255), width=3)
            # Blonde beard
            draw.polygon([(36, 68), (92, 68), (88, 96), (64, 104), (40, 96)], fill=(232, 182, 62, 255))
            draw.polygon([(48, 76), (80, 76), (76, 84), (52, 84)], fill=(184, 128, 32, 255))
            # Hair crown
            draw.polygon([(24, 48), (32, 18), (64, 10), (96, 18), (104, 48), (88, 36), (40, 36)], fill=(248, 206, 86, 255))
            # Electric glowing eyes
            draw.ellipse((44, 51, 58, 60), fill=(120, 240, 255, 255))
            draw.ellipse((47, 53, 55, 58), fill=(255, 255, 255, 255))
            draw.ellipse((70, 51, 84, 60), fill=(120, 240, 255, 255))
            draw.ellipse((73, 53, 81, 58), fill=(255, 255, 255, 255))
            # Lightning crackle accents
            draw.line((18, 18, 30, 34, 24, 40, 38, 56), fill=(160, 242, 255, 240), width=3)
            draw.line((110, 22, 98, 42, 104, 48, 90, 66), fill=(160, 242, 255, 240), width=3)

        # Vignette border
        draw.rectangle((0, 0, size - 1, size - 1), outline=(235, 220, 255, 190) if is_thanos else (140, 232, 255, 190), width=4)
        return img

    make_portrait(True).save(IMG_DIR / "portrait_thanos.png")
    make_portrait(False).save(IMG_DIR / "portrait_thor.png")


# ---------------------------------------------------------------------------
# 2. Cosmic Destroyed Battlefield & Intro Space Planet Backdrops (1280x720)
# ---------------------------------------------------------------------------
def build_battlefield_bg() -> None:
    W, H = 1280, 720
    rng = random.Random(2026)
    img = Image.new("RGBA", (W, H), (8, 6, 18, 255))
    draw = ImageDraw.Draw(img)

    # Vertical cosmic dusk gradient
    for y in range(H):
        t = y / H
        if t < 0.45:
            k = t / 0.45
            col = (
                int(10 + 38 * k),
                int(7 + 16 * k),
                int(24 + 44 * k),
                255,
            )
        elif t < 0.78:
            k = (t - 0.45) / 0.33
            col = (
                int(48 + 78 * k),
                int(23 + 22 * k),
                int(68 - 22 * k),
                255,
            )
        else:
            k = (t - 0.78) / 0.22
            col = (
                int(126 - 92 * k),
                int(45 - 28 * k),
                int(46 - 26 * k),
                255,
            )
        draw.line((0, y, W, y), fill=col)

    # Stars & cosmic dust
    for _ in range(220):
        sx = rng.randint(0, W - 1)
        sy = rng.randint(0, int(H * 0.56))
        br = rng.randint(150, 255)
        r = 1 if rng.random() < 0.85 else 2
        draw.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(br, br - 10, 255, rng.randint(110, 235)))

    # Nebula bloom (purple left for Thanos, cyan-blue right for Thor)
    nebula = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nebula)
    nd.ellipse((-80, -40, 620, 420), fill=(138, 44, 210, 72))
    nd.ellipse((680, -60, 1380, 400), fill=(46, 132, 224, 70))
    nd.ellipse((320, 180, 980, 520), fill=(214, 72, 46, 48))
    nebula = nebula.filter(ImageFilter.GaussianBlur(58))
    img.alpha_composite(nebula)

    # Distant shattered planet in upper sky
    px, py, pr = 900, 170, 92
    planet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(planet)
    pd.ellipse((px - pr - 24, py - pr - 24, px + pr + 24, py + pr + 24), fill=(235, 112, 68, 52))
    pd.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(62, 42, 74, 255))
    pd.ellipse((px - pr + 14, py - pr + 12, px + pr - 18, py + pr - 16), fill=(98, 66, 108, 255))
    # Shattered molten fissure across planet
    pd.polygon([(px - 55, py - 70), (px - 18, py - 12), (px + 10, py + 4), (px + 42, py + 76), (px + 12, py + 62), (px - 32, py - 2)], fill=(255, 132, 52, 255))
    pd.line((px - 55, py - 70, px - 18, py - 12, px + 10, py + 4, px + 42, py + 76), fill=(255, 228, 134, 255), width=4)
    # Orbiting shattered shards
    for dx, dy, sz in [(105, -24, 16), (124, 8, 11), (96, 38, 14), (-102, -40, 10), (74, -84, 12)]:
        pd.polygon([(px + dx - sz, py + dy), (px + dx, py + dy - sz), (px + dx + sz, py + dy + 4), (px + dx - 2, py + dy + sz // 2)], fill=(78, 54, 86, 255))
    planet = planet.filter(ImageFilter.GaussianBlur(1))
    img.alpha_composite(planet)

    # Storm cloud banks
    clouds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(clouds)
    for _ in range(34):
        cx = rng.randint(-80, W + 80)
        cy = rng.randint(150, 390)
        rw = rng.randint(120, 260)
        rh = rng.randint(36, 74)
        tint = (42, 26, 56, 85) if cx < W // 2 else (24, 34, 58, 88)
        cd.ellipse((cx - rw, cy - rh, cx + rw, cy + rh), fill=tint)
    clouds = clouds.filter(ImageFilter.GaussianBlur(26))
    img.alpha_composite(clouds)

    # Far jagged mountains
    far_pts = [(0, H), (0, 470)]
    for x in range(0, W + 64, 64):
        far_pts.append((x, 420 + rng.randint(-75, 55)))
    far_pts.append((W, H))
    draw.polygon(far_pts, fill=(32, 20, 42, 255))

    # Mid ruined pillars & arches silhouette
    mid_pts = [(0, H), (0, 520)]
    for x in range(0, W + 48, 48):
        mid_pts.append((x, 495 + rng.randint(-42, 28)))
    mid_pts.append((W, H))
    draw.polygon(mid_pts, fill=(22, 14, 30, 255))

    # Iconic broken gothic/Asgardian ruins on both flanks
    ruins = ImageDraw.Draw(img)
    # Left ruined arch
    ruins.rectangle((70, 350, 120, 590), fill=(26, 18, 38, 255), outline=(66, 40, 86, 255), width=2)
    ruins.polygon([(120, 350), (200, 330), (220, 376), (120, 390)], fill=(30, 20, 44, 255))
    ruins.rectangle((210, 410, 252, 590), fill=(24, 16, 36, 255))
    # Right broken skyscraper / spire
    ruins.polygon([(1040, 590), (1060, 340), (1120, 300), (1152, 348), (1140, 590)], fill=(20, 20, 38, 255), outline=(56, 74, 108, 255), width=2)
    ruins.rectangle((960, 430, 1012, 590), fill=(24, 22, 40, 255))
    ruins.line((1084, 330, 1110, 540), fill=(255, 112, 54, 150), width=3)  # burning crack

    # Glowing horizon fire band
    horizon = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(horizon)
    hd.ellipse((-100, 500, W + 100, 680), fill=(235, 92, 38, 66))
    horizon = horizon.filter(ImageFilter.GaussianBlur(34))
    img.alpha_composite(horizon)

    # Ruined cosmic battlefield ground floor (walkable floor at y=580)
    floor_y = 580
    draw.rectangle((0, floor_y, W, H), fill=(28, 22, 38, 255))
    draw.rectangle((0, floor_y, W, floor_y + 10), fill=(72, 58, 92, 255))
    # Stone slab perspective lines
    for i in range(18):
        x_top = i * (W // 16)
        x_bot = int((x_top - W / 2) * 1.65 + W / 2)
        draw.line((x_top, floor_y + 4, x_bot, H), fill=(46, 36, 62, 210), width=2)
    for gy in (floor_y + 28, floor_y + 62, floor_y + 102):
        draw.line((0, gy, W, gy), fill=(42, 32, 56, 200), width=2)
    # Subtle glowing baseline fissures
    for fx, fw in [(180, 120), (580, 180), (960, 130)]:
        draw.line((fx, floor_y + 38, fx + fw // 2, floor_y + 52, fx + fw, floor_y + 40), fill=(242, 118, 46, 160), width=3)
        draw.line((fx, floor_y + 38, fx + fw // 2, floor_y + 52, fx + fw, floor_y + 40), fill=(255, 212, 118, 200), width=1)

    img.convert("RGB").save(IMG_DIR / "battlefield_bg.png")


def build_space_planet() -> None:
    """Create a deep-space destroyed planet vista for the cinematic intro."""
    W, H = 1280, 720
    rng = random.Random(77)
    img = Image.new("RGBA", (W, H), (3, 2, 10, 255))
    draw = ImageDraw.Draw(img)

    for _ in range(380):
        sx = rng.randint(0, W - 1)
        sy = rng.randint(0, H - 1)
        c = rng.randint(140, 255)
        r = 1 if rng.random() < 0.88 else 2
        draw.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(c, c - 6, 255, rng.randint(120, 255)))

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((340, 110, 940, 650), fill=(195, 76, 48, 86))
    gd.ellipse((200, 60, 740, 480), fill=(132, 48, 210, 62))
    gd.ellipse((580, 180, 1140, 640), fill=(48, 134, 232, 54))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(glow)

    cx, cy, r = 640, 360, 185
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(52, 34, 62, 255))
    draw.ellipse((cx - r + 26, cy - r + 22, cx + r - 30, cy + r - 28), fill=(84, 54, 88, 255))
    # Huge magma fracture tearing the planet apart
    crack = [(cx - 120, cy - 135), (cx - 48, cy - 30), (cx + 12, cy + 8), (cx + 95, cy + 148)]
    draw.line(crack, fill=(255, 108, 42, 255), width=22)
    draw.line(crack, fill=(255, 224, 118, 255), width=7)
    crack2 = [(cx - 48, cy - 30), (cx + 88, cy - 92)]
    draw.line(crack2, fill=(248, 112, 48, 255), width=10)
    draw.line(crack2, fill=(255, 230, 140, 255), width=3)
    # Floating asteroid ring debris
    for i in range(42):
        ang = i * 0.16 + rng.uniform(-0.08, 0.08)
        rx = cx + math.cos(ang) * (r + rng.uniform(30, 155))
        ry = cy + math.sin(ang) * (r * 0.42 + rng.uniform(-22, 36))
        sz = rng.randint(4, 16)
        draw.polygon([(rx - sz, ry), (rx, ry - sz * 0.7), (rx + sz, ry + 2), (rx - 2, ry + sz * 0.6)], fill=(66, 48, 76, 255))

    img.convert("RGB").save(IMG_DIR / "space_planet.png")


# ---------------------------------------------------------------------------
# 3. Synthesized Audio (Pure Python Wave -> compact OGG via ffmpeg)
# ---------------------------------------------------------------------------
SR = 22050


def write_ogg(name: str, samples: list[float], bitrate: str = "48k") -> None:
    clamped = [max(-0.98, min(0.98, s)) for s in samples]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            raw = struct.pack(f"<{len(clamped)}h", *(int(s * 32767) for s in clamped))
            wf.writeframes(raw)
        ogg_path = AUDIO_DIR / f"{name}.ogg"
        if shutil.which("ffmpeg"):
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-b:a", bitrate, str(ogg_path)],
                check=True,
            )
        else:
            shutil.copy(wav_path, AUDIO_DIR / f"{name}.wav")
    finally:
        pathlib.Path(wav_path).unlink(missing_ok=True)


def gen_audio() -> None:
    rng = random.Random(101)

    def env(t: float, dur: float, atk: float = 0.01, rel: float = 0.15) -> float:
        if t < atk:
            return t / max(1e-5, atk)
        if t > dur - rel:
            return max(0.0, (dur - t) / max(1e-5, rel))
        return 1.0

    def lowpass(buf: list[float], alpha: float) -> list[float]:
        out = []
        y = 0.0
        for x in buf:
            y += alpha * (x - y)
            out.append(y)
        return out

    # Punch light
    buf = []
    dur = 0.16
    for i in range(int(SR * dur)):
        t = i / SR
        freq = 190 * math.exp(-t * 18) + 48
        body = math.sin(2 * math.pi * freq * t) * math.exp(-t * 16)
        snap = rng.uniform(-1, 1) * math.exp(-t * 40) * 0.65
        buf.append((body * 0.8 + snap) * env(t, dur, 0.003, 0.04))
    write_ogg("punch_light", buf)

    # Punch heavy
    buf = []
    dur = 0.32
    for i in range(int(SR * dur)):
        t = i / SR
        freq = 150 * math.exp(-t * 11) + 34
        body = math.sin(2 * math.pi * freq * t) * math.exp(-t * 8)
        sub = math.sin(2 * math.pi * 55 * t) * math.exp(-t * 6)
        cr = rng.uniform(-1, 1) * math.exp(-t * 22) * 0.7
        buf.append(math.tanh((body + sub * 0.7 + cr) * 1.4) * env(t, dur, 0.004, 0.08))
    write_ogg("punch_heavy", buf)

    # Hammer hit (metallic ring + thunder thump)
    buf = []
    dur = 0.36
    for i in range(int(SR * dur)):
        t = i / SR
        thump = math.sin(2 * math.pi * (170 * math.exp(-t * 12) + 42) * t) * math.exp(-t * 9)
        ring = (math.sin(2 * math.pi * 840 * t) + 0.6 * math.sin(2 * math.pi * 1310 * t)) * math.exp(-t * 14) * 0.35
        cr = rng.uniform(-1, 1) * math.exp(-t * 28) * 0.45
        buf.append(math.tanh((thump + ring + cr) * 1.3) * env(t, dur, 0.002, 0.08))
    write_ogg("hammer_hit", buf)

    # Thunder rumble
    dur = 1.6
    noise = [rng.uniform(-1, 1) for _ in range(int(SR * dur))]
    rumble = lowpass(noise, 0.05)
    crack = [n * math.exp(-(i / SR) * 9.0) * 1.2 for i, n in enumerate(noise)]
    buf = [math.tanh((rumble[i] * 3.2 * math.exp(-(i / SR) * 1.4) + crack[i] * 0.7)) * env(i / SR, dur, 0.005, 0.35) for i in range(len(noise))]
    write_ogg("thunder", buf)

    # Lightning zap
    dur = 0.42
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        zap = math.sin(2 * math.pi * (920 + 680 * math.sin(t * 95)) * t) * math.exp(-t * 10) * 0.35
        cr = rng.uniform(-1, 1) * math.exp(-t * 16) * 0.75
        buf.append(math.tanh((zap + cr) * 1.4) * env(t, dur, 0.002, 0.1))
    write_ogg("lightning", buf)

    # Explosion
    dur = 0.95
    noise = [rng.uniform(-1, 1) for _ in range(int(SR * dur))]
    lp = lowpass(noise, 0.09)
    buf = [math.tanh((lp[i] * 3.0 * math.exp(-(i / SR) * 2.4) + math.sin(2 * math.pi * (82 * math.exp(-(i / SR) * 5) + 26) * (i / SR)) * math.exp(-(i / SR) * 3.2)) * 1.2) * env(i / SR, dur, 0.004, 0.25) for i in range(len(noise))]
    write_ogg("explosion", buf)

    # Energy blast (cosmic beam)
    dur = 0.45
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        f = 520 * math.exp(-t * 3.8) + 110
        s = (math.sin(2 * math.pi * f * t) + 0.5 * math.sin(2 * math.pi * f * 1.5 * t)) * 0.6
        n = rng.uniform(-1, 1) * 0.25 * math.exp(-t * 6)
        buf.append((s + n) * env(t, dur, 0.01, 0.15))
    write_ogg("energy_blast", buf)

    # Energy charge
    dur = 0.7
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        f = 160 + 540 * (t / dur) ** 2
        s = (math.sin(2 * math.pi * f * t) + 0.4 * math.sin(2 * math.pi * f * 2.02 * t)) * 0.55
        buf.append(s * env(t, dur, 0.05, 0.1))
    write_ogg("energy_charge", buf)

    # Portal opening
    dur = 1.1
    noise = lowpass([rng.uniform(-1, 1) for _ in range(int(SR * dur))], 0.06)
    buf = []
    for i, n in enumerate(noise):
        t = i / SR
        swirl = math.sin(2 * math.pi * (110 + 180 * math.sin(t * 5.0)) * t) * 0.45
        buf.append((swirl + n * 1.8) * env(t, dur, 0.18, 0.25))
    write_ogg("portal", buf)

    # Footstep
    dur = 0.09
    noise = lowpass([rng.uniform(-1, 1) for _ in range(int(SR * dur))], 0.18)
    buf = [n * 1.5 * math.exp(-(i / SR) * 32) for i, n in enumerate(noise)]
    write_ogg("footstep", buf)

    # Ground slam
    dur = 0.55
    noise = lowpass([rng.uniform(-1, 1) for _ in range(int(SR * dur))], 0.08)
    buf = [math.tanh((noise[i] * 2.8 * math.exp(-(i / SR) * 4.5) + math.sin(2 * math.pi * (120 * math.exp(-(i / SR) * 9) + 28) * (i / SR)) * math.exp(-(i / SR) * 5)) * 1.3) for i in range(len(noise))]
    write_ogg("ground_slam", buf)

    # Whoosh
    dur = 0.22
    noise = lowpass([rng.uniform(-1, 1) for _ in range(int(SR * dur))], 0.15)
    buf = [n * 1.8 * math.sin(math.pi * (i / len(noise))) for i, n in enumerate(noise)]
    write_ogg("whoosh", buf)

    # Shield block
    dur = 0.2
    buf = [(math.sin(2 * math.pi * 420 * (i / SR)) * 0.5 + math.sin(2 * math.pi * 630 * (i / SR)) * 0.35) * math.exp(-(i / SR) * 16) for i in range(int(SR * dur))]
    write_ogg("shield_block", buf)

    # Perfect block (crystalline resonant chime)
    dur = 0.45
    buf = [(math.sin(2 * math.pi * 880 * (i / SR)) * 0.4 + math.sin(2 * math.pi * 1320 * (i / SR)) * 0.35 + math.sin(2 * math.pi * 1760 * (i / SR)) * 0.25) * math.exp(-(i / SR) * 6.5) for i in range(int(SR * dur))]
    write_ogg("perfect_block", buf)

    # Teleport
    dur = 0.28
    buf = [(math.sin(2 * math.pi * (280 + 960 * (i / SR / dur)) * (i / SR)) * 0.45 + rng.uniform(-1, 1) * 0.2) * math.exp(-(i / SR) * 9) for i in range(int(SR * dur))]
    write_ogg("teleport", buf)

    # Grapple
    dur = 0.26
    buf = [math.sin(2 * math.pi * (140 - 60 * (i / SR / dur)) * (i / SR)) * math.exp(-(i / SR) * 9) * 0.8 + rng.uniform(-1, 1) * math.exp(-(i / SR) * 18) * 0.3 for i in range(int(SR * dur))]
    write_ogg("grapple", buf)

    # Infinity Snap (crisp finger-snap click + sub cosmic wave)
    dur = 1.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        click = rng.uniform(-1, 1) * math.exp(-t * 95) * 1.4
        chime = math.sin(2 * math.pi * 1580 * t) * math.exp(-t * 48) * 0.5
        boom = math.sin(2 * math.pi * (95 * math.exp(-t * 2.5) + 28) * t) * math.exp(-t * 2.2) * 0.9 if t > 0.04 else 0.0
        buf.append(math.tanh((click + chime + boom) * 1.2) * env(t, dur, 0.001, 0.25))
    write_ogg("snap", buf)

    # KO Impact
    dur = 1.1
    noise = lowpass([rng.uniform(-1, 1) for _ in range(int(SR * dur))], 0.07)
    buf = [math.tanh((math.sin(2 * math.pi * (140 * math.exp(-(i / SR) * 3.5) + 32) * (i / SR)) * math.exp(-(i / SR) * 2.4) + noise[i] * 2.2 * math.exp(-(i / SR) * 3.0)) * 1.3) for i in range(len(noise))]
    write_ogg("ko_impact", buf)

    # Countdown beep
    dur = 0.22
    buf = [(math.sin(2 * math.pi * 520 * (i / SR)) * 0.5 + math.sin(2 * math.pi * 1040 * (i / SR)) * 0.2) * env(i / SR, dur, 0.005, 0.08) for i in range(int(SR * dur))]
    write_ogg("countdown_beep", buf)

    # Fight horn
    dur = 0.72
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        s = sum(math.sin(2 * math.pi * f * t) * a for f, a in [(196, 0.45), (293.66, 0.35), (392, 0.3), (587.33, 0.15)])
        buf.append(math.tanh(s * 1.3) * env(t, dur, 0.02, 0.28))
    write_ogg("fight_horn", buf)

    # Victory / defeat / UI click
    dur = 1.3
    notes = [(261.63, 0.0, 0.35), (329.63, 0.22, 0.35), (392.0, 0.44, 0.45), (523.25, 0.68, 0.62)]
    buf = [0.0] * int(SR * dur)
    for freq, start, nd in notes:
        s0 = int(start * SR)
        for j in range(int(nd * SR)):
            if s0 + j >= len(buf):
                break
            t = j / SR
            val = (math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 2 * t)) * 0.36
            buf[s0 + j] += val * env(t, nd, 0.02, 0.18)
    write_ogg("victory_fanfare", buf)

    dur = 0.9
    buf = [(math.sin(2 * math.pi * (220 - 90 * (i / SR / dur)) * (i / SR)) * 0.5 + math.sin(2 * math.pi * (164 - 60 * (i / SR / dur)) * (i / SR)) * 0.35) * env(i / SR, dur, 0.03, 0.3) for i in range(int(SR * dur))]
    write_ogg("defeat_sting", buf)

    dur = 0.08
    buf = [math.sin(2 * math.pi * 680 * (i / SR)) * math.exp(-(i / SR) * 38) * 0.5 for i in range(int(SR * dur))]
    write_ogg("ui_click", buf)

    # ---- Background Music Loops (compact, cinematic, seamlessly looping) ----
    # Intro: dark atmospheric cosmic drone
    dur = 8.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        fade = 0.8 + 0.2 * math.sin(2 * math.pi * t / dur)
        d1 = math.sin(2 * math.pi * 55.0 * t) * 0.38
        d2 = math.sin(2 * math.pi * 82.41 * t) * 0.26
        d3 = math.sin(2 * math.pi * 110.0 * t + math.sin(t * 1.4)) * 0.14
        shimmer = math.sin(2 * math.pi * (220.0 + 3.0 * math.sin(t * 2.1)) * t) * 0.08
        pulse = (0.65 + 0.35 * math.sin(2 * math.pi * 0.5 * t))
        buf.append((d1 + d2 + d3 + shimmer) * fade * pulse * 0.72)
    write_ogg("music_intro", buf, bitrate="40k")

    # Battle: intense driving orchestral-style pulse & brass progression (D minor -> Bb -> C -> A)
    dur = 8.0
    chords = [(73.42, 110.0, 146.83), (58.27, 87.31, 116.54), (65.41, 98.0, 130.81), (55.0, 82.41, 110.0)]
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        ci = int((t / dur) * 4) % 4
        f1, f2, f3 = chords[ci]
        # Driving war-drum beat (120 BPM = 2 beats/sec, plus 8th-note ostinato)
        beat = (t * 2.0) % 1.0
        eighth = (t * 4.0) % 1.0
        kick = math.sin(2 * math.pi * (95 * math.exp(-beat * 16) + 42) * beat) * math.exp(-beat * 9) * 0.48
        tom = math.sin(2 * math.pi * (140 * math.exp(-eighth * 18) + 60) * eighth) * math.exp(-eighth * 14) * 0.18
        brass = (math.sin(2 * math.pi * f1 * t) * 0.34 + math.sin(2 * math.pi * f2 * t) * 0.24 + math.sin(2 * math.pi * f3 * t) * 0.20) * (0.72 + 0.28 * math.sin(2 * math.pi * 4 * t))
        ost = math.sin(2 * math.pi * (f3 * 2.0) * t) * math.exp(-eighth * 10) * 0.14
        buf.append(math.tanh((kick + tom + brass * 0.72 + ost) * 1.15) * 0.68)
    write_ogg("music_battle", buf, bitrate="48k")

    # Ultimate: soaring dramatic escalation
    dur = 4.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        k = t / dur
        beat = (t * 3.0) % 1.0
        kick = math.sin(2 * math.pi * (110 * math.exp(-beat * 15) + 45) * beat) * math.exp(-beat * 8) * 0.5
        swell = sum(math.sin(2 * math.pi * f * t) * a for f, a in [(73.42, 0.32), (146.83, 0.26), (220.0, 0.22), (293.66, 0.18), (440.0 * (1 + 0.015 * math.sin(t * 16)), 0.14 * (0.4 + 0.6 * k))])
        buf.append(math.tanh((kick + swell * 0.68) * 1.25) * 0.72)
    write_ogg("music_ultimate", buf, bitrate="48k")

    # Victory: heroic triumphant chord loop
    dur = 6.0
    prog = [(130.81, 196.0, 261.63, 329.63), (146.83, 220.0, 293.66, 369.99), (164.81, 246.94, 329.63, 392.0)]
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        ci = int((t / dur) * 3) % 3
        lt = t % 2.0
        chord = prog[ci]
        s = sum(math.sin(2 * math.pi * f * t) * (0.28 if idx < 2 else 0.18) for idx, f in enumerate(chord))
        buf.append(s * (0.65 + 0.35 * math.exp(-lt * 1.6)) * 0.7)
    write_ogg("music_victory", buf, bitrate="40k")


def main() -> None:
    print("Generating Thor pixel-art sprites...")
    build_thor_frame("idle", "idle", 0).save(IMG_DIR / "thor_idle.png")
    build_thor_frame("walk0", "walk0", 1).save(IMG_DIR / "thor_walk_0.png")
    build_thor_frame("walk1", "walk1", 0).save(IMG_DIR / "thor_walk_1.png")
    build_thor_frame("walk2", "walk2", 2).save(IMG_DIR / "thor_walk_2.png")
    build_thor_frame("walk3", "walk3", 1).save(IMG_DIR / "thor_walk_3.png")
    build_thor_frame("jump", "jump", 3).save(IMG_DIR / "thor_jump.png")
    build_thor_frame("fall", "fall", 4).save(IMG_DIR / "thor_fall.png")
    build_mjolnir().save(IMG_DIR / "mjolnir.png")

    print("Generating HUD portraits...")
    build_portraits()

    print("Generating cosmic battlefield & space planet backdrops...")
    build_battlefield_bg()
    build_space_planet()

    print("Synthesizing OGG sound effects & music...")
    gen_audio()

    print("All assets generated successfully!")


if __name__ == "__main__":
    main()
