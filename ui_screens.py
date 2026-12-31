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
            Button(pygame.Rect(cx - 170, 314, 340, 58), "PLAY NOW", (253, 224, 71), "play", primary=True),
            Button(pygame.Rect(cx - 155, 386, 310, 48), "CHARACTER SELECT", (96, 224, 255), "char_select"),
            Button(pygame.Rect(cx - 155, 446, 310, 48), "GAME MODES", (217, 70, 239), "modes"),
            Button(pygame.Rect(cx - 155, 506, 310, 48), "HOW TO PLAY", (168, 139, 250), "controls"),
            Button(pygame.Rect(cx - 155, 566, 310, 48), "SETTINGS", (148, 163, 184), "settings"),
        ]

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
        tx, ty = 225, 560 + th_bob
        thor_big = pygame.transform.scale(thor_sprite, (255, 255))
        # Contact shadow
        sh = pygame.Surface((190, 36), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (8, 4, 20, 175), sh.get_rect())
        surf.blit(sh, sh.get_rect(center=(tx, 578)))
        # Blue-white aura + lightning crackle
        aura_t = pygame.Surface((310, 310), pygame.SRCALPHA)
        pygame.draw.circle(aura_t, (64, 212, 255, 48), (155, 155), 140)
        surf.blit(aura_t, aura_t.get_rect(center=(tx, ty - 120)))
        surf.blit(thor_big, thor_big.get_rect(midbottom=(tx, ty)))
        if mjolnir_sprite is not None:
            mj = pygame.transform.scale(mjolnir_sprite, (94, 94))
            mj_rot = pygame.transform.rotate(mj, -18 + math.sin(elapsed * 3.0) * 6)
            surf.blit(mj_rot, mj_rot.get_rect(center=(tx + 96, ty - 118)))
        if not reduced_vfx and int(elapsed * 8) % 3 == 0:
            lpts = [(tx - 60, ty - 250), (tx - 24, ty - 190), (tx - 48, ty - 140), (tx + 12, ty - 75)]
            pygame.draw.lines(surf, (96, 224, 255), False, lpts, 5)
            pygame.draw.lines(surf, (240, 252, 255), False, lpts, 2)
        self.draw_metallic_title(surf, "THOR", self.f_big, (255, 255, 255), (96, 224, 255), (56, 189, 248), (tx, 616))
        p1_hint = self.f_xs.render("GOD OF THUNDER", True, (172, 238, 255))
        surf.blit(p1_hint, p1_hint.get_rect(center=(tx, 646)))

        # ---- RIGHT SHOWCASE: THANOS ----
        tn_bob = int(math.sin(elapsed * 1.85 + 1.4) * (2 if reduced_vfx else 8))
        nx, ny = self.width - 225, 560 + tn_bob
        thanos_big = pygame.transform.scale(pygame.transform.flip(thanos_sprite, True, False), (262, 262))
        surf.blit(sh, sh.get_rect(center=(nx, 578)))
        aura_n = pygame.Surface((320, 320), pygame.SRCALPHA)
        pygame.draw.circle(aura_n, (206, 72, 255, 54), (160, 160), 146)
        surf.blit(aura_n, aura_n.get_rect(center=(nx, ny - 125)))
        surf.blit(thanos_big, thanos_big.get_rect(midbottom=(nx, ny)))
        # Orbiting 6 Infinity Stones around Thanos
        if not reduced_vfx:
            for i, sc in enumerate(INFINITY_COLORS):
                ang = elapsed * 2.1 + i * (6.283 / 6.0)
                sx = nx + math.cos(ang) * 116
                sy = ny - 135 + math.sin(ang) * 58
                pygame.draw.circle(surf, sc, (int(sx), int(sy)), 7)
                pygame.draw.circle(surf, (255, 255, 242), (int(sx), int(sy)), 3)
        self.draw_metallic_title(surf, "THANOS", self.f_big, (255, 224, 255), (168, 62, 245), (217, 70, 239), (nx, 616))
        p2_hint = self.f_xs.render("THE MAD TITAN", True, (232, 178, 255))
        surf.blit(p2_hint, p2_hint.get_rect(center=(nx, 646)))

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
        mp = pygame.Rect(cx - 150, 238, 300, 30)
        mp_s = pygame.Surface(mp.size, pygame.SRCALPHA)
        pygame.draw.rect(mp_s, (18, 14, 34, 210), mp_s.get_rect(), border_radius=15)
        pygame.draw.rect(mp_s, (253, 224, 71, 185), mp_s.get_rect(), width=1, border_radius=15)
        surf.blit(mp_s, mp.topleft)
        mt = self.f_xs.render(f"ACTIVE MODE:  {mode_label}", True, (255, 232, 118))
        surf.blit(mt, mt.get_rect(center=mp.center))

        for b in buttons:
            b.draw(surf, self.f_med, elapsed=elapsed)

        foot = self.f_xs.render("CLICK / ENTER TO LAUNCH   •   F11 FULLSCREEN   •   ESC QUIT", True, (188, 182, 218))
        surf.blit(foot, foot.get_rect(center=(cx, self.height - 26)))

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
            self.draw_metallic_title(surf, title, self.f_big, (255, 255, 255), accent, accent, (x, 412))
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
        tag = f"P{f.player_id}{' (AI)' if f.is_ai else ''}  {f.display_name}"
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
        cds = [
            (f"{keys_map[0]}:{names_map[0]}", f.heavy_cd <= 0),
            (f"{keys_map[1]}:{names_map[1]}", f.special1_cd <= 0),
            (f"{keys_map[2]}:{names_map[2]}", f.special2_cd <= 0),
            (f"{keys_map[3]}:{names_map[3]}", ult_ready),
        ]
        pill_w, gap = 68, 4
        total_w = pill_w * 4 + gap * 3
        start_x = (bar_x + bar_w - total_w) if is_left else bar_x
        for i, (lbl, ready) in enumerate(cds):
            r = pygame.Rect(start_x + i * (pill_w + gap), 92, pill_w, 22)
            pygame.draw.rect(surf, accent if ready else (36, 30, 52), r, border_radius=5)
            pygame.draw.rect(surf, (255, 250, 240) if ready else (92, 82, 118), r, width=1, border_radius=5)
            lt = self.f_xs.render(lbl, True, (16, 10, 26) if ready else (150, 142, 175))
            surf.blit(lt, lt.get_rect(center=r.center))

        if f.combo_count >= 2:
            cx = 165 if is_left else self.width - 165
            self.draw_text_shadow(surf, f"{f.combo_count} HIT", self.f_title, (255, 226, 86), (cx, 178))
            self.draw_text_shadow(surf, "COMBO", self.f_sm, accent, (cx, 212))

    # -----------------------------------------------------------------------
    # 9. VICTORY / DEFEAT STATS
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
    ) -> None:
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 6, 20, 168))
        surf.blit(ov, (0, 0))

        if winner is None:
            title, subtitle, col = "TIME UP — DRAW", "THE BATTLE RAGES ON.", (255, 224, 112)
        elif winner.char_id == "thor":
            title, subtitle, col = "THOR WINS", "GOD OF THUNDER PREVAILS.", (108, 232, 255)
        else:
            title, subtitle, col = "THANOS WINS", "THE MAD TITAN CONQUERS ALL.", (226, 118, 255)

        self.draw_metallic_title(surf, title, self.f_hero, (255, 255, 255), col, col, (self.width // 2, 130))
        self.draw_text_shadow(surf, subtitle, self.f_big, (255, 238, 172), (self.width // 2, 188))

        panel = pygame.Rect(self.width // 2 - 350, 240, 700, 248)
        pygame.draw.rect(surf, (18, 14, 34), panel, border_radius=14)
        pygame.draw.rect(surf, col, panel, width=3, border_radius=14)

        mins, secs = int(match_duration) // 60, int(match_duration) % 60
        header = self.f_med.render(f"MATCH DURATION:  {mins:02d}:{secs:02d}", True, (255, 228, 120))
        surf.blit(header, header.get_rect(center=(self.width // 2, 274)))

        rows = [
            ("STAT", f"P1 {p1.display_name}", f"P2 {p2.display_name}"),
            ("TOTAL DAMAGE", f"{int(p1.total_damage_dealt)}", f"{int(p2.total_damage_dealt)}"),
            ("TOTAL HITS", f"{p1.total_hits_landed}", f"{p2.total_hits_landed}"),
            ("HIGHEST COMBO", f"{p1.highest_combo}", f"{p2.highest_combo}"),
            ("REMAINING HP", f"{int(p1.hp)}/{int(p1.max_hp)}", f"{int(p2.hp)}/{int(p2.max_hp)}"),
            ("SCORE", f"{int(p1.total_damage_dealt * 10 + p1.highest_combo * 250)}", f"{int(p2.total_damage_dealt * 10 + p2.highest_combo * 250)}"),
        ]
        for i, (k, v1, v2) in enumerate(rows):
            y = 312 + i * 28
            c = (255, 228, 112) if i == 0 else (225, 220, 245)
            surf.blit(self.f_sm.render(k, True, c), (panel.x + 36, y))
            surf.blit(self.f_sm.render(v1, True, (230, 150, 255) if i > 0 else c), (panel.x + 300, y))
            surf.blit(self.f_sm.render(v2, True, (112, 232, 255) if i > 0 else c), (panel.x + 510, y))

        for b in buttons:
            b.draw(surf, self.f_med, elapsed=elapsed)
