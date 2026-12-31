"""Generate legitimate, distinct pixel-art cosmetic assets for THOR VS THANOS.

Creates separate weapons, capes, armor plates/helmets, and gauntlets with distinct
silhouettes and crafted details (not simple color swaps) in assets/platformer/cosmetics/.
"""
from __future__ import annotations

import pathlib
from PIL import Image

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "platformer" / "cosmetics"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_grid(w: int = 35, h: int = 35) -> list[list[str]]:
    return [["." for _ in range(w)] for _ in range(h)]


def px(grid: list[list[str]], x: int, y: int, c: str) -> None:
    if 0 <= y < len(grid) and 0 <= x < len(grid[0]):
        grid[y][x] = c


def rect(grid: list[list[str]], x: int, y: int, w: int, h: int, c: str) -> None:
    for yy in range(y, y + h):
        for xx in range(x, x + w):
            px(grid, xx, yy, c)


def add_outline(grid: list[list[str]], out_char: str = "O") -> list[list[str]]:
    h, w = len(grid), len(grid[0])
    out = [r[:] for r in grid]
    for y in range(h):
        for x in range(w):
            if grid[y][x] == ".":
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h and grid[ny][nx] != ".":
                        out[y][x] = out_char
                        break
    return out


def render(grid: list[list[str]], palette: dict[str, tuple[int, int, int, int]], scale: int = 2) -> Image.Image:
    h, w = len(grid), len(grid[0])
    img = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            col = palette.get(ch)
            if not col or col[3] == 0:
                continue
            for dy in range(scale):
                for dx in range(scale):
                    img.putpixel((x * scale + dx, y * scale + dy), col)
    return img


PAL = {
    ".": (0, 0, 0, 0),
    "O": (14, 10, 24, 255),
    "W": (248, 252, 255, 255),
    "C": (102, 232, 255, 255),
    "c": (48, 152, 214, 255),
    "B": (122, 82, 46, 255),
    "b": (76, 48, 26, 255),
    "d": (54, 34, 20, 255),
    "S": (202, 214, 232, 255),
    "s": (138, 154, 178, 255),
    "U": (84, 96, 120, 255),
    "u": (46, 54, 72, 255),
    "K": (28, 32, 46, 255),
    "G": (248, 204, 72, 255),
    "g": (192, 138, 30, 255),
    "Y": (255, 242, 148, 255),
    "R": (204, 32, 52, 255),
    "r": (132, 18, 34, 255),
    "P": (212, 82, 248, 255),
    "p": (124, 36, 168, 255),
    "T": (58, 212, 242, 255),
    "E": (76, 238, 140, 255),
    "F": (255, 136, 48, 255),
    "X": (245, 58, 78, 255),
    "N": (196, 236, 255, 255),
    "n": (118, 168, 218, 255),
}


def build_stormbreaker() -> Image.Image:
    """Iconic giant Stormbreaker battle-axe (18x18 logical -> 36x36)."""
    g = make_grid(18, 18)
    # Curved Groot wood handle
    handle = [(8, 16), (8, 15), (9, 14), (9, 13), (9, 12), (8, 11), (8, 10), (9, 9), (9, 8), (9, 7), (8, 6), (8, 5)]
    for x, y in handle:
        px(g, x, y, "B")
        px(g, x + 1, y, "b")
    px(g, 8, 16, "d")
    px(g, 9, 13, "d")
    px(g, 9, 8, "d")
    # Center Uru collar with glowing lightning core
    rect(g, 7, 4, 4, 3, "U")
    rect(g, 8, 4, 2, 2, "C")
    # Right side: wide curved crescent axe blade
    rect(g, 11, 2, 2, 7, "S")
    rect(g, 13, 1, 2, 9, "S")
    rect(g, 15, 2, 1, 7, "W")
    px(g, 14, 1, "W")
    px(g, 14, 9, "W")
    rect(g, 11, 4, 2, 3, "s")
    px(g, 12, 5, "C")
    # Left side: hammer counterweight block
    rect(g, 4, 3, 3, 5, "U")
    rect(g, 3, 4, 1, 3, "S")
    rect(g, 4, 6, 3, 2, "u")
    px(g, 5, 4, "s")
    # Top vine wrap
    px(g, 9, 3, "b")
    px(g, 10, 3, "B")
    return render(add_outline(g), PAL, scale=2)


