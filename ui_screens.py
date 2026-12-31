"""Premium Marvel-inspired UI: Main Menu, Char Select, Controls, Settings, Combat HUD, Victory."""
from __future__ import annotations

import math
import pygame
from fighters import Fighter


class Button:
    def __init__(self, rect: pygame.Rect, label: str, accent: tuple[int, int, int] = (182, 92, 255), action: str = "") -> None:
        self.rect = rect
        self.label = label
        self.accent = accent
        self.action = action
        self.hovered = False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font, selected: bool = False) -> None:
        active = self.hovered or selected
        bg = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        fill = (38, 26, 62, 232) if active else (16, 14, 30, 198)
        border = (*self.accent, 255) if active else (128, 112, 168, 175)
        pygame.draw.rect(bg, fill, bg.get_rect(), border_radius=10)
        pygame.draw.rect(bg, border, bg.get_rect(), width=3 if active else 2, border_radius=10)
        if active:
            pygame.draw.rect(bg, (*self.accent, 60), (4, 4, self.rect.w - 8, self.rect.h - 8), border_radius=7)
        surface.blit(bg, self.rect.topleft)
        txt = font.render(self.label, True, (255, 250, 240) if active else (218, 212, 238))
        surface.blit(txt, txt.get_rect(center=self.rect.center))


