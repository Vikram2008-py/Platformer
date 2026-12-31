"""THANOS VS THOR — Cinematic 2-Player Fighting Game (with Classic Platformer Mode).

Built directly on pygame + pygbag async architecture for desktop & web static deployment.
"""
from __future__ import annotations

import asyncio
import math
import random
import pygame

from battlefield import Battlefield, FLOOR_Y
from engine_audio import AudioEngine
from engine_camera import CinematicCamera
from engine_fx import INFINITY_COLORS, RingEffect, VFXEngine
from fighters import Fighter, Projectile, STAGE_LEFT, STAGE_RIGHT
from platformer_mode import run_platformer_mode
from ui_screens import Button, UIManager

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
TARGET_FPS = 60
ROUND_DURATION = 99.0


def build_p1_controls(keys, just_down: set[int]) -> dict[str, bool | int]:
    move = (-1 if keys[pygame.K_a] else 0) + (1 if keys[pygame.K_d] else 0)
    return {
        "move": move,
        "jump": pygame.K_w in just_down,
        "crouch": bool(keys[pygame.K_s]),
        "block": bool(keys[pygame.K_e]),
        "dodge": pygame.K_LSHIFT in just_down,
        "light": pygame.K_f in just_down,
        "heavy": pygame.K_g in just_down,
        "special1": pygame.K_r in just_down,
        "special2": pygame.K_t in just_down,
        "ultimate": pygame.K_q in just_down,
    }


def build_p2_controls(keys, just_down: set[int]) -> dict[str, bool | int]:
    move = (-1 if keys[pygame.K_LEFT] else 0) + (1 if keys[pygame.K_RIGHT] else 0)
    kp1 = getattr(pygame, "K_KP1", -1)
    kp2 = getattr(pygame, "K_KP2", -1)
    kp3 = getattr(pygame, "K_KP3", -1)
    kp4 = getattr(pygame, "K_KP4", -1)
    kp5 = getattr(pygame, "K_KP5", -1)
    return {
        "move": move,
        "jump": pygame.K_UP in just_down,
        "crouch": bool(keys[pygame.K_DOWN]),
        "block": bool(keys[pygame.K_RSHIFT] or keys[pygame.K_SLASH]),
        "dodge": pygame.K_m in just_down,
        "light": (pygame.K_j in just_down) or (kp1 in just_down),
        "heavy": (pygame.K_k in just_down) or (kp2 in just_down),
        "special1": (pygame.K_l in just_down) or (kp3 in just_down),
        "special2": (pygame.K_i in just_down) or (kp4 in just_down),
        "ultimate": (pygame.K_u in just_down) or (kp5 in just_down),
    }


def set_display_mode(width: int, height: int, fullscreen: bool) -> tuple[pygame.Surface, bool]:
    """Open display in fullscreen (scaled to 1280x720) with safe fallback for web/headless."""
    if fullscreen:
        scaled_flag = getattr(pygame, "SCALED", 0)
        full_flag = getattr(pygame, "FULLSCREEN", 0)
        for flags in (full_flag | scaled_flag, full_flag):
            if flags == 0:
                continue
            try:
                return pygame.display.set_mode((width, height), flags), True
            except Exception:
                pass
    return pygame.display.set_mode((width, height)), False


