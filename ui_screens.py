"""AAA Console-Quality UI/UX for THOR VS THANOS.

Includes:
- Cinematic Loading Screen & Title Reveal
- Full-Screen Animated Character Showcase Main Menu (Thor left, Thanos right)
- Metallic typography with glow & micro-scratches
- Character Select with P1/P2 badges & energy selection bursts
- Game Modes selector (only real working modes)
- How To Play keycap guide, full Settings panel, Combat HUD & Victory Stats
"""
from __future__ import annotations

import math
import random
import pygame
from engine_fx import INFINITY_COLORS
from fighters import Fighter
from progression import (
    ABILITY_UNLOCKS,
    ACHIEVEMENTS,
    CHALLENGES,
    COSMETIC_CATEGORIES,
    COSMETICS,
    LEVEL_REWARDS,
    MAX_LEVEL,
    MatchRewardReport,
    ProgressionManager,
    get_cosmetic,
    get_rank,
    xp_for_next_level,
)


class Button:
    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        accent: tuple[int, int, int] = (182, 92, 255),
        action: str = "",
        primary: bool = False,
    ) -> None:
        self.rect = rect
        self.label = label
        self.accent = accent
        self.action = action
        self.primary = primary
        self.hovered = False
        self.hover_amt = 0.0
        self.press_pulse = 0.0

    def update_hover(self, mouse_pos: tuple[int, int], dt: float) -> bool:
        """Returns True only on the frame the pointer enters the button (for crisp hover SFX)."""
        was = self.hovered
        self.hovered = self.rect.collidepoint(mouse_pos)
        target = 1.0 if self.hovered else 0.0
        self.hover_amt += (target - self.hover_amt) * min(1.0, dt * 14.0)
        self.press_pulse = max(0.0, self.press_pulse - dt * 5.0)
        return self.hovered and not was

    def trigger_press(self) -> None:
        self.press_pulse = 1.0

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, elapsed: float = 0.0, selected: bool = False) -> None:
        active = self.hovered or selected
        scale = 1.0 + self.hover_amt * 0.045 - self.press_pulse * 0.04
        rw = max(24, int(self.rect.w * scale))
        rh = max(20, int(self.rect.h * scale))
        draw_rect = pygame.Rect(0, 0, rw, rh)
        draw_rect.center = self.rect.center

        # Soft outer energy halo
        if active or self.primary:
            halo_pad = 10
            halo = pygame.Surface((rw + halo_pad * 2, rh + halo_pad * 2), pygame.SRCALPHA)
            pulse = 0.72 + 0.28 * math.sin(elapsed * 5.0)
            a = int((115 if active else 62) * pulse)
            pygame.draw.rect(halo, (*self.accent, a), halo.get_rect(), border_radius=14)
            surface.blit(halo, (draw_rect.x - halo_pad, draw_rect.y - halo_pad))

        panel = pygame.Surface((rw, rh), pygame.SRCALPHA)
        if self.primary:
            fill = (44, 24, 72, 240) if active else (28, 16, 52, 224)
        else:
            fill = (32, 24, 54, 232) if active else (14, 12, 26, 200)
        pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=10)

        # Diagonal metallic sheen sweep when hovered
        if active:
            sweep_x = int(((elapsed * 180.0) % (rw + 100)) - 50)
            pygame.draw.polygon(
                panel,
                (255, 255, 255, 32),
                [(sweep_x, 0), (sweep_x + 34, 0), (sweep_x + 8, rh), (sweep_x - 26, rh)],
            )

        # Crisp metallic border & chamfer highlights
        border_col = (*self.accent, 255) if active else (148, 134, 186, 175)
        pygame.draw.rect(panel, border_col, panel.get_rect(), width=3 if active else 2, border_radius=10)
        pygame.draw.line(panel, (255, 255, 255, 110 if active else 55), (14, 2), (rw - 14, 2), 1)
        pygame.draw.line(panel, (*self.accent, 90), (14, rh - 3), (rw - 14, rh - 3), 1)
        surface.blit(panel, draw_rect.topleft)

        col = (255, 252, 242) if (active or self.primary) else (216, 210, 236)
        sh = font.render(self.label, True, (10, 6, 18))
        fg = font.render(self.label, True, col)
        surface.blit(sh, sh.get_rect(center=(draw_rect.centerx + 2, draw_rect.centery + 2)))
        surface.blit(fg, fg.get_rect(center=draw_rect.center))