class UIManager:
    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = width
        self.height = height
        self.f_hero = pygame.font.Font(None, 86)
        self.f_title = pygame.font.Font(None, 56)
        self.f_big = pygame.font.Font(None, 42)
        self.f_med = pygame.font.Font(None, 30)
        self.f_sm = pygame.font.Font(None, 24)
        self.f_xs = pygame.font.Font(None, 20)

    def draw_text_shadow(self, surf: pygame.Surface, text: str, font: pygame.font.Font, color: tuple[int, int, int], center: tuple[int, int]) -> None:
        sh = font.render(text, True, (10, 6, 20))
        fg = font.render(text, True, color)
        surf.blit(sh, sh.get_rect(center=(center[0] + 3, center[1] + 4)))
        surf.blit(fg, fg.get_rect(center=center))

    def draw_letterbox(self, surf: pygame.Surface, height: int = 72) -> None:
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, self.width, height))
        pygame.draw.rect(surf, (0, 0, 0), (0, self.height - height, self.width, height))

    def build_menu_buttons(self) -> list[Button]:
        cx = self.width // 2
        return [
            Button(pygame.Rect(cx - 155, 305, 310, 56), "PLAY FIGHT", (217, 70, 239), "play"),
            Button(pygame.Rect(cx - 155, 375, 310, 48), "CHARACTER SELECT", (96, 224, 255), "char_select"),
            Button(pygame.Rect(cx - 155, 437, 310, 48), "CONTROLS", (253, 224, 71), "controls"),
            Button(pygame.Rect(cx - 155, 499, 310, 48), "SETTINGS", (168, 139, 250), "settings"),
            Button(pygame.Rect(cx - 155, 561, 310, 46), "CLASSIC PLATFORMER", (110, 230, 170), "platformer"),
        ]

    def draw_main_menu(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        portrait_thanos: pygame.Surface,
        portrait_thor: pygame.Surface,
        buttons: list[Button],
        elapsed: float,
        p2_is_ai: bool,
    ) -> None:
        # Subtle animated cosmic drift
        zoom = 1.04 + 0.03 * math.sin(elapsed * 0.25)
        bw, bh = int(self.width * zoom), int(self.height * zoom)
        bg_s = pygame.transform.smoothscale(space_bg, (bw, bh))
        ox = int((bw - self.width) * 0.5 + math.sin(elapsed * 0.22) * 18)
        oy = int((bh - self.height) * 0.5 + math.cos(elapsed * 0.18) * 10)
        surf.blit(bg_s, (-max(0, min(bw - self.width, ox)), -max(0, min(bh - self.height, oy))))

        # Dark atmospheric vignette
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 5, 20, 130))
        surf.blit(ov, (0, 0))

        # Character dramatic portrait cards on left & right
        t_bob = int(math.sin(elapsed * 1.9) * 8)
        th_bob = int(math.sin(elapsed * 1.9 + 1.5) * 8)
        pt = pygame.transform.scale(portrait_thanos, (210, 210))
        pth = pygame.transform.scale(portrait_thor, (210, 210))
        pt_glow = pygame.Surface((244, 244), pygame.SRCALPHA)
        pygame.draw.rect(pt_glow, (186, 62, 248, 85), pt_glow.get_rect(), border_radius=18)
        surf.blit(pt_glow, (93, 213 + t_bob))
        surf.blit(pt, (110, 230 + t_bob))
        self.draw_text_shadow(surf, "P1  THANOS", self.f_big, (238, 152, 255), (215, 470 + t_bob))
        p1_card = self.f_xs.render("A/D Move  W Jump  E Block  F/G Hit  R/T Spec  Q SNAP", True, (228, 198, 255))
        surf.blit(p1_card, p1_card.get_rect(center=(215, 502 + t_bob)))

        pth_glow = pygame.Surface((244, 244), pygame.SRCALPHA)
        pygame.draw.rect(pth_glow, (82, 214, 255, 85), pth_glow.get_rect(), border_radius=18)
        surf.blit(pth_glow, (self.width - 337, 213 + th_bob))
        surf.blit(pth, (self.width - 320, 230 + th_bob))
        self.draw_text_shadow(surf, "P2  THOR", self.f_big, (132, 242, 255), (self.width - 215, 470 + th_bob))
        p2_card = self.f_xs.render("Arrows Move  / Block  J/K Hit  L/I Spec  U THUNDER", True, (176, 242, 255))
        surf.blit(p2_card, p2_card.get_rect(center=(self.width - 215, 502 + th_bob)))

        # Hero title
        self.draw_text_shadow(surf, "THANOS", self.f_hero, (226, 118, 255), (self.width // 2 - 175, 132))
        self.draw_text_shadow(surf, "VS", self.f_title, (255, 224, 92), (self.width // 2, 136))
        self.draw_text_shadow(surf, "THOR", self.f_hero, (108, 232, 255), (self.width // 2 + 158, 132))
        self.draw_text_shadow(surf, "THE FATE OF THE UNIVERSE IS IN YOUR HANDS", self.f_sm, (222, 214, 245), (self.width // 2, 196))

        mode_badge = f"MODE: {'1P VS CPU AI' if p2_is_ai else '2P LOCAL VERSUS'}"
        self.draw_text_shadow(surf, mode_badge, self.f_xs, (255, 228, 112), (self.width // 2, 255))

        for b in buttons:
            b.draw(surf, self.f_med)

        # Tiny drifting stars/embers
        for i in range(28):
            px = (i * 97 + elapsed * (18 + i % 7 * 4)) % self.width
            py = (i * 53 - elapsed * (14 + i % 5 * 3)) % self.height
            col = (217, 110, 255) if i % 2 == 0 else (112, 230, 255)
            pygame.draw.circle(surf, col, (int(px), int(py)), 2)

        foot = self.f_xs.render("ENTER / CLICK TO SELECT  •  ESC TO QUIT/BACK  •  P2 CLASSIC PLATFORMER PRESERVED", True, (170, 162, 196))
        surf.blit(foot, foot.get_rect(center=(self.width // 2, self.height - 28)))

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
    ) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 185))
        surf.blit(ov, (0, 0))
        self.draw_text_shadow(surf, "CHARACTER SELECT", self.f_title, (255, 228, 112), (self.width // 2, 82))

        for side, pid, choice, x in [("P1", 1, p1_choice, 320), ("P2" if not p2_is_ai else "CPU AI", 2, p2_choice, 960)]:
            port = pygame.transform.scale(portrait_thanos if choice == "thanos" else portrait_thor, (220, 220))
            accent = (217, 70, 239) if choice == "thanos" else (96, 224, 255)
            box = pygame.Rect(x - 140, 150, 280, 320)
            pygame.draw.rect(surf, (22, 16, 40), box, border_radius=16)
            pygame.draw.rect(surf, accent, box, width=4, border_radius=16)
            surf.blit(port, (x - 110, 182))
            self.draw_text_shadow(surf, side, self.f_big, accent, (x, 128))
            self.draw_text_shadow(surf, choice.upper(), self.f_big, (255, 250, 240), (x, 434))
            desc = "HEAVY • GAUNTLET • SNAP" if choice == "thanos" else "FAST • MJÖLNIR • THUNDER"
            dtxt = self.f_xs.render(desc, True, (215, 210, 235))
            surf.blit(dtxt, dtxt.get_rect(center=(x, 492)))

        self.draw_text_shadow(surf, "VS", self.f_hero, (255, 224, 92), (self.width // 2, 310))
        for b in buttons:
            b.draw(surf, self.f_sm)

    def draw_controls_screen(self, surf: pygame.Surface, space_bg: pygame.Surface, back_btn: Button) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 210))
        surf.blit(ov, (0, 0))
        self.draw_text_shadow(surf, "CONTROLS", self.f_title, (255, 228, 112), (self.width // 2, 74))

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
                ("T", "Special 2 (Teleport / Grapple / Lightning)"),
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
                ("I / NUM4", "Special 2 (Teleport / Grapple / Lightning)"),
                ("U / NUM5", "ULTIMATE (When Meter 100%)"),
            ]),
        ]
        for title, col, cx, rows in cols:
            panel = pygame.Rect(cx - 260, 128, 520, 445)
            pygame.draw.rect(surf, (20, 16, 38), panel, border_radius=14)
            pygame.draw.rect(surf, col, panel, width=2, border_radius=14)
            self.draw_text_shadow(surf, title, self.f_big, col, (cx, 162))
            for idx, (k, desc) in enumerate(rows):
                y = 210 + idx * 35
                badge = pygame.Rect(panel.x + 24, y - 12, 138, 26)
                pygame.draw.rect(surf, (46, 34, 78), badge, border_radius=6)
                pygame.draw.rect(surf, col, badge, width=1, border_radius=6)
                kt = self.f_xs.render(k, True, (255, 250, 235))
                dt = self.f_sm.render(desc, True, (224, 220, 240))
                surf.blit(kt, kt.get_rect(center=badge.center))
                surf.blit(dt, (badge.right + 16, y - 10))

        foot = self.f_xs.render("SPACE / ENTER: Skip Intro  •  P / ESC: Pause  •  F11: Fullscreen", True, (195, 190, 220))
        surf.blit(foot, foot.get_rect(center=(self.width // 2, 598)))
        back_btn.draw(surf, self.f_med)

    def draw_settings_screen(
        self,
        surf: pygame.Surface,
        space_bg: pygame.Surface,
        settings: dict,
        buttons: list[Button],
    ) -> None:
        surf.blit(space_bg, (0, 0))
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((10, 6, 22, 212))
        surf.blit(ov, (0, 0))
        self.draw_text_shadow(surf, "SETTINGS", self.f_title, (255, 228, 112), (self.width // 2, 74))

        labels = [
            f"MASTER VOLUME:  {int(settings['master_vol'] * 100)}%",
            f"MUSIC VOLUME:  {int(settings['music_vol'] * 100)}%",
            f"COMBAT SFX VOLUME:  {int(settings['sfx_vol'] * 100)}%",
            f"CHARACTER VOICE:  {int(settings['voice_vol'] * 100)}%",
            f"ENVIRONMENT / AMBIENCE:  {int(settings['amb_vol'] * 100)}%",
            f"GRAPHICS QUALITY:  {settings['quality_name'].upper()}",
            f"SCREEN SHAKE:  {'ON' if settings['shake'] else 'OFF'}",
            f"CINEMATIC INTRO:  {'ON' if settings['cinematics'] else 'OFF'}",
            f"MUTE AUDIO:  {'MUTED' if settings['muted'] else 'ACTIVE'}",
            f"FULLSCREEN:  {'ON' if settings['fullscreen'] else 'OFF'}",
            "BACK TO MENU",
        ]
        for b, txt in zip(buttons, labels):
            b.label = txt
            b.draw(surf, self.f_xs)

    def draw_hud(
        self,
        surf: pygame.Surface,
        p1: Fighter,
        p2: Fighter,
        timer: float,
        elapsed: float,
    ) -> None:
        # Top dark backing strip
        bar_bg = pygame.Surface((self.width, 130), pygame.SRCALPHA)
        pygame.draw.rect(bar_bg, (8, 6, 20, 145), (0, 0, self.width, 122))
        surf.blit(bar_bg, (0, 0))

        # Center round timer
        t_box = pygame.Rect(self.width // 2 - 52, 16, 104, 72)
        pygame.draw.rect(surf, (18, 14, 34), t_box, border_radius=12)
        pygame.draw.rect(surf, (255, 224, 104), t_box, width=3, border_radius=12)
        t_val = max(0, int(math.ceil(timer)))
        t_col = (255, 92, 82) if t_val <= 15 else (255, 246, 212)
        self.draw_text_shadow(surf, f"{t_val:02d}", self.f_title, t_col, t_box.center)
        lbl = self.f_xs.render("ROUND 1", True, (205, 195, 232))
        surf.blit(lbl, lbl.get_rect(center=(self.width // 2, 102)))

        for f, is_left in ((p1, True), (p2, False)):
            self._draw_fighter_hud(surf, f, is_left, elapsed)

        # Low-HP screen vignette warning
        if min(p1.hp / p1.max_hp, p2.hp / p2.max_hp) <= 0.25 and p1.hp > 0 and p2.hp > 0:
            pulse = 0.5 + 0.5 * math.sin(elapsed * 9.0)
            warn = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            pygame.draw.rect(warn, (220, 28, 38, int(42 + 48 * pulse)), warn.get_rect(), width=18)
            surf.blit(warn, (0, 0))

        # Clear two-row keycap controls bar so both players can read every key name easily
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

        p1_is_thanos = p1.char_id == "thanos"
        p1_pairs = [
            ("A/D", "Move"),
            ("W", "Jump"),
            ("S", "Crouch"),
            ("E", "Block"),
            ("SHIFT", "Dodge"),
            ("F", "Punch" if p1_is_thanos else "Strike"),
            ("G", "Smash" if p1_is_thanos else "Slam"),
            ("R", "Blast" if p1_is_thanos else "Throw"),
            ("T", "Warp/Grab" if p1_is_thanos else "Bolt"),
            ("Q", "SNAP!" if p1_is_thanos else "THUNDER!"),
        ]
        p2_is_thanos = p2.char_id == "thanos"
        p2_pairs = [
            ("←/→", "Move"),
            ("↑", "Jump"),
            ("↓", "Crouch"),
            ("R-SHIFT /", "Block"),
            ("M", "Dodge"),
            ("J", "Punch" if p2_is_thanos else "Strike"),
            ("K", "Smash" if p2_is_thanos else "Slam"),
            ("L", "Blast" if p2_is_thanos else "Throw"),
            ("I", "Warp/Grab" if p2_is_thanos else "Bolt"),
            ("U", "SNAP!" if p2_is_thanos else "THUNDER!"),
        ]
        draw_key_row(self.height - 74, f"P1 {p1.display_name}", p1.accent_color, p1_pairs)
        p2_label = f"{'AI' if p2.is_ai else 'P2'} {p2.display_name}"
        draw_key_row(self.height - 44, p2_label, p2.accent_color, p2_pairs)

    def _draw_fighter_hud(self, surf: pygame.Surface, f: Fighter, is_left: bool, elapsed: float) -> None:
        port_size = 86
        px = 20 if is_left else self.width - 20 - port_size
        py = 18
        accent = f.accent_color
        # Portrait frame
        pygame.draw.rect(surf, (18, 14, 34), (px - 3, py - 3, port_size + 6, port_size + 6), border_radius=10)
        port = pygame.transform.scale(f.sprites.portrait, (port_size, port_size))
        surf.blit(port, (px, py))
        pygame.draw.rect(surf, accent if f.damage_flash <= 0 else (255, 68, 68), (px - 3, py - 3, port_size + 6, port_size + 6), width=3, border_radius=10)

        # Name + Player ID + HP %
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

        # Health Bar (trailing damage + red damage flash + critical pulse)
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

        # Energy / Ultimate meter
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

        # Compact Cooldown Indicators with clear key names!
        if f.player_id == 1:
            keys_map = ("G", "R", "T", "Q")
        else:
            keys_map = ("K", "L", "I", "U")
        names_map = ("SMASH", "BLAST", "WARP", "SNAP") if f.char_id == "thanos" else ("SLAM", "THROW", "BOLT", "ULT")
        cds = [
            (f"{keys_map[0]}:{names_map[0]}", f.heavy_cd <= 0),
            (f"{keys_map[1]}:{names_map[1]}", f.special1_cd <= 0),
            (f"{keys_map[2]}:{names_map[2]}", f.special2_cd <= 0),
            (f"{keys_map[3]}:{names_map[3]}", ult_ready),
        ]
        pill_w = 68
        gap = 4
        total_w = pill_w * 4 + gap * 3
        start_x = (bar_x + bar_w - total_w) if is_left else bar_x
        for i, (lbl, ready) in enumerate(cds):
            r = pygame.Rect(start_x + i * (pill_w + gap), 92, pill_w, 22)
            pygame.draw.rect(surf, accent if ready else (36, 30, 52), r, border_radius=5)
            pygame.draw.rect(surf, (255, 250, 240) if ready else (92, 82, 118), r, width=1, border_radius=5)
            lt = self.f_xs.render(lbl, True, (16, 10, 26) if ready else (150, 142, 175))
            surf.blit(lt, lt.get_rect(center=r.center))

        # Active combo counter
        if f.combo_count >= 2:
            cx = 165 if is_left else self.width - 165
            self.draw_text_shadow(surf, f"{f.combo_count} HIT", self.f_title, (255, 226, 86), (cx, 178))
            self.draw_text_shadow(surf, "COMBO", self.f_sm, accent, (cx, 212))

    def draw_victory_screen(
        self,
        surf: pygame.Surface,
        winner: Fighter | None,
        p1: Fighter,
        p2: Fighter,
        match_duration: float,
        buttons: list[Button],
    ) -> None:
        ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        ov.fill((8, 6, 20, 165))
        surf.blit(ov, (0, 0))

        if winner is None:
            title = "TIME UP — DRAW"
            subtitle = "THE BATTLE RAGES ON."
            col = (255, 224, 112)
        elif winner.char_id == "thor":
            title = "THOR WINS"
            subtitle = "GOD OF THUNDER PREVAILS."
            col = (108, 232, 255)
        else:
            title = "THANOS WINS"
            subtitle = "THE MAD TITAN CONQUERS ALL."
            col = (226, 118, 255)

        self.draw_text_shadow(surf, title, self.f_hero, col, (self.width // 2, 130))
        self.draw_text_shadow(surf, subtitle, self.f_big, (255, 238, 172), (self.width // 2, 188))

        # Match stats panel
        panel = pygame.Rect(self.width // 2 - 350, 240, 700, 248)
        pygame.draw.rect(surf, (18, 14, 34), panel, border_radius=14)
        pygame.draw.rect(surf, col, panel, width=3, border_radius=14)

        mins = int(match_duration) // 60
        secs = int(match_duration) % 60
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
            b.draw(surf, self.f_med)