async def main() -> None:
    pygame.init()
    screen, actual_fullscreen = set_display_mode(SCREEN_WIDTH, SCREEN_HEIGHT, fullscreen=True)
    pygame.display.set_caption("THANOS VS THOR — Cosmic Battle")
    world = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    audio = AudioEngine()
    vfx = VFXEngine()
    camera = CinematicCamera(SCREEN_WIDTH, SCREEN_HEIGHT)
    battlefield = Battlefield(SCREEN_WIDTH, SCREEN_HEIGHT)
    ui = UIManager(SCREEN_WIDTH, SCREEN_HEIGHT)

    # Settings state (5 independent audio buses + visual/display toggles)
    settings = {
        "master_vol": audio.master_volume,
        "music_vol": audio.music_volume,
        "sfx_vol": audio.sfx_volume,
        "voice_vol": audio.voice_volume,
        "amb_vol": audio.ambience_volume,
        "quality_name": "High",
        "quality": 1.0,
        "shake": True,
        "cinematics": True,
        "muted": False,
        "fullscreen": actual_fullscreen,
    }

    p1_choice = "thanos"
    p2_choice = "thor"
    p2_is_ai = False  # Both P1 and P2 are user-operated by default (toggleable in Character Select)

    # Cached portraits for menus
    portrait_thanos = pygame.image.load("assets/platformer/portrait_thanos.png").convert_alpha()
    portrait_thor = pygame.image.load("assets/platformer/portrait_thor.png").convert_alpha()

    # UI buttons
    menu_buttons = ui.build_menu_buttons()
    char_buttons = [
        Button(pygame.Rect(210, 528, 220, 44), "SWAP P1 FIGHTER", (217, 70, 239), "swap_p1"),
        Button(pygame.Rect(850, 528, 220, 44), "SWAP P2 FIGHTER", (96, 224, 255), "swap_p2"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 140, 528, 280, 44), "TOGGLE P2: AI / HUMAN", (253, 224, 71), "toggle_ai"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 145, 596, 290, 52), "START BATTLE", (217, 70, 239), "start"),
        Button(pygame.Rect(36, 36, 130, 42), "← BACK", (168, 139, 250), "back"),
    ]
    controls_back_btn = Button(pygame.Rect(SCREEN_WIDTH // 2 - 120, 628, 240, 48), "BACK TO MENU", (168, 139, 250), "back")
    settings_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 225, 118 + i * 50, 450, 42), "", (168, 139, 250), act)
        for i, act in enumerate(["master", "music", "sfx", "voice", "ambience", "quality", "shake", "cinematics", "mute", "fullscreen", "back"])
    ]
    victory_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 260, 535, 240, 54), "REMATCH", (217, 70, 239), "rematch"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 + 20, 535, 240, 54), "MAIN MENU", (96, 224, 255), "menu"),
    ]
    pause_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 300, 300, 52), "RESUME", (110, 230, 170), "resume"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 368, 300, 52), "RESTART MATCH", (253, 224, 71), "restart"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 436, 300, 52), "MAIN MENU", (217, 70, 239), "menu"),
    ]

    # Fighters & live combat state
    p1 = Fighter(1, p1_choice, 360.0, 1, is_ai=False)
    p2 = Fighter(2, p2_choice, 920.0, -1, is_ai=p2_is_ai)
    projectiles: list[Projectile] = []
    round_timer = ROUND_DURATION
    match_duration = 0.0
    winner: Fighter | None = None
    paused = False

    # Cinematic Intro state
    intro_time = 0.0
    intro_flags: set[str] = set()
    victory_timer = 0.0
    firework_timer = 0.0

    state = "MENU"  # MENU, CHAR_SELECT, CONTROLS, SETTINGS, INTRO, FIGHT, VICTORY
    elapsed = 0.0
    audio.play_music("intro")

    def apply_settings() -> None:
        audio.set_volume("master", settings["master_vol"])
        audio.set_volume("music", settings["music_vol"])
        audio.set_volume("sfx", settings["sfx_vol"])
        audio.set_volume("voice", settings["voice_vol"])
        audio.set_volume("ambience", settings["amb_vol"])
        if audio.muted != settings["muted"]:
            audio.toggle_mute()
        vfx.quality = settings["quality"]
        camera.shake_enabled = settings["shake"]

    def start_match(skip_intro: bool = False) -> None:
        nonlocal p1, p2, round_timer, match_duration, winner, paused, state, intro_time, victory_timer, firework_timer
        p1 = Fighter(1, p1_choice, 360.0, 1, is_ai=False)
        p2 = Fighter(2, p2_choice, 920.0, -1, is_ai=p2_is_ai)
        projectiles.clear()
        vfx.clear()
        battlefield.reset_props()
        camera.reset()
        round_timer = ROUND_DURATION
        match_duration = 0.0
        winner = None
        paused = False
        victory_timer = 0.0
        firework_timer = 0.0
        intro_time = 0.0
        intro_flags.clear()
        if skip_intro or not settings["cinematics"]:
            state = "FIGHT"
            audio.play_music("battle", fade_ms=300)
            vfx.spawn_callout("FIGHT!", 640, 290, (255, 224, 86), scale=1.9)
            audio.play_sfx("fight_horn", 0.9)
        else:
            state = "INTRO"
            audio.play_music("intro", fade_ms=300)

    def handle_settings_action(action: str) -> None:
        nonlocal screen, state
        if action in ("master", "music", "sfx", "voice", "ambience"):
            key_map = {"master": "master_vol", "music": "music_vol", "sfx": "sfx_vol", "voice": "voice_vol", "ambience": "amb_vol"}
            k = key_map[action]
            nxt = round(settings[k] + 0.2, 2)
            settings[k] = 0.0 if nxt > 1.05 else min(1.0, nxt)
        elif action == "quality":
            cycle = [("High", 1.0), ("Medium", 0.75), ("Low", 0.5)]
            idx = [c[0] for c in cycle].index(settings["quality_name"])
            settings["quality_name"], settings["quality"] = cycle[(idx + 1) % 3]
        elif action == "shake":
            settings["shake"] = not settings["shake"]
        elif action == "cinematics":
            settings["cinematics"] = not settings["cinematics"]
        elif action == "mute":
            settings["muted"] = not settings["muted"]
        elif action == "fullscreen":
            want_full = not settings["fullscreen"]
            screen, actual_full = set_display_mode(SCREEN_WIDTH, SCREEN_HEIGHT, fullscreen=want_full)
            settings["fullscreen"] = actual_full
        elif action == "back":
            state = "MENU"
        apply_settings()
        audio.play_sfx("ui_click", 0.7)

    def update_projectiles(dt: float, step: float) -> None:
        for pr in projectiles[:]:
            pr.life -= dt
            pr.hit_cooldown = max(0.0, pr.hit_cooldown - dt)
            owner = p1 if pr.owner_id == 1 else p2
            target = p2 if pr.owner_id == 1 else p1

            if pr.kind == "mjolnir":
                pr.rot += 760.0 * dt
                if pr.life < pr.max_life * 0.62:
                    pr.returning = True
                if pr.returning:
                    dx = owner.x - pr.x
                    dy = (owner.y - 58) - pr.y
                    dist = max(1.0, math.hypot(dx, dy))
                    pr.vx = (dx / dist) * 21.0
                    pr.vy = (dy / dist) * 21.0
                    if dist < 44:
                        owner.hammer_out = False
                        projectiles.remove(pr)
                        vfx.spawn_hit_sparks(owner.x + owner.facing * 26, owner.y - 58, (140, 240, 255), count=6, speed=4.0)
                        continue
                if random.random() < 0.7:
                    vfx.spawn_lightning(pr.x, pr.y, pr.x + random.uniform(-24, 24), pr.y + random.uniform(-24, 24), width=2, life=0.08, jitter=12)

            pr.x += pr.vx * step
            pr.y += pr.vy * step
            pr.trail.append((pr.x, pr.y))
            if len(pr.trail) > 8:
                pr.trail.pop(0)

            battlefield.damage_props_in_radius(pr.x, pr.y, pr.radius, pr.damage * 0.45 * dt * 10, vfx, audio)

            # Check hit against opponent
            pr_rect = pygame.Rect(int(pr.x - pr.radius), int(pr.y - pr.radius), int(pr.radius * 2), int(pr.radius * 2))
            if pr.hit_cooldown <= 0 and pr_rect.colliderect(target.hurtbox):
                kb_dir = 1 if pr.vx >= 0 else -1
                owner._deal_direct_hit(target, pr.damage, kb_dir * 9.5, -5.5, 0.42, pr.color, vfx, camera, audio, is_heavy=True)
                vfx.spawn_explosion(pr.x, pr.y, pr.color, radius=62, rock_count=4)
                if pr.kind == "mjolnir":
                    pr.returning = True
                    pr.hit_cooldown = 0.38
                    audio.play_sfx("hammer_hit", 0.9)
                else:
                    projectiles.remove(pr)
                    audio.play_sfx("explosion", 0.75)
                    continue

            if pr.life <= 0 or pr.x < -120 or pr.x > SCREEN_WIDTH + 120:
                if pr.kind == "mjolnir":
                    owner.hammer_out = False
                projectiles.remove(pr)

    def draw_projectiles(surf: pygame.Surface) -> None:
        for pr in projectiles:
            if len(pr.trail) >= 2:
                for i in range(len(pr.trail) - 1):
                    w = max(2, int(14 * (i + 1) / len(pr.trail)))
                    p1t = (round(pr.trail[i][0]), round(pr.trail[i][1]))
                    p2t = (round(pr.trail[i + 1][0]), round(pr.trail[i + 1][1]))
                    pygame.draw.line(surf, pr.color, p1t, p2t, w)
            if pr.kind == "mjolnir":
                owner = p1 if pr.owner_id == 1 else p2
                if owner.sprites.mjolnir is not None:
                    m_rot = pygame.transform.rotate(owner.sprites.mjolnir, pr.rot)
                    surf.blit(m_rot, m_rot.get_rect(center=(round(pr.x), round(pr.y))))
            else:
                glow = pygame.Surface((76, 76), pygame.SRCALPHA)
                pygame.draw.circle(glow, (*pr.color, 130), (38, 38), 34)
                pygame.draw.circle(glow, (255, 240, 255, 235), (38, 38), 16)
                surf.blit(glow, (round(pr.x - 38), round(pr.y - 38)))

    def update_and_draw_intro(dt: float, skip: bool) -> None:
        nonlocal intro_time, state
        if skip:
            start_match(skip_intro=True)
            return
        intro_time += dt
        t = intro_time
        battlefield.update(dt, elapsed, vfx, settings["quality"], audio=audio)
        vfx.update(dt, dt * 60.0, FLOOR_Y)

        if t < 3.6:
            # Space shattered planet sequence
            zoom = 1.0 + t * 0.08
            bw, bh = int(SCREEN_WIDTH * zoom), int(SCREEN_HEIGHT * zoom)
            sp = pygame.transform.smoothscale(battlefield.space_img, (bw, bh))
            screen.blit(sp, (-(bw - SCREEN_WIDTH) // 2, -(bh - SCREEN_HEIGHT) // 2))
            if t < 1.3:
                fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                fade.fill((0, 0, 0))
                fade.set_alpha(int(255 * (1.0 - t / 1.3)))
                screen.blit(fade, (0, 0))
            else:
                ui.draw_text_shadow(screen, "DEEP SPACE  •  EDGE OF THE COSMOS", ui.f_med, (220, 200, 255), (SCREEN_WIDTH // 2, 118))
            ui.draw_letterbox(screen, 72)
        else:
            # Battlefield dramatic entrances
            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, settings["quality"])
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)

            # Thanos entrance (3.6 - 6.6s)
            if t >= 3.6:
                if "portal" not in intro_flags:
                    intro_flags.add("portal")
                    audio.play_sfx("portal", 1.0)
                if t < 6.0:
                    prad = min(98.0, (t - 3.6) * 140.0) if t < 5.3 else max(0.0, (6.0 - t) * 140.0)
                    vfx.draw_portal(world, 340, 460, prad, elapsed)
                if t >= 4.2:
                    if "thanos_land" not in intro_flags:
                        intro_flags.add("thanos_land")
                        audio.play_sfx("ground_slam", 1.0)
                        vfx.spawn_explosion(360, FLOOR_Y - 12, (196, 62, 248), radius=110, rock_count=12)
                        vfx.spawn_crack(360, FLOOR_Y, span=140, color=(206, 72, 255))
                        camera.add_shake(14.0, 0.35)
                        camera.focus_point(360, FLOOR_Y - 68, zoom=1.42, duration=2.0)
                    drop_t = min(1.0, (t - 4.2) / 0.25)
                    p1.y = 280 + (FLOOR_Y - 280) * drop_t
                    p1.draw(world, elapsed)
                    if 4.4 < t < 6.6:
                        p1.glow_eyes = True

            # Thor entrance (6.6 - 9.4s)
            if t >= 6.6:
                if "thor_storm" not in intro_flags:
                    intro_flags.add("thor_storm")
                    audio.play_sfx("thunder", 1.0)
                    audio.play_sfx("lightning", 0.9)
                    battlefield.set_mood((12, 32, 68), 140.0, storm=1.0)
                    for i in range(5):
                        vfx.spawn_lightning(920 + (i - 2) * 45, 0, 920 + (i - 2) * 18, FLOOR_Y, color=(108, 232, 255), width=12 if i == 2 else 6, life=0.38)
                    vfx.spawn_explosion(920, FLOOR_Y - 14, (96, 224, 255), radius=140, rock_count=14)
                    vfx.spawn_crack(920, FLOOR_Y, span=160, color=(96, 224, 255))
                    camera.add_shake(16.0, 0.38)
                    camera.focus_point(920, FLOOR_Y - 68, zoom=1.42, duration=2.1)
                p2.y = FLOOR_Y
                p2.glow_eyes = True
                p2.draw(world, elapsed)

            vfx.draw_over(world, 0, 0)
            camera.update(dt)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            ui.draw_letterbox(screen, 64)

            if 4.4 <= t < 6.6:
                ui.draw_text_shadow(screen, "THANOS", ui.f_hero, (226, 118, 255), (SCREEN_WIDTH // 2, 165))
                ui.draw_text_shadow(screen, "THE MAD TITAN", ui.f_med, (255, 224, 120), (SCREEN_WIDTH // 2, 218))
            elif 6.6 <= t < 9.3:
                ui.draw_text_shadow(screen, "THOR", ui.f_hero, (108, 232, 255), (SCREEN_WIDTH // 2, 165))
                ui.draw_text_shadow(screen, "GOD OF THUNDER", ui.f_med, (220, 248, 255), (SCREEN_WIDTH // 2, 218))
            elif 9.3 <= t < 11.6:
                if "clash_title" not in intro_flags:
                    intro_flags.add("clash_title")
                    camera.focus_point(640, FLOOR_Y - 64, zoom=1.08, duration=1.8)
                    audio.play_music("battle", fade_ms=400)
                ui.draw_text_shadow(screen, "THANOS VS THOR", ui.f_hero, (255, 230, 108), (SCREEN_WIDTH // 2, 200))
                ui.draw_text_shadow(screen, "THE FATE OF THE UNIVERSE IS IN YOUR HANDS.", ui.f_med, (240, 235, 255), (SCREEN_WIDTH // 2, 260))
            elif 11.6 <= t < 14.8:
                sec = int(t - 11.6)
                labels = ["3", "2", "1", "FIGHT!"]
                tag = labels[min(3, sec)]
                if f"cd_{sec}" not in intro_flags:
                    intro_flags.add(f"cd_{sec}")
                    audio.play_sfx("fight_horn" if sec >= 3 else "countdown_beep", 0.95)
                    if sec >= 3:
                        vfx.flash((255, 235, 160), 140)
                ui.draw_text_shadow(screen, tag, ui.f_hero, (255, 224, 78) if sec >= 3 else (255, 250, 240), (SCREEN_WIDTH // 2, 310))

        skip_lbl = ui.f_xs.render("PRESS SPACE / ENTER / CLICK TO SKIP", True, (215, 210, 235))
        screen.blit(skip_lbl, skip_lbl.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 28)))
        if t >= 14.8:
            p1.glow_eyes = False
            p2.glow_eyes = False
            camera.cinematic_override = False
            state = "FIGHT"

    # Main game loop
    running = True
    while running:
        raw_dt = min(0.035, clock.tick(TARGET_FPS) / 1000.0)
        elapsed += raw_dt
        just_down: set[int] = set()
        clicked_pos: tuple[int, int] | None = None
        mouse_pos = pygame.mouse.get_pos()

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                audio.unlock()
                just_down.add(ev.key)
                if ev.key == pygame.K_F11:
                    handle_settings_action("fullscreen")
                elif ev.key in (pygame.K_p, pygame.K_ESCAPE):
                    if state == "FIGHT":
                        paused = not paused
                        audio.play_sfx("ui_click", 0.6)
                    elif state in ("CHAR_SELECT", "CONTROLS", "SETTINGS"):
                        state = "MENU"
                        audio.play_sfx("ui_click", 0.6)
                    elif state == "INTRO":
                        start_match(skip_intro=True)
                    elif state == "VICTORY":
                        state = "MENU"
                        audio.play_music("intro")
                    elif state == "MENU" and ev.key == pygame.K_ESCAPE:
                        running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                audio.unlock()
                clicked_pos = ev.pos

        # Real-time audio engine tick (delayed layers, duck recovery, dynamic ambience mix)
        audio.listener_x = camera.cx
        if state == "MENU":
            audio.set_ambience_mix(wind=0.22, storm=0.05, fire=0.0, cosmic=0.32)
        elif state == "INTRO":
            audio.set_ambience_mix(wind=0.35, storm=0.65 if intro_time >= 6.6 else 0.15, fire=0.25 if intro_time >= 3.6 else 0.0, cosmic=0.45)
        elif state == "FIGHT" and not paused:
            close_duck = 0.55 if camera.cinematic_override else 1.0
            audio.set_ambience_mix(
                wind=0.32 * close_duck,
                storm=(0.22 + battlefield.storm_intensity * 0.72) * close_duck,
                fire=0.28 * close_duck,
                cosmic=(0.24 + (0.38 if (p1.state == "ultimate" or p2.state == "ultimate") else 0.0)) * close_duck,
            )
            # Dynamic music intensity escalation when either fighter is below 40% HP
            min_hp_pct = min(p1.hp / p1.max_hp, p2.hp / p2.max_hp)
            if p1.state != "ultimate" and p2.state != "ultimate":
                want_track = "intense" if min_hp_pct <= 0.40 else "battle"
                if audio.current_track != want_track:
                    audio.play_music(want_track, fade_ms=800)
        elif state == "VICTORY":
            audio.set_ambience_mix(wind=0.12, storm=0.0, fire=0.08, cosmic=0.12)
        else:
            audio.set_ambience_mix(wind=0.14, storm=0.05, fire=0.0, cosmic=0.18)

        # Thanos vibrating Energy Shield hum while blocking
        shield_f = p1 if (state == "FIGHT" and not paused and p1.blocking and p1.char_id == "thanos") else (p2 if (state == "FIGHT" and not paused and p2.blocking and p2.char_id == "thanos") else None)
        audio.set_shield_hum(shield_f is not None, shield_f.x if shield_f is not None else 640.0)
        audio.update(raw_dt)

        keys = pygame.key.get_pressed()

        # ---------------- STATE: MENU ----------------
        if state == "MENU":
            for b in menu_buttons:
                b.hovered = b.rect.collidepoint(mouse_pos)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    audio.play_sfx("ui_click", 0.75)
                    if b.action == "play":
                        start_match(skip_intro=False)
                    elif b.action == "char_select":
                        state = "CHAR_SELECT"
                    elif b.action == "controls":
                        state = "CONTROLS"
                    elif b.action == "settings":
                        state = "SETTINGS"
                    elif b.action == "platformer":
                        await run_platformer_mode(screen, clock, audio)
                        audio.play_music("intro")
                        break
            if pygame.K_RETURN in just_down:
                audio.play_sfx("ui_click", 0.75)
                start_match(skip_intro=False)
            ui.draw_main_menu(screen, battlefield.space_img, portrait_thanos, portrait_thor, menu_buttons, elapsed, p2_is_ai)

        # ---------------- STATE: CHAR_SELECT ----------------
        elif state == "CHAR_SELECT":
            for b in char_buttons:
                b.hovered = b.rect.collidepoint(mouse_pos)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    audio.play_sfx("ui_click", 0.75)
                    if b.action == "swap_p1":
                        p1_choice = "thor" if p1_choice == "thanos" else "thanos"
                    elif b.action == "swap_p2":
                        p2_choice = "thor" if p2_choice == "thanos" else "thanos"
                    elif b.action == "toggle_ai":
                        p2_is_ai = not p2_is_ai
                    elif b.action == "start":
                        start_match(skip_intro=False)
                    elif b.action == "back":
                        state = "MENU"
            ui.draw_char_select(screen, battlefield.space_img, p1_choice, p2_choice, p2_is_ai, portrait_thanos, portrait_thor, char_buttons)

        # ---------------- STATE: CONTROLS ----------------
        elif state == "CONTROLS":
            controls_back_btn.hovered = controls_back_btn.rect.collidepoint(mouse_pos)
            if clicked_pos and controls_back_btn.rect.collidepoint(clicked_pos):
                audio.play_sfx("ui_click", 0.7)
                state = "MENU"
            ui.draw_controls_screen(screen, battlefield.space_img, controls_back_btn)

        # ---------------- STATE: SETTINGS ----------------
        elif state == "SETTINGS":
            for b in settings_buttons:
                b.hovered = b.rect.collidepoint(mouse_pos)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    handle_settings_action(b.action)
            ui.draw_settings_screen(screen, battlefield.space_img, settings, settings_buttons)

        # ---------------- STATE: INTRO ----------------
        elif state == "INTRO":
            skip = (pygame.K_SPACE in just_down) or (pygame.K_RETURN in just_down) or (clicked_pos is not None)
            update_and_draw_intro(raw_dt, skip)

        # ---------------- STATE: FIGHT ----------------
        elif state == "FIGHT":
            if not paused:
                sim_dt = camera.effective_dt(raw_dt)
                step = sim_dt * 60.0
                if sim_dt > 0:
                    round_timer = max(0.0, round_timer - sim_dt)
                    match_duration += sim_dt
                    p1_ctrl = build_p1_controls(keys, just_down)
                    p2_ctrl = {} if p2.is_ai else build_p2_controls(keys, just_down)

                    p1.update(sim_dt, step, elapsed, p1_ctrl, p2, projectiles, battlefield, vfx, camera, audio)
                    p2.update(sim_dt, step, elapsed, p2_ctrl, p1, projectiles, battlefield, vfx, camera, audio)

                    # Keep fighters separated cleanly when standing side-by-side
                    if abs(p1.y - p2.y) < 92 and abs(p1.x - p2.x) < 62 and p1.state != "dodge" and p2.state != "dodge":
                        push = (62 - abs(p1.x - p2.x)) * 0.5
                        if p1.x <= p2.x:
                            p1.x = max(STAGE_LEFT, p1.x - push)
                            p2.x = min(STAGE_RIGHT, p2.x + push)
                        else:
                            p1.x = min(STAGE_RIGHT, p1.x + push)
                            p2.x = max(STAGE_LEFT, p2.x - push)

                    update_projectiles(sim_dt, step)
                    battlefield.update(sim_dt, elapsed, vfx, settings["quality"], audio=audio)
                    vfx.update(sim_dt, step, FLOOR_Y)

                    # Check KO or Time Up
                    if p1.hp <= 0 or p2.hp <= 0 or round_timer <= 0:
                        if p1.hp > p2.hp:
                            winner = p1
                            p1.state = "victory"
                            p2.state = "defeat"
                        elif p2.hp > p1.hp:
                            winner = p2
                            p2.state = "victory"
                            p1.state = "defeat"
                        else:
                            winner = None
                        state = "VICTORY"
                        victory_timer = 0.0
                        if winner is not None:
                            audio.play_music("victory", fade_ms=500)
                            audio.play_event("interface/ult_ready", x=winner.x, bus="sfx", volume=0.9, priority=5)
                            camera.focus_point(winner.x, winner.y - 68, zoom=1.36, duration=3.0)
                        else:
                            audio.play_music("defeat", fade_ms=500)
                            audio.play_event("thanos/reactions/ko_fall", x=640.0, bus="voice", volume=0.9, priority=5)

                camera.track_fighters(p1.x, p1.y, p2.x, p2.y)
                camera.update(raw_dt)

            # Render combat scene through cinematic camera
            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, settings["quality"])
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)
            p1.draw(world, elapsed)
            p2.draw(world, elapsed)
            draw_projectiles(world)
            vfx.draw_over(world, 0, 0)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            ui.draw_hud(screen, p1, p2, round_timer, elapsed)

            if paused:
                pov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                pov.fill((8, 6, 20, 178))
                screen.blit(pov, (0, 0))
                ui.draw_text_shadow(screen, "PAUSED", ui.f_hero, (255, 228, 112), (SCREEN_WIDTH // 2, 220))
                for b in pause_buttons:
                    b.hovered = b.rect.collidepoint(mouse_pos)
                    if clicked_pos and b.rect.collidepoint(clicked_pos):
                        audio.play_sfx("ui_click", 0.75)
                        if b.action == "resume":
                            paused = False
                        elif b.action == "restart":
                            start_match(skip_intro=True)
                        elif b.action == "menu":
                            paused = False
                            state = "MENU"
                            audio.play_music("intro")
                    b.draw(screen, ui.f_med)

        # ---------------- STATE: VICTORY ----------------
        elif state == "VICTORY":
            victory_timer += raw_dt
            firework_timer -= raw_dt
            sim_dt = camera.effective_dt(raw_dt)
            if sim_dt > 0:
                p1.update(sim_dt, sim_dt * 60.0, elapsed, {}, p2, projectiles, battlefield, vfx, camera, audio)
                p2.update(sim_dt, sim_dt * 60.0, elapsed, {}, p1, projectiles, battlefield, vfx, camera, audio)
                battlefield.update(sim_dt, elapsed, vfx, settings["quality"], audio=audio)
                vfx.update(sim_dt, sim_dt * 60.0, FLOOR_Y)
            if firework_timer <= 0:
                firework_timer = 0.55
                vfx.spawn_fireworks(random.uniform(180, SCREEN_WIDTH - 180), random.uniform(110, 320))
            camera.update(raw_dt)

            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, settings["quality"])
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)
            p1.draw(world, elapsed)
            p2.draw(world, elapsed)
            vfx.draw_over(world, 0, 0)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)

            if victory_timer > 0.9:
                for b in victory_buttons:
                    b.hovered = b.rect.collidepoint(mouse_pos)
                    if clicked_pos and b.rect.collidepoint(clicked_pos):
                        audio.play_sfx("ui_click", 0.75)
                        if b.action == "rematch":
                            start_match(skip_intro=True)
                        elif b.action == "menu":
                            state = "MENU"
                            audio.play_music("intro")
                ui.draw_victory_screen(screen, winner, p1, p2, match_duration, victory_buttons)

        pygame.display.update()
        await asyncio.sleep(0)

    audio.dispose()
    pygame.quit()


asyncio.run(main())