def build_rune_mjolnir() -> Image.Image:
    """Ornate Runic Mjölnir with gold bands & electric crack runes (18x18 -> 36x36)."""
    g = make_grid(18, 18)
    # Braided golden-leather handle
    for y in range(8, 15):
        px(g, 8, y, "B" if y % 2 == 0 else "b")
        px(g, 9, y, "G" if y % 3 == 0 else "b")
    # Winged golden pommel
    rect(g, 7, 15, 4, 2, "G")
    px(g, 8, 16, "Y")
    px(g, 9, 16, "Y")
    # Wide chamfered heavy hammer head
    rect(g, 3, 2, 12, 6, "U")
    rect(g, 4, 2, 10, 2, "S")
    rect(g, 3, 7, 12, 1, "u")
    # Golden trim bands wrapping the head
    rect(g, 4, 2, 1, 6, "G")
    rect(g, 13, 2, 1, 6, "G")
    rect(g, 7, 7, 4, 1, "G")
    # Glowing Norse rune lightning cracks across face
    for x, y in [(6, 4), (7, 5), (8, 4), (9, 3), (10, 4), (11, 5)]:
        px(g, x, y, "C")
    px(g, 8, 4, "W")
    px(g, 9, 3, "W")
    # Slight winged bevel tips
    px(g, 2, 4, "G")
    px(g, 15, 4, "G")
    return render(add_outline(g), PAL, scale=2)


def build_thor_cape_royal() -> Image.Image:
    """Wide flowing Royal Bifrost Cape with gold border (35x35 -> 70x70)."""
    g = make_grid(35, 35)
    for y in range(11, 33):
        t = (y - 11) / 21.0
        left_x = max(1, int(9 - t * 8))
        right_x = int(17 - t * 2)
        for x in range(left_x, right_x):
            col = "R"
            if x <= left_x + 1 or y >= 31:
                col = "G"
            elif (x + y) % 4 == 0:
                col = "r"
            elif x == right_x - 1:
                col = "g"
            px(g, x, y, col)
    # Gold clasp shoulder drape
    rect(g, 10, 12, 5, 2, "G")
    rect(g, 11, 12, 3, 1, "Y")
    return render(add_outline(g), PAL, scale=2)


def build_thor_cape_storm() -> Image.Image:
    """Tattered Storm-Torn Cloak with glowing cyan lightning trim & fur collar."""
    g = make_grid(35, 35)
    # Thick pale wolf-fur mantle across shoulders
    rect(g, 8, 12, 10, 3, "S")
    rect(g, 9, 11, 8, 2, "W")
    for y in range(14, 30):
        t = (y - 14) / 16.0
        left_x = max(2, int(9 - t * 6))
        right_x = int(15 - t * 1)
        for x in range(left_x, right_x):
            # Jagged torn bottom edge
            if y > 26 and (x % 3 == 0 and y > 27):
                continue
            col = "u" if (x + y) % 3 == 0 else "K"
            if x <= left_x + 1:
                col = "C" if y % 2 == 0 else "c"
            if y >= 26 and (x % 3 != 0):
                col = "C"
            px(g, x, y, col)
    return render(add_outline(g), PAL, scale=2)