class UIManager:
    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = width
        self.height = height
        self.f_mega = pygame.font.Font(None, 118)
        self.f_hero = pygame.font.Font(None, 86)
        self.f_title = pygame.font.Font(None, 56)
        self.f_big = pygame.font.Font(None, 42)
        self.f_med = pygame.font.Font(None, 30)
        self.f_sm = pygame.font.Font(None, 24)
        self.f_xs = pygame.font.Font(None, 20)
        self._rng = random.Random(88)
        self._title_cache: dict[tuple, pygame.Surface] = {}

    def draw_text_shadow(
        self,
        surf: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        center: tuple[int, int],
    ) -> None:
        sh = font.render(text, True, (8, 4, 16))
        fg = font.render(text, True, color)
        surf.blit(sh, sh.get_rect(center=(center[0] + 3, center[1] + 4)))
        surf.blit(fg, fg.get_rect(center=center))

    def draw_metallic_title(
        self,
        surf: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        top_col: tuple[int, int, int],
        bot_col: tuple[int, int, int],
        glow_col: tuple[int, int, int],
        center: tuple[int, int],
        scale: float = 1.0,
    ) -> None:
        """Cached metallic beveled 3D typography with subtle scratch sheen and outer glow."""
        key = (text, id(font), top_col, bot_col, glow_col)
        base = self._title_cache.get(key)
        if base is None:
            mask = font.render(text, True, (255, 255, 255))
            w, h = mask.get_size()
            pad = 16
            canvas = pygame.Surface((w + pad * 2, h + pad * 2), pygame.SRCALPHA)
            # Outer soft glow
            glow = font.render(text, True, glow_col)
            glow.set_alpha(90)
            for ox, oy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)):
                canvas.blit(glow, (pad + ox, pad + oy))
            # 3D dark extrusion depth
            depth = font.render(text, True, (14, 8, 28))
            for d in range(5, 0, -1):
                canvas.blit(depth, (pad + d, pad + d))
            # Metallic vertical gradient face
            grad = pygame.Surface((w, h), pygame.SRCALPHA)
            for y in range(h):
                t = y / max(1, h - 1)
                if 0.42 <= t <= 0.52:
                    # Bright metallic horizon gleam band
                    c = (
                        min(255, int(top_col[0] * 0.6 + 102)),
                        min(255, int(top_col[1] * 0.6 + 102)),
                        min(255, int(top_col[2] * 0.6 + 102)),
                        255,
                    )
                else:
                    c = (
                        int(top_col[0] + (bot_col[0] - top_col[0]) * t),
                        int(top_col[1] + (bot_col[1] - top_col[1]) * t),
                        int(top_col[2] + (bot_col[2] - top_col[2]) * t),
                        255,
                    )
                pygame.draw.line(grad, c, (0, y), (w, y))
            # Subtle diagonal micro-scratches across metal face
            sr = random.Random(hash(text) & 0xFFFF)
            for _ in range(18):
                sx = sr.randint(0, w)
                sy = sr.randint(0, h)
                pygame.draw.line(grad, (255, 255, 255, 55), (sx, sy), (sx + sr.randint(8, 28), sy - sr.randint(2, 8)), 1)
            grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            canvas.blit(grad, (pad, pad))
            base = canvas
            self._title_cache[key] = base

        if abs(scale - 1.0) > 0.01:
            sw = max(8, int(base.get_width() * scale))
            sh = max(8, int(base.get_height() * scale))
            img = pygame.transform.smoothscale(base, (sw, sh))
        else:
            img = base
        surf.blit(img, img.get_rect(center=center))

    def draw_letterbox(self, surf: pygame.Surface, height: int = 72) -> None:
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, self.width, height))
        pygame.draw.rect(surf, (0, 0, 0), (0, self.height - height, self.width, height))

    def build_menu_buttons(self) -> list[Button]:
        cx = self.width // 2
        return [
            Button(pygame.Rect(cx - 170, 274, 340, 54), "PLAY NOW", (253, 224, 71), "play", primary=True),
            Button(pygame.Rect(cx - 155, 338, 310, 42), "CHARACTER SELECT", (96, 224, 255), "char_select"),
            Button(pygame.Rect(cx - 155, 388, 310, 42), "GAME MODES", (217, 70, 239), "modes"),
            Button(pygame.Rect(cx - 155, 438, 310, 42), "HOW TO PLAY", (168, 139, 250), "controls"),
            Button(pygame.Rect(cx - 155, 488, 310, 42), "SETTINGS", (148, 163, 184), "settings"),
            # Dedicated Progression Quick-Action Buttons
            Button(pygame.Rect(cx - 280, 558, 270, 38), "VIEW PROGRESSION", (96, 224, 255), "prog_profile"),
            Button(pygame.Rect(cx + 10, 558, 270, 38), "UNLOCKED ABILITIES", (112, 238, 255), "prog_abilities"),
            Button(pygame.Rect(cx - 280, 606, 270, 38), "ACHIEVEMENTS", (253, 224, 71), "prog_achievements"),
            Button(pygame.Rect(cx + 10, 606, 270, 38), "CUSTOMIZATION", (217, 70, 239), "prog_customize"),
        ]

    def draw_rank_emblem(self, surf: pygame.Surface, rank, center: tuple[int, int], size: int = 12, elapsed: float = 0.0) -> None:
        """Draw a unique procedural vector shape for each progression rank."""
        cx, cy = center
        col = rank.color
        bcol = rank.border_color
        sh = rank.badge_shape
        if sh == "chevron":
            pts = [(cx - size, cy - size // 3), (cx, cy + size // 2), (cx + size, cy - size // 3)]
            pygame.draw.lines(surf, col, False, pts, 3)
        elif sh == "shield":
            pts = [(cx - size + 2, cy - size + 2), (cx + size - 2, cy - size + 2), (cx + size - 2, cy + 1), (cx, cy + size), (cx - size + 2, cy + 1)]
            pygame.draw.polygon(surf, col, pts, width=2)
        elif sh == "diamond":
            pts = [(cx, cy - size), (cx + size, cy), (cx, cy + size), (cx - size, cy)]
            pygame.draw.polygon(surf, col, pts, width=2)
            pygame.draw.circle(surf, bcol, (cx, cy), max(2, size // 3))
        elif sh == "star":
            pts = []
            for i in range(10):
                ang = -math.pi / 2 + i * (math.pi / 5)
                r = size if i % 2 == 0 else size * 0.45
                pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, bcol, pts, width=1)
        elif sh == "crown":
            pts = [(cx - size, cy + size * 0.6), (cx - size, cy - size * 0.5), (cx - size * 0.4, cy + 1), (cx, cy - size * 0.8), (cx + size * 0.4, cy + 1), (cx + size, cy - size * 0.5), (cx + size, cy + size * 0.6)]
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, bcol, pts, width=1)
        elif sh == "wings":
            pygame.draw.polygon(surf, col, [(cx, cy + size * 0.5), (cx - size * 1.1, cy - size * 0.4), (cx - size * 0.35, cy - size * 0.1)])
            pygame.draw.polygon(surf, col, [(cx, cy + size * 0.5), (cx + size * 1.1, cy - size * 0.4), (cx + size * 0.35, cy - size * 0.1)])
            pygame.draw.circle(surf, bcol, (cx, cy), max(3, size // 2))
        else:  # cosmic prism
            for k in range(2):
                rot = elapsed * 2.2 + k * (math.pi / 4)
                pts = [(cx + math.cos(rot + i * math.pi / 2) * size, cy + math.sin(rot + i * math.pi / 2) * size) for i in range(4)]
                pygame.draw.polygon(surf, col if k == 0 else bcol, pts, width=2)
            pygame.draw.circle(surf, (255, 255, 255), (cx, cy), max(2, size // 3))

    def draw_achievement_icon(self, surf: pygame.Surface, icon: str, center: tuple[int, int], color: tuple[int, int, int], unlocked: bool = True) -> None:
        """Crisp unique vector icon per achievement."""
        cx, cy = center
        c = color if unlocked else (104, 96, 130)
        if icon == "sword":
            pygame.draw.line(surf, c, (cx - 10, cy + 10), (cx + 10, cy - 10), 3)
            pygame.draw.line(surf, c, (cx - 6, cy - 2), (cx + 2, cy + 6), 3)
        elif icon == "combo":
            for i in range(3):
                pygame.draw.circle(surf, c, (cx - 7 + i * 7, cy + (4 - i * 4)), 4, width=2 if i < 2 else 0)
        elif icon == "shield":
            pts = [(cx - 10, cy - 10), (cx + 10, cy - 10), (cx + 9, cy + 2), (cx, cy + 12), (cx - 9, cy + 2)]
            pygame.draw.polygon(surf, c, pts, width=2)
        elif icon == "lightning":
            pts = [(cx + 2, cy - 12), (cx - 6, cy + 1), (cx + 1, cy + 1), (cx - 3, cy + 12), (cx + 7, cy - 2), (cx, cy - 2)]
            pygame.draw.polygon(surf, c, pts)
        elif icon == "gauntlet":
            pygame.draw.rect(surf, c, (cx - 7, cy - 6, 14, 15), border_radius=4)
            for i in range(3):
                pygame.draw.circle(surf, INFINITY_COLORS[i] if unlocked else (80, 74, 98), (cx - 4 + i * 4, cy - 1), 2)
        elif icon == "crown":
            pts = [(cx - 10, cy + 7), (cx - 10, cy - 5), (cx - 4, cy + 1), (cx, cy - 8), (cx + 4, cy + 1), (cx + 10, cy - 5), (cx + 10, cy + 7)]
            pygame.draw.polygon(surf, c, pts)
        elif icon == "star":
            pts = [(cx + math.cos(-math.pi / 2 + i * math.pi / 5) * (11 if i % 2 == 0 else 5), cy + math.sin(-math.pi / 2 + i * math.pi / 5) * (11 if i % 2 == 0 else 5)) for i in range(10)]
            pygame.draw.polygon(surf, c, pts)
        elif icon == "cosmos":
            pygame.draw.circle(surf, c, (cx, cy), 10, width=2)
            pygame.draw.ellipse(surf, c, (cx - 14, cy - 5, 28, 10), width=2)
            pygame.draw.circle(surf, (255, 255, 240) if unlocked else c, (cx, cy), 3)
        elif icon == "block":
            pygame.draw.arc(surf, c, (cx - 10, cy - 10, 20, 20), -1.1, 1.1, 4)
            pygame.draw.line(surf, c, (cx - 4, cy), (cx + 4, cy), 2)
        elif icon == "ult":
            pygame.draw.circle(surf, c, (cx, cy), 9, width=2)
            for i in range(4):
                ang = i * math.pi / 2
                pygame.draw.line(surf, c, (cx + math.cos(ang) * 4, cy + math.sin(ang) * 4), (cx + math.cos(ang) * 12, cy + math.sin(ang) * 12), 2)
        elif icon == "medal":
            pygame.draw.polygon(surf, c, [(cx - 6, cy - 11), (cx, cy - 2), (cx + 6, cy - 11)])
            pygame.draw.circle(surf, c, (cx, cy + 4), 7, width=2)
        else:  # trophy
            pygame.draw.rect(surf, c, (cx - 7, cy - 9, 14, 10), border_radius=3)
            pygame.draw.line(surf, c, (cx, cy + 1), (cx, cy + 8), 3)
            pygame.draw.line(surf, c, (cx - 6, cy + 9), (cx + 6, cy + 9), 3)

    def draw_rank_badge(self, surf: pygame.Surface, level: int, center: tuple[int, int], elapsed: float = 0.0, wide: bool = False) -> None:
        """Render unique rank badge, emblem & animated border effect for character level (1-30)."""
        rank = get_rank(level)
        bw = 166 if wide else 148
        badge = pygame.Rect(0, 0, bw, 28)
        badge.center = center
        pygame.draw.rect(surf, rank.badge_bg, badge, border_radius=14)
        # Rank-specific animated border effects!
        if rank.border_effect in ("glow", "pulse", "radiant", "mythic", "prism"):
            pulse = 0.55 + 0.45 * math.sin(elapsed * (6.0 if rank.border_effect == "prism" else 4.0))
            halo = pygame.Surface((bw + 10, 38), pygame.SRCALPHA)
            hcol = INFINITY_COLORS[int(elapsed * 5) % 6] if rank.border_effect == "prism" else rank.border_color
            pygame.draw.rect(halo, (*hcol, int(90 * pulse)), halo.get_rect(), border_radius=18)
            surf.blit(halo, (badge.x - 5, badge.y - 5))
        pygame.draw.rect(surf, rank.border_color, badge, width=2, border_radius=14)
        if rank.border_effect in ("radiant", "mythic", "prism"):
            pygame.draw.rect(surf, rank.color, badge.inflate(-4, -4), width=1, border_radius=12)
        self.draw_rank_emblem(surf, rank, (badge.x + 16, badge.centery), size=8, elapsed=elapsed)
        txt = self.f_xs.render(f"LV {level} • {rank.name.upper()}", True, rank.color)
        surf.blit(txt, txt.get_rect(center=(badge.centerx + 10, badge.centery)))

    # -----------------------------------------------------------------------
    # 1. CINEMATIC LOADING SCREEN
    # -----------------------------------------------------------------------
    def draw_loading_screen(self, surf: pygame.Surface, space_bg: pygame.Surface, progress: float, message: str, elapsed: float) -> None:
        surf.fill((4, 2, 10))
        # Slowly drifting cosmic galaxy fading in from black
        alpha = min(210, int(progress * 260))
        zoom = 1.06 + 0.04 * math.sin(elapsed * 0.4)
        bw, bh = int(self.width * zoom), int(self.height * zoom)
        sp = pygame.transform.smoothscale(space_bg, (bw, bh))
        sp.set_alpha(alpha)
        surf.blit(sp, (-(bw - self.width) // 2, -(bh - self.height) // 2))

        # Drifting cosmic stars
        for i in range(42):
            sx = int((i * 113 + elapsed * (12 + i % 6 * 5)) % self.width)
            sy = int((i * 71 - elapsed * (8 + i % 5 * 4)) % self.height)
            col = (124, 232, 255) if i % 3 == 0 else ((226, 132, 255) if i % 3 == 1 else (255, 250, 232))
            pygame.draw.circle(surf, col, (sx, sy), 1 + (i % 2))

        # Slowly revealed logo
        cx, cy = self.width // 2, self.height // 2 - 48
        self.draw_metallic_title(surf, "THOR", self.f_mega, (255, 255, 255), (56, 189, 248), (56, 189, 248), (cx - 190, cy), scale=0.9 + 0.1 * progress)
        self.draw_metallic_title(surf, "VS", self.f_title, (255, 246, 182), (214, 152, 28), (253, 224, 71), (cx, cy + 4))
        self.draw_metallic_title(surf, "THANOS", self.f_mega, (255, 226, 255), (146, 52, 234), (217, 70, 239), (cx + 210, cy), scale=0.9 + 0.1 * progress)

        # Animated orbital energy loading ring
        rcx, rcy = self.width // 2, self.height // 2 + 86
        r_surf = pygame.Surface((88, 88), pygame.SRCALPHA)
        pygame.draw.circle(r_surf, (255, 255, 255, 30), (44, 44), 32, width=4)
        a0 = elapsed * 4.8
        pygame.draw.arc(r_surf, (96, 224, 255, 245), (12, 12, 64, 64), a0, a0 + 1.9, 5)
        pygame.draw.arc(r_surf, (217, 70, 239, 245), (12, 12, 64, 64), a0 + 3.14, a0 + 5.0, 5)
        surf.blit(r_surf, r_surf.get_rect(center=(rcx, rcy)))
        # Infinity stone dot orbiting ring
        dot_col = INFINITY_COLORS[int(elapsed * 4) % 6]
        pygame.draw.circle(surf, dot_col, (int(rcx + math.cos(a0) * 32), int(rcy - math.sin(a0) * 32)), 5)

        # Sleek energy progress bar
        bar = pygame.Rect(self.width // 2 - 240, self.height // 2 + 158, 480, 10)
        pygame.draw.rect(surf, (22, 16, 40), bar, border_radius=5)
        fw = int((bar.w - 2) * max(0.0, min(1.0, progress)))
        if fw > 0:
            fill_s = pygame.Surface((fw, bar.h - 2), pygame.SRCALPHA)
            for x in range(fw):
                t = x / max(1, bar.w)
                col = (
                    int(56 + (217 - 56) * t),
                    int(189 + (70 - 189) * t),
                    int(248 + (239 - 248) * t),
                )
                pygame.draw.line(fill_s, col, (x, 0), (x, bar.h - 2))
            surf.blit(fill_s, (bar.x + 1, bar.y + 1))
        pygame.draw.rect(surf, (190, 168, 242), bar, width=1, border_radius=5)

        self.draw_text_shadow(surf, message, self.f_sm, (255, 228, 112), (self.width // 2, self.height // 2 + 194))

    # -----------------------------------------------------------------------
    # 2. GAME TITLE REVEAL
    # -----------------------------------------------------------------------
    def draw_title_reveal(self, surf: pygame.Surface, bg: pygame.Surface, progress: float, elapsed: float) -> None:
        zoom = 1.18 - 0.14 * min(1.0, progress * 1.1)
        bw, bh = int(self.width * zoom), int(self.height * zoom)
        bgs = pygame.transform.smoothscale(bg, (bw, bh))
        surf.blit(bgs, (-(bw - self.width) // 2, -(bh - self.height) // 2))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((6, 4, 16, 155))
        surf.blit(ov, (0, 0))

        # Slam-in scale curves
        t_in = min(1.0, progress / 0.35)
        sc = 1.55 - 0.55 * (1.0 - (1.0 - t_in) ** 3)
        cx, cy = self.width // 2, self.height // 2 - 20

        # Lightning flashes around THOR (left)
        if elapsed % 0.45 < 0.12 or progress > 0.7:
            pts = [(cx - 330, cy - 110), (cx - 260, cy - 30), (cx - 295, cy + 8), (cx - 210, cy + 95)]
            pygame.draw.lines(surf, (96, 224, 255), False, pts, 7)
            pygame.draw.lines(surf, (238, 252, 255), False, pts, 2)
        # Purple energy rings around THANOS (right)
        pr = int(60 + (progress * 90) % 75)
        p_ring = pygame.Surface((pr * 2 + 8, pr * 2 + 8), pygame.SRCALPHA)
        pygame.draw.ellipse(p_ring, (217, 70, 239, 130), (4, 4, pr * 2, pr * 2), width=4)
        surf.blit(p_ring, p_ring.get_rect(center=(cx + 225, cy)))

        self.draw_metallic_title(surf, "THOR", self.f_mega, (255, 255, 255), (56, 189, 248), (56, 189, 248), (cx - 220, cy), scale=sc)
        if progress > 0.25:
            self.draw_metallic_title(surf, "VS", self.f_hero, (255, 248, 190), (208, 142, 24), (253, 224, 71), (cx, cy + 8), scale=max(0.8, sc * 0.95))
        if progress > 0.4:
            self.draw_metallic_title(surf, "THANOS", self.f_mega, (255, 228, 255), (146, 48, 232), (217, 70, 239), (cx + 235, cy), scale=sc)
        if progress > 0.62:
            self.draw_text_shadow(surf, "THE FATE OF THE UNIVERSE IS IN YOUR HANDS", self.f_med, (240, 234, 255), (cx, cy + 96))

        self.draw_letterbox(surf, 64)
        skip = self.f_xs.render("PRESS ANY KEY / CLICK TO CONTINUE", True, (186, 178, 212))
        surf.blit(skip, skip.get_rect(center=(cx, self.height - 28)))

    # -----------------------------------------------------------------------
    # 3. FULL-SCREEN CHARACTER SHOWCASE MAIN MENU
    # -----------------------------------------------------------------------
    def draw_main_menu(
        self,
        surf: pygame.Surface,
        battlefield_bg: pygame.Surface,
        thor_sprite: pygame.Surface,
        thanos_sprite: pygame.Surface,
        mjolnir_sprite: pygame.Surface | None,
        buttons: list[Button],
        elapsed: float,
        mode_label: str,
        mouse_pos: tuple[int, int] = (640, 360),
        reduced_vfx: bool = False,
        progression: ProgressionManager | None = None,
    ) -> None:
        # Layered parallax battlefield background reacting subtly to mouse
        px_off = ((mouse_pos[0] - self.width * 0.5) / self.width) * (-26.0 if not reduced_vfx else 0.0)
        py_off = ((mouse_pos[1] - self.height * 0.5) / self.height) * (-14.0 if not reduced_vfx else 0.0)
        zoom = 1.07
        bw, bh = int(self.width * zoom), int(self.height * zoom)
        bg_s = pygame.transform.smoothscale(battlefield_bg, (bw, bh))
        surf.blit(bg_s, (int(-(bw - self.width) * 0.5 + px_off), int(-(bh - self.height) * 0.5 + py_off)))

        # Dramatic split lighting wash: Thor cyan left, Thanos violet right
        wash = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        pygame.draw.circle(wash, (46, 168, 245, 58), (210, 380), 340)
        pygame.draw.circle(wash, (186, 62, 248, 62), (self.width - 210, 380), 340)
        pygame.draw.rect(wash, (6, 4, 16, 108), wash.get_rect())
        surf.blit(wash, (0, 0))

        # ---- LEFT SHOWCASE: THOR ----
        th_bob = int(math.sin(elapsed * 2.1) * (2 if reduced_vfx else 9))
        tx, ty = 205, 496 + th_bob
        thor_big = pygame.transform.scale(thor_sprite, (232, 232))
        # Contact shadow
        sh = pygame.Surface((190, 36), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (8, 4, 20, 175), sh.get_rect())
        surf.blit(sh, sh.get_rect(center=(tx, 512)))
        # Blue-white aura + lightning crackle
        aura_t = pygame.Surface((290, 290), pygame.SRCALPHA)
        pygame.draw.circle(aura_t, (64, 212, 255, 48), (145, 145), 130)
        surf.blit(aura_t, aura_t.get_rect(center=(tx, ty - 110)))
        surf.blit(thor_big, thor_big.get_rect(midbottom=(tx, ty)))
        if mjolnir_sprite is not None:
            mj = pygame.transform.scale(mjolnir_sprite, (86, 86))
            mj_rot = pygame.transform.rotate(mj, -18 + math.sin(elapsed * 3.0) * 6)
            surf.blit(mj_rot, mj_rot.get_rect(center=(tx + 88, ty - 110)))
        if not reduced_vfx and int(elapsed * 8) % 3 == 0:
            lpts = [(tx - 54, ty - 230), (tx - 20, ty - 175), (tx - 44, ty - 128), (tx + 12, ty - 68)]
            pygame.draw.lines(surf, (96, 224, 255), False, lpts, 5)
            pygame.draw.lines(surf, (240, 252, 255), False, lpts, 2)
        self.draw_metallic_title(surf, "THOR", self.f_big, (255, 255, 255), (96, 224, 255), (56, 189, 248), (tx, 520))
        if progression is not None:
            self._draw_menu_prog_card(surf, progression.get("thor"), pygame.Rect(42, 548, 326, 128), (56, 189, 248), elapsed)
        else:
            p1_hint = self.f_xs.render("GOD OF THUNDER", True, (172, 238, 255))
            surf.blit(p1_hint, p1_hint.get_rect(center=(tx, 552)))

        # ---- RIGHT SHOWCASE: THANOS ----
        tn_bob = int(math.sin(elapsed * 1.85 + 1.4) * (2 if reduced_vfx else 8))
        nx, ny = self.width - 205, 496 + tn_bob
        thanos_big = pygame.transform.scale(pygame.transform.flip(thanos_sprite, True, False), (236, 236))
        surf.blit(sh, sh.get_rect(center=(nx, 512)))
        aura_n = pygame.Surface((300, 300), pygame.SRCALPHA)
        pygame.draw.circle(aura_n, (206, 72, 255, 54), (150, 150), 136)
        surf.blit(aura_n, aura_n.get_rect(center=(nx, ny - 115)))
        surf.blit(thanos_big, thanos_big.get_rect(midbottom=(nx, ny)))
        # Orbiting 6 Infinity Stones around Thanos
        if not reduced_vfx:
            for i, sc in enumerate(INFINITY_COLORS):
                ang = elapsed * 2.1 + i * (6.283 / 6.0)
                sx = nx + math.cos(ang) * 108
                sy = ny - 122 + math.sin(ang) * 52
                pygame.draw.circle(surf, sc, (int(sx), int(sy)), 7)
                pygame.draw.circle(surf, (255, 255, 242), (int(sx), int(sy)), 3)
        self.draw_metallic_title(surf, "THANOS", self.f_big, (255, 224, 255), (168, 62, 245), (217, 70, 239), (nx, 520))
        if progression is not None:
            self._draw_menu_prog_card(surf, progression.get("thanos"), pygame.Rect(self.width - 368, 548, 326, 128), (217, 70, 239), elapsed)
        else:
            p2_hint = self.f_xs.render("THE MAD TITAN", True, (232, 178, 255))
            surf.blit(p2_hint, p2_hint.get_rect(center=(nx, 552)))

        # Center ambient energy particles
        if not reduced_vfx:
            for i in range(26):
                ex = (i * 89 + elapsed * (22 + i % 6 * 5)) % self.width
                ey = (i * 61 - elapsed * (18 + i % 5 * 4)) % self.height
                col = (96, 224, 255) if ex < self.width * 0.5 else (217, 70, 239)
                pygame.draw.circle(surf, col, (int(ex), int(ey)), 2)

        # ---- CENTER TITLE & CONSOLE MENU ----
        cx = self.width // 2
        self.draw_metallic_title(surf, "THOR", self.f_hero, (255, 255, 255), (56, 189, 248), (56, 189, 248), (cx - 175, 118))
        self.draw_metallic_title(surf, "VS", self.f_title, (255, 246, 182), (214, 152, 28), (253, 224, 71), (cx, 122))
        self.draw_metallic_title(surf, "THANOS", self.f_hero, (255, 228, 255), (146, 52, 234), (217, 70, 239), (cx + 188, 118))
        sub = self.f_sm.render("THE FATE OF THE UNIVERSE IS IN YOUR HANDS", True, (226, 220, 246))
        surf.blit(sub, sub.get_rect(center=(cx, 182)))

        # Active mode pill above buttons
        mp = pygame.Rect(cx - 150, 222, 300, 30)
        mp_s = pygame.Surface(mp.size, pygame.SRCALPHA)
        pygame.draw.rect(mp_s, (18, 14, 34, 210), mp_s.get_rect(), border_radius=15)
        pygame.draw.rect(mp_s, (253, 224, 71, 185), mp_s.get_rect(), width=1, border_radius=15)
        surf.blit(mp_s, mp.topleft)
        mt = self.f_xs.render(f"ACTIVE MODE:  {mode_label}", True, (255, 232, 118))
        surf.blit(mt, mt.get_rect(center=mp.center))

        for b in buttons:
            b.draw(surf, self.f_sm if b.action.startswith("prog_") else self.f_med, elapsed=elapsed)

        foot = self.f_xs.render("CLICK / ENTER TO LAUNCH   •   F11 FULLSCREEN   •   ESC QUIT", True, (188, 182, 218))
        surf.blit(foot, foot.get_rect(center=(cx, self.height - 20)))

    def _draw_menu_prog_card(self, surf: pygame.Surface, prof, rect: pygame.Rect, accent: tuple[int, int, int], elapsed: float) -> None:
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel, (12, 10, 28, 228), panel.get_rect(), border_radius=14)
        pygame.draw.rect(panel, (*accent, 215), panel.get_rect(), width=2, border_radius=14)
        pygame.draw.line(panel, (255, 255, 255, 65), (14, 2), (rect.w - 14, 2), 1)
        surf.blit(panel, rect.topleft)

        # Top row: Name + Rank emblem
        nm = self.f_med.render(f"{prof.char_id.upper()}  •  LEVEL {prof.level}", True, (255, 250, 240))
        surf.blit(nm, (rect.x + 16, rect.y + 12))
        self.draw_rank_badge(surf, prof.level, (rect.right - 84, rect.y + 24), elapsed=elapsed)
        ti = self.f_xs.render(prof.title.upper(), True, (255, 232, 130))
        surf.blit(ti, (rect.x + 16, rect.y + 42))

        # XP Progress Bar with Percentage + Numbers
        bar = pygame.Rect(rect.x + 16, rect.y + 72, rect.w - 32, 18)
        pygame.draw.rect(surf, (24, 18, 44), bar, border_radius=7)
        fw = int((bar.w - 2) * prof.xp_ratio)
        if fw > 0:
            pygame.draw.rect(surf, accent, (bar.x + 1, bar.y + 1, fw, bar.h - 2), border_radius=6)
        pygame.draw.rect(surf, prof.rank.border_color, bar, width=1, border_radius=7)
        pct = int(round(prof.xp_ratio * 100))
        need = prof.xp_needed
        xp_str = f"{prof.xp:,} / {need:,} XP   ({pct}%)" if need > 0 else "MAX LEVEL (100%)"
        xs = self.f_xs.render(xp_str, True, (255, 252, 242))
        surf.blit(xs, xs.get_rect(center=bar.center))

        # Bottom summary line
        st = self.f_xs.render(f"W {prof.wins}  •  L {prof.losses}  •  WR {prof.win_rate:.0f}%  •  ACH {len(prof.achievements)}/{len(ACHIEVEMENTS)}", True, (206, 200, 232))
        surf.blit(st, (rect.x + 16, rect.y + 100))

    # -----------------------------------------------------------------------
    # 4. CHARACTER SELECTION
    # -----------------------------------------------------------------------
    def draw_char_select(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        p1_choice: str,
        p2_choice: str,
        p2_is_ai: bool,
        portrait_thanos: pygame.Surface,
        portrait_thor: pygame.Surface,
        buttons: list[Button],
        elapsed: float,
        progression: ProgressionManager | None = None,
    ) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 5, 20, 192))
        surf.blit(ov, (0, 0))
        self.draw_metallic_title(surf, "CHARACTER SELECT", self.f_title, (255, 246, 190), (218, 154, 28), (253, 224, 71), (self.width // 2, 74))

        for side, choice, x in [("PLAYER 1", p1_choice, 320), ("CPU AI" if p2_is_ai else "PLAYER 2", p2_choice, 960)]:
            is_thor = choice == "thor"
            accent = (96, 224, 255) if is_thor else (217, 70, 239)
            bob = int(math.sin(elapsed * 2.2 + (0 if x < 640 else 1.5)) * 5)
            card = pygame.Rect(x - 165, 138, 330, 360)
            cs = pygame.Surface(card.size, pygame.SRCALPHA)
            pygame.draw.rect(cs, (20, 14, 38, 235), cs.get_rect(), border_radius=18)
            pygame.draw.rect(cs, (*accent, 255), cs.get_rect(), width=4, border_radius=18)
            surf.blit(cs, card.topleft)

            # Side badge
            badge = pygame.Rect(x - 74, 118, 148, 32)
            pygame.draw.rect(surf, accent, badge, border_radius=16)
            bt = self.f_xs.render(side, True, (14, 10, 26))
            surf.blit(bt, bt.get_rect(center=badge.center))

            port = pygame.transform.scale(portrait_thor if is_thor else portrait_thanos, (210, 210))
            surf.blit(port, (x - 105, 168 + bob))

            title = "THOR" if is_thor else "THANOS"
            sub = "GOD OF THUNDER" if is_thor else "THE MAD TITAN"
            desc = "Fast • Mjölnir Throw • Sky Lightning" if is_thor else "Heavy • Infinity Blast • Snap Ult"
            self.draw_metallic_title(surf, title, self.f_big, (255, 255, 255), accent, accent, (x, 404))
            if progression is not None:
                pr = progression.get(choice)
                self.draw_rank_badge(surf, pr.level, (x, 438))
                surf.blit(self.f_xs.render(pr.title.upper(), True, (255, 232, 130)), self.f_xs.render(pr.title.upper(), True, (255, 232, 130)).get_rect(center=(x, 464)))
                # Mini XP bar on Character Select card
                xb = pygame.Rect(x - 105, 478, 210, 8)
                pygame.draw.rect(surf, (30, 22, 48), xb, border_radius=4)
                xf = int((xb.w - 2) * pr.xp_ratio)
                if xf > 0:
                    pygame.draw.rect(surf, accent, (xb.x + 1, xb.y + 1, xf, xb.h - 2), border_radius=3)
                pygame.draw.rect(surf, (180, 168, 224), xb, width=1, border_radius=4)
            else:
                surf.blit(self.f_xs.render(sub, True, (255, 232, 130)), self.f_xs.render(sub, True, (255, 232, 130)).get_rect(center=(x, 442)))
                surf.blit(self.f_xs.render(desc, True, (216, 210, 238)), self.f_xs.render(desc, True, (216, 210, 238)).get_rect(center=(x, 470)))

        self.draw_metallic_title(surf, "VS", self.f_hero, (255, 246, 182), (218, 154, 28), (253, 224, 71), (self.width // 2, 315))
        for b in buttons:
            b.draw(surf, self.f_sm, elapsed=elapsed)

    # -----------------------------------------------------------------------
    # 5. GAME MODE SELECTION (only real, playable modes!)
    # -----------------------------------------------------------------------
    def draw_game_modes(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        cards: list[tuple[Button, str, str]],
        active_mode_id: str,
        back_btn: Button,
        elapsed: float,
    ) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 5, 20, 200))
        surf.blit(ov, (0, 0))
        self.draw_metallic_title(surf, "GAME MODES", self.f_title, (255, 246, 190), (218, 154, 28), (253, 224, 71), (self.width // 2, 74))

        for btn, mode_id, desc in cards:
            selected = active_mode_id == mode_id
            btn.draw(surf, self.f_big, elapsed=elapsed, selected=selected)
            dt = self.f_xs.render(desc, True, (218, 212, 238))
            surf.blit(dt, dt.get_rect(center=(btn.rect.centerx, btn.rect.bottom - 20)))

        back_btn.draw(surf, self.f_med, elapsed=elapsed)

    # -----------------------------------------------------------------------
    # 6. HOW TO PLAY (Controls)
    # -----------------------------------------------------------------------
    def draw_controls_screen(self, surf: pygame.Surface, space_bg: pygame.Surface, back_btn: Button, elapsed: float = 0.0) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 212))
        surf.blit(ov, (0, 0))
        self.draw_metallic_title(surf, "HOW TO PLAY", self.f_title, (255, 246, 190), (218, 154, 28), (253, 224, 71), (self.width // 2, 68))

        cols = [
            ("PLAYER 1  (LEFT)", (232, 130, 255), 340, [
                ("A / D", "Move Left / Right"),
                ("W", "Jump / Double Jump"),
                ("S", "Crouch / Fast-Fall"),
                ("E", "Block (Tap = Perfect Block)"),
                ("L-SHIFT", "Dodge / Dash"),
                ("F", "Light Attack (3-Hit Combo)"),
                ("G", "Heavy Attack / Ground Smash"),
                ("R", "Special 1 (Blast / Hammer Throw)"),
                ("T", "Special 2 (Warp / Grapple / Bolt)"),
                ("Q", "ULTIMATE (When Meter 100%)"),
            ]),
            ("PLAYER 2  (RIGHT)", (112, 232, 255), 940, [
                ("← / →", "Move Left / Right"),
                ("↑", "Jump / Double Jump"),
                ("↓", "Crouch / Fast-Fall"),
                ("R-SHIFT / /", "Block (Tap = Perfect Block)"),
                ("M", "Dodge / Dash"),
                ("J / NUM1", "Light Attack (3-Hit Combo)"),
                ("K / NUM2", "Heavy Attack / Thunder Slam"),
                ("L / NUM3", "Special 1 (Blast / Hammer Throw)"),
                ("I / NUM4", "Special 2 (Warp / Grapple / Bolt)"),
                ("U / NUM5", "ULTIMATE (When Meter 100%)"),
            ]),
        ]
        for title, col, cx, rows in cols:
            panel = pygame.Rect(cx - 265, 120, 530, 452)
            pygame.draw.rect(surf, (18, 14, 34), panel, border_radius=14)
            pygame.draw.rect(surf, col, panel, width=2, border_radius=14)
            self.draw_text_shadow(surf, title, self.f_big, col, (cx, 154))
            for idx, (k, desc) in enumerate(rows):
                y = 202 + idx * 36
                badge = pygame.Rect(panel.x + 22, y - 13, 140, 26)
                pygame.draw.rect(surf, (46, 34, 78), badge, border_radius=6)
                pygame.draw.rect(surf, col, badge, width=1, border_radius=6)
                kt = self.f_xs.render(k, True, (255, 250, 235))
                dt = self.f_sm.render(desc, True, (224, 220, 240))
                surf.blit(kt, kt.get_rect(center=badge.center))
                surf.blit(dt, (badge.right + 16, y - 10))

        foot = self.f_xs.render("SPACE / ENTER: Skip Intro  •  P / ESC: Pause  •  F11: Fullscreen", True, (195, 190, 220))
        surf.blit(foot, foot.get_rect(center=(self.width // 2, 598)))
        back_btn.draw(surf, self.f_med, elapsed=elapsed)

    # -----------------------------------------------------------------------
    # 7. SETTINGS SCREEN
    # -----------------------------------------------------------------------
    def draw_settings_screen(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        settings: dict,
        buttons: list[Button],
        elapsed: float = 0.0,
    ) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 212))
        surf.blit(ov, (0, 0))
        self.draw_metallic_title(surf, "SETTINGS", self.f_title, (255, 246, 190), (218, 154, 28), (253, 224, 71), (self.width // 2, 62))

        labels = [
            f"MASTER VOLUME:  {int(settings['master_vol'] * 100)}%",
            f"MUSIC VOLUME:  {int(settings['music_vol'] * 100)}%",
            f"COMBAT SFX:  {int(settings['sfx_vol'] * 100)}%",
            f"CHARACTER VOICE:  {int(settings['voice_vol'] * 100)}%",
            f"AMBIENCE:  {int(settings['amb_vol'] * 100)}%",
            f"GRAPHICS:  {settings['quality_name'].upper()}",
            f"RESOLUTION:  {settings['res_label']}",
            f"FULLSCREEN:  {'ON' if settings['fullscreen'] else 'OFF'}",
            f"SCREEN SHAKE:  {'ON' if settings['shake'] else 'OFF'}",
            f"REDUCED VFX / MOTION:  {'ON' if settings['reduced_vfx'] else 'OFF'}",
            f"CINEMATIC INTRO:  {'ON' if settings['cinematics'] else 'OFF'}",
            f"AUDIO MUTE:  {'MUTED' if settings['muted'] else 'ACTIVE'}",
            "BACK TO MENU",
        ]
        for b, txt in zip(buttons, labels):
            b.label = txt
            b.draw(surf, self.f_xs, elapsed=elapsed)

    # -----------------------------------------------------------------------
    # 8. COMBAT HUD
    # -----------------------------------------------------------------------
    def draw_hud(self, surf: pygame.Surface, p1: Fighter, p2: Fighter, timer: float, elapsed: float, practice_mode: bool = False) -> None:
        bar_bg = pygame.Surface((self.width, 130), pygame.SRCALPHA)
        pygame.draw.rect(bar_bg, (8, 6, 20, 145), (0, 0, self.width, 122))
        surf.blit(bar_bg, (0, 0))

        t_box = pygame.Rect(self.width // 2 - 52, 16, 104, 72)
        pygame.draw.rect(surf, (18, 14, 34), t_box, border_radius=12)
        pygame.draw.rect(surf, (255, 224, 104), t_box, width=3, border_radius=12)
        t_txt = "∞" if practice_mode else f"{max(0, int(math.ceil(timer))):02d}"
        t_col = (110, 230, 170) if practice_mode else ((255, 92, 82) if timer <= 15 else (255, 246, 212))
        self.draw_text_shadow(surf, t_txt, self.f_title, t_col, t_box.center)
        lbl = self.f_xs.render("PRACTICE" if practice_mode else "ROUND 1", True, (205, 195, 232))
        surf.blit(lbl, lbl.get_rect(center=(self.width // 2, 102)))

        for f, is_left in ((p1, True), (p2, False)):
            self._draw_fighter_hud(surf, f, is_left, elapsed)

        if (not practice_mode) and min(p1.hp / p1.max_hp, p2.hp / p2.max_hp) <= 0.25 and p1.hp > 0 and p2.hp > 0:
            pulse = 0.5 + 0.5 * math.sin(elapsed * 9.0)
            warn = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.rect(warn, (220, 28, 38, int(42 + 48 * pulse)), warn.get_rect(), width=18)
            surf.blit(warn, (0, 0))

        # Two-row readable keycap controls bar
        strip = pygame.Surface((self.width - 40, 74), pygame.SRCALPHA)
        pygame.draw.rect(strip, (10, 8, 26, 200), strip.get_rect(), border_radius=10)
        pygame.draw.rect(strip, (138, 118, 192, 110), strip.get_rect(), width=1, border_radius=10)
        surf.blit(strip, (20, self.height - 84))

        def draw_key_row(y: int, tag: str, color: tuple[int, int, int], pairs: list[tuple[str, str]]) -> None:
            x = 34
            tag_s = self.f_xs.render(tag, True, color)
            surf.blit(tag_s, (x, y + 4))
            x += max(96, tag_s.get_width() + 14)
            for key_lbl, action_lbl in pairs:
                ks = self.f_xs.render(key_lbl, True, (255, 252, 240))
                badge = pygame.Rect(x, y, ks.get_width() + 12, 22)
                pygame.draw.rect(surf, (46, 34, 78), badge, border_radius=5)
                pygame.draw.rect(surf, color, badge, width=1, border_radius=5)
                surf.blit(ks, ks.get_rect(center=badge.center))
                x = badge.right + 5
                acs = self.f_xs.render(action_lbl, True, (226, 220, 244))
                surf.blit(acs, (x, y + 4))
                x += acs.get_width() + 14

        p1_th = p1.char_id == "thanos"
        p2_th = p2.char_id == "thanos"
        draw_key_row(self.height - 74, f"P1 {p1.display_name}", p1.accent_color, [
            ("A/D", "Move"), ("W", "Jump"), ("S", "Crouch"), ("E", "Block"), ("SHIFT", "Dodge"),
            ("F", "Punch" if p1_th else "Strike"), ("G", "Smash" if p1_th else "Slam"),
            ("R", "Blast" if p1_th else "Throw"), ("T", "Warp/Grab" if p1_th else "Bolt"),
            ("Q", "SNAP!" if p1_th else "THUNDER!"),
        ])
        draw_key_row(self.height - 44, f"{'AI' if p2.is_ai else 'P2'} {p2.display_name}", p2.accent_color, [
            ("←/→", "Move"), ("↑", "Jump"), ("↓", "Crouch"), ("R-SHIFT /", "Block"), ("M", "Dodge"),
            ("J", "Punch" if p2_th else "Strike"), ("K", "Smash" if p2_th else "Slam"),
            ("L", "Blast" if p2_th else "Throw"), ("I", "Warp/Grab" if p2_th else "Bolt"),
            ("U", "SNAP!" if p2_th else "THUNDER!"),
        ])

    def _draw_fighter_hud(self, surf: pygame.Surface, f: Fighter, is_left: bool, elapsed: float) -> None:
        port_size = 86
        px = 20 if is_left else self.width - 20 - port_size
        py = 18
        accent = f.accent_color
        pygame.draw.rect(surf, (18, 14, 34), (px - 3, py - 3, port_size + 6, port_size + 6), border_radius=10)
        port = pygame.transform.scale(f.sprites.portrait, (port_size, port_size))
        surf.blit(port, (px, py))
        pygame.draw.rect(surf, accent if f.damage_flash <= 0 else (255, 68, 68), (px - 3, py - 3, port_size + 6, port_size + 6), width=3, border_radius=10)

        bar_w = 430
        bar_x = 122 if is_left else self.width - 122 - bar_w
        pct = max(0, int(round((f.hp / f.max_hp) * 100)))
        tag = f"P{f.player_id}{' (AI)' if f.is_ai else ''}  {f.display_name}  LV{f.level}"
        name_s = self.f_med.render(tag, True, (255, 248, 240))
        pct_s = self.f_med.render(f"{pct}%", True, (255, 92, 82) if pct <= 25 else (235, 230, 250))
        if is_left:
            surf.blit(name_s, (bar_x, 16))
            surf.blit(pct_s, pct_s.get_rect(right=bar_x + bar_w, top=16))
        else:
            surf.blit(name_s, name_s.get_rect(right=bar_x + bar_w, top=16))
            surf.blit(pct_s, (bar_x, 16))

        hp_rect = pygame.Rect(bar_x, 42, bar_w, 26)
        pygame.draw.rect(surf, (28, 18, 38), hp_rect, border_radius=6)
        trail_w = int((bar_w - 4) * max(0.0, f.display_hp / f.max_hp))
        fill_w = int((bar_w - 4) * max(0.0, f.hp / f.max_hp))
        if trail_w > 0:
            tx = hp_rect.x + 2 if is_left else hp_rect.right - 2 - trail_w
            pygame.draw.rect(surf, (255, 200, 96), (tx, hp_rect.y + 2, trail_w, hp_rect.h - 4), border_radius=4)
        if fill_w > 0:
            fx = hp_rect.x + 2 if is_left else hp_rect.right - 2 - fill_w
            if f.damage_flash > 0:
                col = (255, 64, 64)
            elif pct <= 25:
                col = (235, 48, 58) if math.sin(elapsed * 14) > 0 else (180, 24, 34)
            else:
                col = (196, 72, 255) if f.char_id == "thanos" else (58, 206, 255)
            pygame.draw.rect(surf, col, (fx, hp_rect.y + 2, fill_w, hp_rect.h - 4), border_radius=4)
        pygame.draw.rect(surf, (220, 210, 245), hp_rect, width=2, border_radius=6)
        if pct <= 25 and pct > 0:
            lw = self.f_xs.render("CRITICAL!", True, (255, 96, 86))
            surf.blit(lw, lw.get_rect(center=hp_rect.center))

        en_rect = pygame.Rect(bar_x, 73, bar_w, 13)
        pygame.draw.rect(surf, (22, 18, 36), en_rect, border_radius=5)
        ew = int((bar_w - 2) * max(0.0, f.energy / f.max_energy))
        ult_ready = f.energy >= f.max_energy and f.ult_cooldown <= 0
        if ew > 0:
            ex = en_rect.x + 1 if is_left else en_rect.right - 1 - ew
            ecol = (255, 226, 74) if ult_ready and math.sin(elapsed * 12) > -0.2 else (130, 88, 230) if f.char_id == "thanos" else (48, 168, 235)
            pygame.draw.rect(surf, ecol, (ex, en_rect.y + 1, ew, en_rect.h - 2), border_radius=4)
        pygame.draw.rect(surf, (175, 165, 220), en_rect, width=1, border_radius=5)
        if ult_ready:
            ut = self.f_xs.render("★ ULT READY ★", True, (255, 232, 96))
            surf.blit(ut, (bar_x + 2, 95) if is_left else ut.get_rect(right=bar_x + bar_w - 2, top=95))

        keys_map = ("G", "R", "T", "Q") if f.player_id == 1 else ("K", "L", "I", "U")
        names_map = ("SMASH", "BLAST", "WARP", "SNAP") if f.char_id == "thanos" else ("SLAM", "THROW", "BOLT", "ULT")
        sp1_ok = f.unlocked("purple_blast" if f.char_id == "thanos" else "hammer_throw")
        sp2_ok = f.unlocked("teleport" if f.char_id == "thanos" else "storm_explosion")
        cds = [
            (f"{keys_map[0]}:{names_map[0]}", f.heavy_cd <= 0, True),
            (f"{keys_map[1]}:{names_map[1]}" if sp1_ok else "LV5 LOCK", sp1_ok and f.special1_cd <= 0, sp1_ok),
            (f"{keys_map[2]}:{names_map[2]}" if sp2_ok else ("LV10" if f.char_id == "thanos" else "LV15"), sp2_ok and f.special2_cd <= 0, sp2_ok),
            (f"{keys_map[3]}:{names_map[3]}", ult_ready, True),
        ]
        pill_w, gap = 68, 4
        total_w = pill_w * 4 + gap * 3
        start_x = (bar_x + bar_w - total_w) if is_left else bar_x
        for i, (lbl, ready, unlk) in enumerate(cds):
            r = pygame.Rect(start_x + i * (pill_w + gap), 92, pill_w, 22)
            bg = accent if ready else ((22, 16, 30) if not unlk else (36, 30, 52))
            pygame.draw.rect(surf, bg, r, border_radius=5)
            pygame.draw.rect(surf, (255, 250, 240) if ready else (92, 82, 118), r, width=1, border_radius=5)
            lt = self.f_xs.render(lbl, True, (16, 10, 26) if ready else (150, 142, 175))
            surf.blit(lt, lt.get_rect(center=r.center))

        if f.combo_count >= 2:
            cx = 165 if is_left else self.width - 165
            self.draw_text_shadow(surf, f"{f.combo_count} HIT", self.f_title, (255, 226, 86), (cx, 178))
            self.draw_text_shadow(surf, "COMBO", self.f_sm, accent, (cx, 212))

    # -----------------------------------------------------------------------
    # 9. PREMIUM MULTI-TAB CHARACTER PROFILE & PROGRESSION HUB
    #    Tabs: profile | abilities | achievements | challenges | customize
    # -----------------------------------------------------------------------
    def draw_progression_screen(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        progression: ProgressionManager,
        portrait_thor: pygame.Surface,
        portrait_thanos: pygame.Surface,
        back_btn: Button,
        elapsed: float,
        active_char: str = "thor",
        active_tab: str = "profile",
        active_cat: str = "armor",
        preview_fighter: Fighter | None = None,
        reset_confirm: bool = False,
    ) -> dict[str, pygame.Rect]:
        """Draw the full Character Profile Hub & return clickable hotspot rects."""
        hits: dict[str, pygame.Rect] = {}
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 5, 20, 218))
        surf.blit(ov, (0, 0))

        prof = progression.get(active_char)
        is_thor = active_char == "thor"
        accent = (96, 224, 255) if is_thor else (217, 70, 239)

        # Header + Character Toggle Buttons
        self.draw_metallic_title(surf, "CHARACTER PROFILE", self.f_title, (255, 246, 190), accent, accent, (250, 44))
        for cid, rx, lbl, col in (("thor", 510, "THOR", (96, 224, 255)), ("thanos", 650, "THANOS", (217, 70, 239))):
            r = pygame.Rect(rx, 24, 128, 38)
            sel = cid == active_char
            pygame.draw.rect(surf, (36, 26, 62) if sel else (16, 12, 30), r, border_radius=10)
            pygame.draw.rect(surf, col if sel else (84, 72, 114), r, width=3 if sel else 1, border_radius=10)
            t = self.f_sm.render(lbl, True, (255, 252, 240) if sel else (175, 168, 205))
            surf.blit(t, t.get_rect(center=r.center))
            hits[f"char:{cid}"] = r

        # Top-right compact navigation tabs
        tabs = [
            ("profile", "PROFILE"),
            ("abilities", "ABILITIES"),
            ("achievements", "ACHIEVEMENTS"),
            ("challenges", "CHALLENGES"),
            ("customize", "CUSTOMIZE"),
        ]
        tx = 46
        for tid, tlbl in tabs:
            tw = 148 if tid in ("achievements", "challenges") else 128
            tr = pygame.Rect(tx, 78, tw, 36)
            sel = tid == active_tab
            pygame.draw.rect(surf, (40, 28, 68) if sel else (18, 14, 34), tr, border_radius=9)
            pygame.draw.rect(surf, accent if sel else (84, 72, 114), tr, width=2 if sel else 1, border_radius=9)
            tt = self.f_xs.render(tlbl, True, (255, 252, 240) if sel else (185, 178, 212))
            surf.blit(tt, tt.get_rect(center=tr.center))
            hits[f"tab:{tid}"] = tr
            tx += tw + 10

        # Reset Progression Button (two-step confirmation!)
        if reset_confirm:
            rc_yes = pygame.Rect(932, 78, 176, 36)
            rc_no = pygame.Rect(1118, 78, 116, 36)
            pygame.draw.rect(surf, (132, 24, 38), rc_yes, border_radius=9)
            pygame.draw.rect(surf, (255, 112, 118), rc_yes, width=2, border_radius=9)
            surf.blit(self.f_xs.render(f"CONFIRM RESET {active_char.upper()}", True, (255, 244, 244)), self.f_xs.render(f"CONFIRM RESET {active_char.upper()}", True, (255, 244, 244)).get_rect(center=rc_yes.center))
            pygame.draw.rect(surf, (28, 22, 46), rc_no, border_radius=9)
            pygame.draw.rect(surf, (168, 158, 200), rc_no, width=1, border_radius=9)
            surf.blit(self.f_xs.render("CANCEL", True, (226, 222, 244)), self.f_xs.render("CANCEL", True, (226, 222, 244)).get_rect(center=rc_no.center))
            hits["reset_confirm_yes"] = rc_yes
            hits["reset_confirm_no"] = rc_no
        else:
            rb = pygame.Rect(1042, 78, 192, 36)
            pygame.draw.rect(surf, (42, 16, 28), rb, border_radius=9)
            pygame.draw.rect(surf, (218, 86, 102), rb, width=1, border_radius=9)
            surf.blit(self.f_xs.render("RESET PROGRESSION", True, (255, 172, 180)), self.f_xs.render("RESET PROGRESSION", True, (255, 172, 180)).get_rect(center=rb.center))
            hits["reset_ask"] = rb

        # Main workspace container
        box = pygame.Rect(46, 126, 1188, 492)
        pygame.draw.rect(surf, (14, 12, 30), box, border_radius=16)
        pygame.draw.rect(surf, prof.rank.border_color, box, width=3, border_radius=16)

        if active_tab == "profile":
            self._draw_tab_profile(surf, box, prof, progression, portrait_thor if is_thor else portrait_thanos, preview_fighter, accent, elapsed)
        elif active_tab == "abilities":
            self._draw_tab_abilities(surf, box, prof, accent)
        elif active_tab == "achievements":
            self._draw_tab_achievements(surf, box, prof, accent)
        elif active_tab == "challenges":
            self._draw_tab_challenges(surf, box, progression, accent)
        elif active_tab == "customize":
            ch_hits = self._draw_tab_customize(surf, box, prof, active_cat, preview_fighter, accent, elapsed)
            hits.update(ch_hits)

        back_btn.draw(surf, self.f_med, elapsed=elapsed)
        return hits

    def _draw_tab_profile(
        self,
        surf: pygame.Surface,
        box: pygame.Rect,
        prof,
        progression: ProgressionManager,
        portrait: pygame.Surface,
        preview_fighter: Fighter | None,
        accent: tuple[int, int, int],
        elapsed: float,
    ) -> None:
        # Left column: Animated Character Model Showcase Card
        sc = pygame.Rect(box.x + 22, box.y + 22, 356, box.h - 44)
        pygame.draw.rect(surf, (20, 16, 40), sc, border_radius=14)
        pygame.draw.rect(surf, accent, sc, width=2, border_radius=14)
        glow_s = pygame.Surface((260, 260), pygame.SRCALPHA)
        pygame.draw.circle(glow_s, (*accent, 52), (130, 130), 120)
        surf.blit(glow_s, glow_s.get_rect(center=(sc.centerx, sc.y + 210)))

        if preview_fighter is not None:
            ox = sc.centerx - round(preview_fighter.x)
            oy = (sc.y + 306) - round(preview_fighter.y)
            preview_fighter.draw(surf, elapsed, ox=ox, oy=oy)
        else:
            p_img = pygame.transform.scale(portrait, (210, 210))
            surf.blit(p_img, p_img.get_rect(center=(sc.centerx, sc.y + 205)))

        self.draw_metallic_title(surf, prof.char_id.upper(), self.f_big, (255, 255, 255), accent, accent, (sc.centerx, sc.y + 344))
        surf.blit(self.f_sm.render(prof.title.upper(), True, (255, 232, 130)), self.f_sm.render(prof.title.upper(), True, (255, 232, 130)).get_rect(center=(sc.centerx, sc.y + 378)))
        self.draw_rank_badge(surf, prof.level, (sc.centerx, sc.y + 414), elapsed=elapsed, wide=True)

        # Right column: XP Progress, Next Reward, Stats Grid, Abilities & Rewards Summary
        rx = sc.right + 26
        rw = box.right - rx - 24
        # XP Bar header
        need = prof.xp_needed
        surf.blit(self.f_med.render(f"LEVEL {prof.level} / {MAX_LEVEL}", True, (255, 250, 236)), (rx, box.y + 26))
        rem_txt = f"{max(0, need - prof.xp):,} XP to Level {prof.level + 1}" if need > 0 else "Maximum Mastery Reached!"
        rt = self.f_sm.render(rem_txt, True, accent)
        surf.blit(rt, rt.get_rect(right=rx + rw, top=box.y + 30))

        xb = pygame.Rect(rx, box.y + 62, rw, 24)
        pygame.draw.rect(surf, (28, 20, 48), xb, border_radius=8)
        fw = int((xb.w - 4) * prof.xp_ratio)
        if fw > 0:
            pygame.draw.rect(surf, accent, (xb.x + 2, xb.y + 2, fw, xb.h - 4), border_radius=6)
        pygame.draw.rect(surf, prof.rank.border_color, xb, width=2, border_radius=8)
        xt = self.f_xs.render(f"{prof.xp:,} / {need:,} XP  ({int(prof.xp_ratio * 100)}%)" if need > 0 else "MAX LEVEL (100%)", True, (255, 252, 244))
        surf.blit(xt, xt.get_rect(center=xb.center))

        # Next level reward card
        nxt_lv = min(MAX_LEVEL, prof.level + 1)
        nxt_rew = LEVEL_REWARDS[prof.char_id][nxt_lv].label if prof.level < MAX_LEVEL else "All Level Rewards Unlocked!"
        nrc = pygame.Rect(rx, box.y + 98, rw, 44)
        pygame.draw.rect(surf, (26, 20, 50), nrc, border_radius=10)
        pygame.draw.rect(surf, (253, 224, 71), nrc, width=1, border_radius=10)
        surf.blit(self.f_xs.render(f"NEXT REWARD (LV {nxt_lv}):", True, (255, 228, 112)), (nrc.x + 14, nrc.y + 14))
        surf.blit(self.f_sm.render(nxt_rew, True, (245, 240, 255)), (nrc.x + 188, nrc.y + 12))

        # Combat Stats Grid (2 rows x 4 cols)
        stat_items = [
            ("VICTORIES", f"{prof.wins}", (112, 240, 178)),
            ("DEFEATS", f"{prof.losses}", (255, 118, 128)),
            ("WIN RATE", f"{prof.win_rate:.1f}%", (255, 228, 112)),
            ("MATCHES", f"{prof.matches}", (226, 220, 248)),
            ("TOTAL DAMAGE", f"{int(prof.total_damage):,}", accent),
            ("HIGHEST COMBO", f"{prof.best_combo} HIT", (255, 212, 92)),
            ("PERFECT BLOCKS", f"{prof.perfect_blocks}", (128, 232, 255)),
            ("TOTAL XP", f"{prof.total_xp:,}", (228, 152, 255)),
        ]
        cw = (rw - 30) // 4
        for idx, (lbl, val, col) in enumerate(stat_items):
            col_i, row_i = idx % 4, idx // 4
            sr = pygame.Rect(rx + col_i * (cw + 10), box.y + 158 + row_i * 76, cw, 64)
            pygame.draw.rect(surf, (22, 18, 42), sr, border_radius=10)
            pygame.draw.rect(surf, (68, 58, 98), sr, width=1, border_radius=10)
            surf.blit(self.f_xs.render(lbl, True, (186, 178, 214)), (sr.x + 12, sr.y + 10))
            surf.blit(self.f_big.render(val, True, col), (sr.x + 12, sr.y + 30))

        # Bottom summary cards: Unlocked vs Locked Abilities + Available Rewards
        unlk_ab = [a for a in ABILITY_UNLOCKS[prof.char_id] if prof.level >= a.level]
        lock_ab = [a for a in ABILITY_UNLOCKS[prof.char_id] if prof.level < a.level]
        sum_y = box.y + 324
        for i, (title, body, col) in enumerate([
            (f"UNLOCKED ABILITIES ({len(unlk_ab)})", ", ".join(a.name for a in unlk_ab[:3]) + ("..." if len(unlk_ab) > 3 else ""), (112, 240, 178)),
            (f"LOCKED ABILITIES ({len(lock_ab)})", ", ".join(f"{a.name} (Lv{a.level})" for a in lock_ab[:2]) if lock_ab else "All Unlocked!", (255, 192, 112)),
            (f"AVAILABLE REWARDS ({prof.available_rewards_count()})", f"Achievements: {len(prof.achievements)}/{len(ACHIEVEMENTS)}  •  Cosmetics: {sum(1 for c in COSMETICS[prof.char_id] if prof.is_cosmetic_unlocked(c.cosmetic_id))}/{len(COSMETICS[prof.char_id])}", (232, 152, 255)),
        ]):
            cr = pygame.Rect(rx, sum_y + i * 48, rw, 40)
            pygame.draw.rect(surf, (22, 18, 42), cr, border_radius=9)
            pygame.draw.rect(surf, col, cr, width=1, border_radius=9)
            surf.blit(self.f_xs.render(title, True, col), (cr.x + 14, cr.y + 12))
            surf.blit(self.f_xs.render(body, True, (228, 224, 246)), self.f_xs.render(body, True, (228, 224, 246)).get_rect(right=cr.right - 14, top=cr.y + 12))

    def _draw_tab_abilities(self, surf: pygame.Surface, box: pygame.Rect, prof, accent: tuple[int, int, int]) -> None:
        surf.blit(self.f_med.render(f"{prof.char_id.upper()} ABILITY UNLOCK TREE  (FAIR COMPETITIVE BALANCING)", True, (255, 228, 120)), (box.x + 26, box.y + 18))
        note = self.f_xs.render("Base HP & base damage are equal across all levels; unlocks grant tactical moves & balanced effects.", True, (192, 186, 222))
        surf.blit(note, (box.x + 26, box.y + 46))
        for i, ab in enumerate(ABILITY_UNLOCKS[prof.char_id]):
            y = box.y + 76 + i * 44
            unlk = prof.level >= ab.level
            r = pygame.Rect(box.x + 24, y, box.w - 48, 38)
            pygame.draw.rect(surf, (30, 24, 58) if unlk else (18, 15, 32), r, border_radius=8)
            pygame.draw.rect(surf, accent if unlk else (68, 58, 96), r, width=2 if unlk else 1, border_radius=8)
            lv_s = self.f_sm.render(f"LV {ab.level:02d}", True, (255, 232, 112) if unlk else (126, 118, 152))
            nm_s = self.f_sm.render(ab.name, True, (255, 250, 240) if unlk else (142, 134, 168))
            ds_s = self.f_xs.render(ab.desc, True, (214, 210, 238) if unlk else (106, 100, 132))
            kb_s = self.f_xs.render(f"[{ab.keybind}]", True, accent if unlk else (102, 94, 128))
            st_s = self.f_xs.render("UNLOCKED" if unlk else f"LOCKED • LV {ab.level}", True, (112, 240, 178) if unlk else (176, 122, 128))
            surf.blit(lv_s, (r.x + 14, r.y + 9))
            surf.blit(nm_s, (r.x + 92, r.y + 9))
            surf.blit(ds_s, (r.x + 332, r.y + 11))
            surf.blit(kb_s, kb_s.get_rect(right=r.right - 148, top=r.y + 11))
            surf.blit(st_s, st_s.get_rect(right=r.right - 14, top=r.y + 11))

    def _draw_tab_achievements(self, surf: pygame.Surface, box: pygame.Rect, prof, accent: tuple[int, int, int]) -> None:
        surf.blit(self.f_med.render(f"ACHIEVEMENTS  ({len(prof.achievements)} / {len(ACHIEVEMENTS)})", True, (255, 228, 120)), (box.x + 26, box.y + 18))
        cols = 2
        cw = (box.w - 64) // cols
        ch = 58
        for i, ach in enumerate(ACHIEVEMENTS):
            col_i, row_i = i % cols, i // cols
            r = pygame.Rect(box.x + 24 + col_i * (cw + 16), box.y + 56 + row_i * (ch + 6), cw, ch)
            if r.bottom > box.bottom - 10:
                continue
            done = ach.ach_id in prof.achievements
            cur, tgt = prof.achievement_progress(ach)
            pygame.draw.rect(surf, (30, 24, 58) if done else (18, 15, 32), r, border_radius=10)
            pygame.draw.rect(surf, (253, 224, 71) if done else (68, 58, 96), r, width=2 if done else 1, border_radius=10)
            self.draw_achievement_icon(surf, ach.icon, (r.x + 28, r.centery), (255, 228, 112) if done else accent, unlocked=done)
            surf.blit(self.f_xs.render(ach.name.upper(), True, (255, 244, 186) if done else (216, 210, 238)), (r.x + 56, r.y + 8))
            surf.blit(self.f_xs.render(f"{ach.desc}  (+{ach.xp_reward} XP)", True, (192, 186, 220) if done else (132, 126, 156)), (r.x + 56, r.y + 26))
            # Mini progress bar
            pb = pygame.Rect(r.x + 56, r.y + 44, r.w - 150, 6)
            pygame.draw.rect(surf, (28, 22, 46), pb, border_radius=3)
            ratio = 1.0 if done else (cur / max(1, tgt))
            if ratio > 0:
                pygame.draw.rect(surf, (112, 240, 178) if done else accent, (pb.x, pb.y, int(pb.w * ratio), pb.h), border_radius=3)
            tag = "COMPLETE" if done else f"{cur}/{tgt}"
            ts = self.f_xs.render(tag, True, (112, 240, 178) if done else (186, 180, 212))
            surf.blit(ts, ts.get_rect(right=r.right - 12, top=r.y + 38))

    def _draw_tab_challenges(self, surf: pygame.Surface, box: pygame.Rect, progression: ProgressionManager, accent: tuple[int, int, int]) -> None:
        daily = [c for c in CHALLENGES if c.period == "daily"]
        weekly = [c for c in CHALLENGES if c.period == "weekly"]
        cw = (box.w - 64) // 2
        for idx, (heading, sub, items, col) in enumerate([
            ("DAILY CHALLENGES", f"Active Date: {progression.daily_key}  (Resets daily)", daily, (96, 224, 255)),
            ("WEEKLY CHALLENGES", f"Active Week: {progression.weekly_key}  (Resets weekly)", weekly, (217, 70, 239)),
        ]):
            px = box.x + 24 + idx * (cw + 16)
            surf.blit(self.f_med.render(heading, True, col), (px, box.y + 18))
            surf.blit(self.f_xs.render(sub, True, (186, 180, 214)), (px, box.y + 46))
            for j, ch in enumerate(items):
                st = progression.challenges[ch.challenge_id]
                r = pygame.Rect(px, box.y + 78 + j * 96, cw, 82)
                pygame.draw.rect(surf, (28, 22, 54) if st.completed else (18, 15, 34), r, border_radius=11)
                pygame.draw.rect(surf, (112, 240, 178) if st.completed else col, r, width=2 if st.completed else 1, border_radius=11)
                surf.blit(self.f_sm.render(ch.name, True, (255, 250, 236)), (r.x + 14, r.y + 10))
                rew_txt = f"+{ch.xp_reward} XP" + (" + COSMETIC" if ch.cosmetic_reward else "")
                rs = self.f_xs.render(rew_txt, True, (255, 228, 112))
                surf.blit(rs, rs.get_rect(right=r.right - 14, top=r.y + 13))
                surf.blit(self.f_xs.render(ch.desc, True, (206, 200, 232)), (r.x + 14, r.y + 34))
                pb = pygame.Rect(r.x + 14, r.y + 56, r.w - 116, 12)
                pygame.draw.rect(surf, (26, 20, 44), pb, border_radius=6)
                ratio = 1.0 if st.completed else min(1.0, st.progress / max(1, ch.target))
                if ratio > 0:
                    pygame.draw.rect(surf, (112, 240, 178) if st.completed else col, (pb.x + 1, pb.y + 1, int((pb.w - 2) * ratio), pb.h - 2), border_radius=5)
                pt = self.f_xs.render("CLAIMED" if st.completed else f"{st.progress}/{ch.target}", True, (112, 240, 178) if st.completed else (228, 224, 246))
                surf.blit(pt, pt.get_rect(right=r.right - 14, top=r.y + 54))

    def _draw_tab_customize(
        self,
        surf: pygame.Surface,
        box: pygame.Rect,
        prof,
        active_cat: str,
        preview_fighter: Fighter | None,
        accent: tuple[int, int, int],
        elapsed: float,
    ) -> dict[str, pygame.Rect]:
        hits: dict[str, pygame.Rect] = {}
        cats = COSMETIC_CATEGORIES[prof.char_id]
        if active_cat not in [c[0] for c in cats]:
            active_cat = cats[0][0]

        # Left live character preview showing equipped cosmetics & victory pose!
        pv = pygame.Rect(box.x + 22, box.y + 22, 336, box.h - 44)
        pygame.draw.rect(surf, (20, 16, 40), pv, border_radius=14)
        pygame.draw.rect(surf, accent, pv, width=2, border_radius=14)
        surf.blit(self.f_xs.render("LIVE LAYERED PREVIEW", True, accent), self.f_xs.render("LIVE LAYERED PREVIEW", True, accent).get_rect(center=(pv.centerx, pv.y + 24)))
        if preview_fighter is not None:
            preview_fighter.apply_equipped(prof.equipped)
            ox = pv.centerx - round(preview_fighter.x)
            oy = (pv.y + 318) - round(preview_fighter.y)
            preview_fighter.draw(surf, elapsed, ox=ox, oy=oy)
        pose_item = prof.get_equipped_item("victory_pose")
        if pose_item:
            ps = self.f_xs.render(f"Pose: {pose_item.name}", True, (255, 232, 130))
            surf.blit(ps, ps.get_rect(center=(pv.centerx, pv.bottom - 52)))
        honest_note = self.f_xs.render("Layered 2D gear, FX & pose rigs", True, (162, 156, 192))
        surf.blit(honest_note, honest_note.get_rect(center=(pv.centerx, pv.bottom - 26)))

        # Category pills
        rx = pv.right + 22
        cx = rx
        for cid, clbl in cats:
            cw = 152
            cr = pygame.Rect(cx, box.y + 22, cw, 34)
            sel = cid == active_cat
            pygame.draw.rect(surf, (40, 28, 68) if sel else (18, 15, 34), cr, border_radius=8)
            pygame.draw.rect(surf, accent if sel else (78, 68, 108), cr, width=2 if sel else 1, border_radius=8)
            t = self.f_xs.render(clbl, True, (255, 252, 240) if sel else (186, 180, 212))
            surf.blit(t, t.get_rect(center=cr.center))
            hits[f"cat:{cid}"] = cr
            cx += cw + 8

        # Cosmetic item cards for active category
        items = [c for c in COSMETICS[prof.char_id] if c.category == active_cat]
        card_w = box.right - rx - 24
        for i, item in enumerate(items):
            r = pygame.Rect(rx, box.y + 74 + i * 96, card_w, 82)
            unlk = prof.is_cosmetic_unlocked(item.cosmetic_id)
            equipped = prof.equipped.get(active_cat) == item.cosmetic_id
            pygame.draw.rect(surf, (34, 26, 62) if equipped else ((24, 20, 44) if unlk else (16, 14, 28)), r, border_radius=12)
            pygame.draw.rect(surf, (253, 224, 71) if equipped else (accent if unlk else (68, 58, 96)), r, width=3 if equipped else (2 if unlk else 1), border_radius=12)
            # Color swatch preview
            sw = pygame.Rect(r.x + 14, r.y + 16, 50, 50)
            pygame.draw.rect(surf, item.primary, sw, border_radius=10)
            pygame.draw.rect(surf, item.secondary, sw.inflate(-14, -14), border_radius=6)
            surf.blit(self.f_med.render(item.name, True, (255, 250, 240) if unlk else (142, 134, 168)), (r.x + 80, r.y + 14))
            surf.blit(self.f_xs.render(item.desc, True, (206, 200, 232) if unlk else (112, 106, 138)), (r.x + 80, r.y + 46))
            st_lbl = "EQUIPPED" if equipped else ("EQUIP" if unlk else f"LOCKED • {item.unlock_label}")
            st_col = (253, 224, 71) if equipped else ((112, 240, 178) if unlk else (206, 128, 138))
            pill = pygame.Rect(r.right - 220, r.y + 24, 204, 34)
            pygame.draw.rect(surf, (18, 14, 34), pill, border_radius=8)
            pygame.draw.rect(surf, st_col, pill, width=1, border_radius=8)
            ps = self.f_xs.render(st_lbl, True, st_col)
            surf.blit(ps, ps.get_rect(center=pill.center))
            if unlk:
                hits[f"equip:{item.cosmetic_id}"] = r
        return hits

    # -----------------------------------------------------------------------
    # 10. CINEMATIC LEVEL-UP CELEBRATION (Phased zoom + aura + rewards!)
    # -----------------------------------------------------------------------
    def draw_level_up_cinematic(
        self,
        surf: pygame.Surface,
        report: MatchRewardReport,
        elapsed: float,
        timer: float,
    ) -> None:
        is_thor = report.char_id == "thor"
        accent = (96, 224, 255) if is_thor else (217, 70, 239)
        fade_in = min(1.0, timer / 0.35)
        fade_out = 1.0 if timer < 4.5 else max(0.0, (5.2 - timer) / 0.7)
        alpha = int(172 * fade_in * fade_out)
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 6, 20, alpha))
        surf.blit(ov, (0, 0))

        cx, cy = self.width // 2, self.height // 2
        pulse = 0.85 + 0.15 * math.sin(elapsed * 12.0)
        if is_thor:
            # Dynamic crackling blue-white lightning bolts radiating around the screen
            if int(elapsed * 16) % 2 == 0:
                for off in (-360, 360, -240, 240, -140, 140):
                    pts = [(cx + off, 0), (cx + off * 0.82, 190), (cx + off * 0.94, 340), (cx + off * 0.58, 610)]
                    pygame.draw.lines(surf, (96, 224, 255), False, pts, 7)
                    pygame.draw.lines(surf, (245, 252, 255), False, pts, 2)
        else:
            # Expanding purple cosmic energy rings + orbiting 6 glowing Infinity Stones
            for k in range(3):
                rad = int(((timer * 240 + k * 180) % 540) + 40)
                rs = pygame.Surface((rad * 2 + 8, rad * 2 + 8), pygame.SRCALPHA)
                pygame.draw.ellipse(rs, (217, 70, 239, max(0, 140 - rad // 4)), (4, 4, rad * 2, rad * 2), width=4)
                surf.blit(rs, rs.get_rect(center=(cx, cy)))
            for i, sc in enumerate(INFINITY_COLORS):
                ang = elapsed * 4.2 + i * (6.283 / 6.0)
                sx = cx + math.cos(ang) * 290
                sy = cy + math.sin(ang) * 145
                pygame.draw.circle(surf, sc, (int(sx), int(sy)), 14)
                pygame.draw.circle(surf, (255, 255, 245), (int(sx), int(sy)), 6)

        # Massive LEVEL UP slam scale-in
        slam = 1.0 + max(0.0, (0.45 - timer) * 1.4) + 0.04 * pulse
        self.draw_metallic_title(surf, "LEVEL UP!", self.f_mega, (255, 252, 210), accent, accent, (cx, 138), scale=slam)
        self.draw_text_shadow(surf, f"{report.char_id.upper()}   LV {report.old_level}  →  LV {report.new_level}", self.f_hero, (255, 246, 220), (cx, 232))
        self.draw_rank_badge(surf, report.new_level, (cx, 290), elapsed=elapsed, wide=True)
        self.draw_text_shadow(surf, f"+{report.xp_gained:,} XP GAINED", self.f_big, (255, 228, 96), (cx, 336))

        # Newly unlocked reward card reveal (after 0.6s!)
        if timer >= 0.55:
            lines: list[tuple[str, tuple[int, int, int]]] = []
            if report.new_title:
                lines.append((f"NEW TITLE:  {report.new_title.upper()}", (255, 232, 118)))
            if report.new_rank:
                lines.append((f"RANK PROMOTED:  {report.new_rank.name.upper()}", report.new_rank.color))
            for ab in report.unlocked_abilities[:2]:
                lines.append((f"ABILITY UNLOCKED:  {ab.name} — {ab.desc}", accent))
            for cos in report.new_cosmetics[:2]:
                lines.append((f"COSMETIC UNLOCKED:  {cos.name} ({cos.category.replace('_', ' ').title()})", (238, 168, 255)))
            for ch in report.completed_challenges[:1]:
                lines.append((f"CHALLENGE COMPLETE:  {ch.name} (+{ch.xp_reward} XP)", (112, 240, 178)))
            for ach in report.new_achievements[:2]:
                lines.append((f"ACHIEVEMENT:  {ach.name} (+{ach.xp_reward} XP)", (112, 240, 178)))
            if not lines and report.new_level_rewards:
                lines.append((f"LEVEL REWARD:  {report.new_level_rewards[-1].label}", (255, 232, 130)))

            shown = lines[:5]
            card = pygame.Rect(cx - 390, 378, 780, 36 + len(shown) * 34)
            cs = pygame.Surface(card.size, pygame.SRCALPHA)
            pygame.draw.rect(cs, (14, 12, 32, 225), cs.get_rect(), border_radius=14)
            pygame.draw.rect(cs, (*accent, 235), cs.get_rect(), width=3, border_radius=14)
            surf.blit(cs, card.topleft)
            for i, (txt, col) in enumerate(shown):
                self.draw_text_shadow(surf, txt, self.f_sm, col, (cx, card.y + 32 + i * 32))

        hint = self.f_xs.render("PRESS SPACE / ENTER / CLICK TO CONTINUE", True, (215, 210, 235))
        surf.blit(hint, hint.get_rect(center=(cx, self.height - 36)))

    # -----------------------------------------------------------------------
    # 11. ANIMATED POST-MATCH REWARD SCREEN (XP animation + breakdown!)
    # -----------------------------------------------------------------------
    def draw_victory_screen(
        self,
        surf: pygame.Surface,
        winner: Fighter | None,
        p1: Fighter,
        p2: Fighter,
        match_duration: float,
        buttons: list[Button],
        elapsed: float = 0.0,
        p1_report: MatchRewardReport | None = None,
        p2_report: MatchRewardReport | None = None,
        anim_time: float = 2.0,
        progression: ProgressionManager | None = None,
    ) -> None:
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 6, 20, 186))
        surf.blit(ov, (0, 0))

        if winner is None:
            title, subtitle, col = "TIME UP — DRAW", "THE BATTLE RAGES ON.", (255, 224, 112)
        elif winner.char_id == "thor":
            title, subtitle, col = "THOR WINS", "GOD OF THUNDER PREVAILS.", (108, 232, 255)
        else:
            title, subtitle, col = "THANOS WINS", "THE MAD TITAN CONQUERS ALL.", (226, 118, 255)

        self.draw_metallic_title(surf, title, self.f_hero, (255, 255, 255), col, col, (self.width // 2, 74))
        mins, secs = int(match_duration) // 60, int(match_duration) % 60
        self.draw_text_shadow(surf, f"{subtitle}   •   DURATION {mins:02d}:{secs:02d}", self.f_sm, (255, 238, 172), (self.width // 2, 122))

        fill_p = max(0.0, min(1.0, (anim_time - 0.15) / 1.5))

        for side_idx, (f, rep, px) in enumerate(((p1, p1_report, 48), (p2, p2_report, 656))):
            panel = pygame.Rect(px, 148, 576, 398)
            accent = (96, 224, 255) if f.char_id == "thor" else (217, 70, 239)
            pygame.draw.rect(surf, (16, 14, 34), panel, border_radius=14)
            pygame.draw.rect(surf, accent if winner is f else (92, 82, 124), panel, width=3 if winner is f else 2, border_radius=14)

            # Header
            tag = f"P{f.player_id}{' (AI)' if f.is_ai else ''}  {f.display_name}"
            surf.blit(self.f_big.render(tag, True, accent), (panel.x + 20, panel.y + 14))
            badge_txt = "WINNER" if winner is f else ("DRAW" if winner is None else "DEFEATED")
            bt = self.f_xs.render(badge_txt, True, (255, 232, 96) if winner is f else (186, 178, 212))
            surf.blit(bt, bt.get_rect(right=panel.right - 20, top=panel.y + 22))

            # Animated XP Bar
            if rep is not None:
                shown_gain = int(round(rep.xp_gained * fill_p))
                if rep.leveled_up and fill_p > 0.65:
                    disp_lv = rep.new_level
                    disp_xp = rep.new_xp
                    disp_need = rep.new_xp_needed
                else:
                    disp_lv = rep.old_level
                    disp_need = max(1, rep.old_xp_needed)
                    disp_xp = min(disp_need, rep.old_xp + int(round(rep.xp_gained * min(1.0, fill_p * 1.4))))
                ratio = 1.0 if disp_need <= 0 else max(0.0, min(1.0, disp_xp / disp_need))
                surf.blit(self.f_sm.render(f"LEVEL {disp_lv}   (+{shown_gain:,} XP)", True, (255, 228, 112)), (panel.x + 20, panel.y + 54))
                self.draw_rank_badge(surf, disp_lv, (panel.right - 96, panel.y + 62), elapsed=elapsed)
                xb = pygame.Rect(panel.x + 20, panel.y + 84, panel.w - 40, 18)
                pygame.draw.rect(surf, (28, 20, 48), xb, border_radius=7)
                fw = int((xb.w - 2) * ratio)
                if fw > 0:
                    pygame.draw.rect(surf, accent, (xb.x + 1, xb.y + 1, fw, xb.h - 2), border_radius=6)
                pygame.draw.rect(surf, get_rank(disp_lv).border_color, xb, width=1, border_radius=7)
                xt = self.f_xs.render(f"{disp_xp:,} / {disp_need:,} XP" if disp_need > 0 else "MAX LEVEL", True, (255, 252, 244))
                surf.blit(xt, xt.get_rect(center=xb.center))

            # Match Stats Row
            st_line = f"DMG: {int(f.total_damage_dealt)}   •   HITS: {f.total_hits_landed}   •   COMBO: {f.highest_combo}   •   P.BLK: {f.perfect_blocks_count}   •   CRITS: {f.critical_hits_count}"
            surf.blit(self.f_xs.render(st_line, True, (220, 214, 242)), (panel.x + 20, panel.y + 112))

            # XP Breakdown
            pygame.draw.line(surf, (64, 54, 96), (panel.x + 20, panel.y + 134), (panel.right - 20, panel.y + 134), 1)
            surf.blit(self.f_xs.render("XP & BONUS BREAKDOWN", True, (255, 228, 112)), (panel.x + 20, panel.y + 142))
            if rep is not None and rep.breakdown:
                for i, (lbl, val) in enumerate(rep.breakdown[:6]):
                    y = panel.y + 166 + i * 21
                    surf.blit(self.f_xs.render(lbl, True, (218, 212, 238)), (panel.x + 24, y))
                    vs = self.f_xs.render(f"+{val} XP", True, (112, 240, 178) if "Bonus" not in lbl else (255, 228, 112))
                    surf.blit(vs, vs.get_rect(right=panel.right - 24, top=y))
                if rep.anti_farm_trimmed:
                    surf.blit(self.f_xs.render("(No combat XP: insufficient match activity)", True, (220, 128, 132)), (panel.x + 24, panel.y + 166))
            else:
                surf.blit(self.f_xs.render("No XP awarded for this match.", True, (162, 156, 190)), (panel.x + 24, panel.y + 168))

            # Unlocks earned strip
            pygame.draw.line(surf, (64, 54, 96), (panel.x + 20, panel.y + 300), (panel.right - 20, panel.y + 300), 1)
            unlock_msgs: list[tuple[str, tuple[int, int, int]]] = []
            if rep is not None:
                for ab in rep.unlocked_abilities:
                    unlock_msgs.append((f"ABILITY: {ab.name} (LV {ab.level})", accent))
                for cs in rep.new_cosmetics:
                    unlock_msgs.append((f"COSMETIC: {cs.name}", (238, 168, 255)))
                for ach in rep.new_achievements:
                    unlock_msgs.append((f"ACHIEVEMENT: {ach.name} (+{ach.xp_reward} XP)", (255, 228, 112)))
                for ch in rep.completed_challenges:
                    unlock_msgs.append((f"CHALLENGE: {ch.name}", (112, 240, 178)))
            if unlock_msgs:
                for i, (msg, mc) in enumerate(unlock_msgs[:3]):
                    surf.blit(self.f_xs.render(f"★  {msg}", True, mc), (panel.x + 22, panel.y + 312 + i * 24))
            else:
                surf.blit(self.f_xs.render("Keep fighting to unlock new abilities, cosmetics & ranks!", True, (158, 152, 188)), (panel.x + 22, panel.y + 332))

        for b in buttons:
            b.draw(surf, self.f_med, elapsed=elapsed)