def build_thor_armor_royal() -> Image.Image:
    """Winged Valkyrie Golden Helm + ornate gold pauldrons & radiant chest crest."""
    g = make_grid(35, 35)
    # Iconic winged golden helm crest on sides of head
    rect(g, 11, 4, 2, 4, "G")
    rect(g, 9, 2, 2, 3, "Y")
    px(g, 8, 1, "W")
    rect(g, 22, 4, 2, 4, "G")
    rect(g, 24, 2, 2, 3, "Y")
    px(g, 26, 1, "W")
    # Golden brow band
    rect(g, 13, 6, 9, 1, "G")
    px(g, 17, 5, "Y")
    # Raised golden shoulder pauldrons
    rect(g, 9, 13, 4, 3, "G")
    rect(g, 9, 13, 3, 1, "Y")
    rect(g, 21, 13, 4, 3, "G")
    rect(g, 22, 13, 3, 1, "Y")
    # Glowing radiant chest armor discs & gold trim
    for dx, dy in [(14, 16), (19, 16), (14, 19), (19, 19)]:
        rect(g, dx, dy, 2, 2, "Y")
        px(g, dx, dy, "W")
    rect(g, 16, 15, 3, 2, "G")
    rect(g, 15, 22, 5, 2, "G")
    px(g, 17, 22, "C")
    return render(add_outline(g), PAL, scale=2)


def build_thor_armor_rune() -> Image.Image:
    """Stormbreaker dark-iron rune battle plate + horned storm crown."""
    g = make_grid(35, 35)
    # Sharp horned storm crown
    rect(g, 11, 3, 2, 4, "K")
    px(g, 10, 2, "C")
    px(g, 9, 1, "W")
    rect(g, 22, 3, 2, 4, "K")
    px(g, 24, 2, "C")
    px(g, 25, 1, "W")
    # Heavy dark-iron angular pauldrons with cyan rune seams
    rect(g, 9, 13, 5, 4, "K")
    rect(g, 9, 13, 5, 1, "S")
    px(g, 11, 15, "C")
    rect(g, 21, 13, 5, 4, "K")
    rect(g, 21, 13, 5, 1, "S")
    px(g, 23, 15, "C")
    # Rune-etched obsidian chestplate
    rect(g, 13, 16, 9, 6, "K")
    rect(g, 17, 16, 1, 6, "C")
    px(g, 15, 17, "C")
    px(g, 19, 17, "C")
    px(g, 15, 20, "C")
    px(g, 19, 20, "C")
    rect(g, 16, 18, 3, 1, "W")
    # Heavy plated belt
    rect(g, 12, 22, 11, 2, "U")
    px(g, 17, 22, "C")
    return render(add_outline(g), PAL, scale=2)


def build_thanos_armor_obsidian() -> Image.Image:
    """Spiked Endgame Obsidian Warlord pauldrons & horned collar."""
    g = make_grid(35, 35)
    # Angular black-gold warlord shoulder plates
    rect(g, 8, 13, 5, 4, "K")
    rect(g, 8, 13, 5, 1, "G")
    px(g, 7, 12, "S")
    px(g, 8, 11, "G")
    rect(g, 22, 13, 5, 4, "K")
    rect(g, 22, 13, 5, 1, "G")
    px(g, 27, 12, "S")
    px(g, 26, 11, "G")
    # Double-strapped obsidian chestplate with crimson power line
    rect(g, 12, 16, 11, 6, "K")
    for i in range(6):
        px(g, 13 + i, 16 + i, "G")
        px(g, 21 - i, 16 + i, "G")
    rect(g, 16, 18, 3, 2, "P")
    # Warlord chin-strap / dark brow crown
    rect(g, 13, 4, 9, 2, "K")
    rect(g, 13, 5, 9, 1, "G")
    px(g, 17, 3, "G")
    return render(add_outline(g), PAL, scale=2)


def build_thanos_armor_sovereign() -> Image.Image:
    """Regal Eternal Sovereign high golden collar & cosmic gem crests."""
    g = make_grid(35, 35)
    # Tall regal fan-shaped golden collar framing the head
    for y in range(6, 14):
        spread = int((14 - y) * 0.45)
        px(g, 10 - spread, y, "G")
        px(g, 11 - spread, y, "Y" if y % 2 == 0 else "g")
        px(g, 24 + spread, y, "G")
        px(g, 23 + spread, y, "Y" if y % 2 == 0 else "g")
    # Crowned cosmic helmet crest
    rect(g, 12, 3, 11, 2, "G")
    rect(g, 16, 1, 3, 2, "Y")
    px(g, 17, 2, "P")
    # Ornate gem-studded shoulder arches
    rect(g, 8, 13, 5, 4, "G")
    px(g, 10, 14, "T")
    px(g, 9, 15, "P")
    rect(g, 22, 13, 5, 4, "G")
    px(g, 24, 14, "X")
    px(g, 25, 15, "E")
    # Sovereign golden breastplate emblem
    rect(g, 13, 16, 9, 5, "g")
    rect(g, 14, 16, 7, 4, "G")
    rect(g, 16, 17, 3, 2, "Y")
    px(g, 17, 17, "P")
    return render(add_outline(g), PAL, scale=2)


def build_gauntlet(style: str) -> Image.Image:
    """Crafted 20x20 -> 40x40 Infinity Gauntlet variants with glowing stone sockets."""
    g = make_grid(20, 20)
    if style == "classic":
        body, hi, sh = "G", "Y", "g"
    elif style == "uru":
        body, hi, sh = "U", "S", "K"
    else:  # celestial prism
        body, hi, sh = "N", "W", "n"

    # Forearm cuff
    rect(g, 5, 12, 10, 6, body)
    rect(g, 6, 13, 2, 4, hi)
    rect(g, 12, 12, 3, 6, sh)
    # Fist / knuckles
    rect(g, 4, 5, 12, 8, body)
    rect(g, 5, 4, 10, 2, hi)
    rect(g, 13, 5, 3, 8, sh)
    # Distinctive silhouette extras per gauntlet!
    if style == "uru":
        # Heavy spiked war knuckles & riveted cuff
        for sx in (5, 8, 11, 14):
            px(g, sx, 3, "S")
            px(g, sx, 2, "W")
        rect(g, 4, 16, 12, 2, "K")
    elif style == "celestial":
        # Floating crystalline prism fins
        px(g, 2, 6, "T")
        px(g, 1, 5, "W")
        px(g, 17, 6, "P")
        px(g, 18, 5, "W")
        rect(g, 6, 17, 8, 2, "T")

    # All 6 Infinity Stones glowing brightly!
    stones = [(6, 6, "P"), (9, 6, "T"), (12, 6, "X"), (14, 7, "F"), (6, 9, "E"), (9, 9, "Y")]
    for sx, sy, col in stones:
        px(g, sx, sy, col)
        px(g, sx + 1, sy, col)
    return render(add_outline(g), PAL, scale=2)


def main() -> None:
    assets = {
        "thor_weapon_stormbreaker.png": build_stormbreaker(),
        "thor_weapon_rune_mjolnir.png": build_rune_mjolnir(),
        "thor_cape_royal.png": build_thor_cape_royal(),
        "thor_cape_storm.png": build_thor_cape_storm(),
        "thor_armor_royal.png": build_thor_armor_royal(),
        "thor_armor_rune.png": build_thor_armor_rune(),
        "thanos_armor_obsidian.png": build_thanos_armor_obsidian(),
        "thanos_armor_sovereign.png": build_thanos_armor_sovereign(),
        "thanos_gauntlet_classic.png": build_gauntlet("classic"),
        "thanos_gauntlet_uru.png": build_gauntlet("uru"),
        "thanos_gauntlet_celestial.png": build_gauntlet("celestial"),
    }
    for name, img in assets.items():
        path = OUT_DIR / name
        img.save(path)
        print(f"Generated {path.name} ({img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    main()
