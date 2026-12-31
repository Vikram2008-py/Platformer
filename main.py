"""THOR VS THANOS — AAA Cinematic 2-Player Fighting Game (with Classic Platformer Mode).

Experience flow:
  LOADING -> TITLE_REVEAL -> MENU (Full-screen Character Showcase)
  -> CHARACTER SELECT / GAME MODES / HOW TO PLAY / SETTINGS
  -> CINEMATIC BATTLEFIELD INTRO -> FIGHT -> VICTORY / REMATCH
"""
from __future__ import annotations

import asyncio
import math
import random
import sys
import uuid
from pathlib import Path
import pygame

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"

from battlefield import Battlefield, FLOOR_Y
from engine_audio import AudioEngine
from engine_camera import CinematicCamera
from engine_fx import INFINITY_COLORS, Particle, RingEffect, VFXEngine
from fighters import Fighter, Projectile, STAGE_LEFT, STAGE_RIGHT
from platformer_mode import run_platformer_mode
from progression import MatchRewardReport, ProgressionManager
from ui_screens import Button, UIManager

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
TARGET_FPS = 60
ROUND_DURATION = 99.0

LOADING_MESSAGES = [
    "INITIALIZING BATTLEFIELD...",
    "SUMMONING THE GOD OF THUNDER...",
    "ACTIVATING THE INFINITY GAUNTLET...",
    "PREPARING FOR COMBAT...",
]

RESOLUTION_PRESETS = [
    ("1280x720 (HD)", 1280, 720),
    ("1920x1080 (FHD)", 1920, 1080),
    ("1024x576 (Compact)", 1024, 576),
]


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
    """Open display in fullscreen on desktop; on Web/Emscripten use windowed canvas (already 100% viewport)."""
    if fullscreen and sys.platform != "emscripten":
        scaled_flag = getattr(pygame, "SCALED", 0)
        full_flag = getattr(pygame, "FULLSCREEN", 0)
        for flags in (full_flag | scaled_flag, full_flag):
            if flags == 0:
                continue
            try:
                return pygame.display.set_mode((width, height), flags), True
            except Exception:
                pass
    return pygame.display.set_mode((width, height)), (sys.platform == "emscripten")


async def main() -> None:
    pygame.init()
    screen, actual_fullscreen = set_display_mode(SCREEN_WIDTH, SCREEN_HEIGHT, fullscreen=True)
    pygame.display.set_caption("THOR VS THANOS — Cosmic Battle")
    world = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    ui = UIManager(SCREEN_WIDTH, SCREEN_HEIGHT)
    space_preload = pygame.transform.smoothscale(
        pygame.image.load(str(ASSETS_DIR / "space_planet.png")).convert(),
        (SCREEN_WIDTH, SCREEN_HEIGHT),
    )

    # Boot sequentially through real asset initialization during cinematic LOADING screen
    audio = None
    vfx = None
    camera = None
    battlefield = None
    portrait_thanos = None
    portrait_thor = None
    thor_showcase = None
    thanos_showcase = None
    mjolnir_showcase = None

    boot_step = 0
    boot_progress = 0.0
    boot_timer = 0.0
    elapsed = 0.0

    def run_boot_step(step_idx: int) -> None:
        nonlocal audio, vfx, camera, battlefield, portrait_thanos, portrait_thor, thor_showcase, thanos_showcase, mjolnir_showcase
        if step_idx == 0:
            battlefield = Battlefield(SCREEN_WIDTH, SCREEN_HEIGHT)
        elif step_idx == 1:
            thor_showcase = pygame.image.load(str(ASSETS_DIR / "thor_idle.png")).convert_alpha()
            mjolnir_showcase = pygame.image.load(str(ASSETS_DIR / "mjolnir.png")).convert_alpha()
            portrait_thor = pygame.image.load(str(ASSETS_DIR / "portrait_thor.png")).convert_alpha()
        elif step_idx == 2:
            thanos_showcase = pygame.image.load(str(ASSETS_DIR / "character.png")).convert_alpha()
            portrait_thanos = pygame.image.load(str(ASSETS_DIR / "portrait_thanos.png")).convert_alpha()
        elif step_idx == 3:
            vfx = VFXEngine()
            camera = CinematicCamera(SCREEN_WIDTH, SCREEN_HEIGHT)
            audio = AudioEngine()
            audio.play_music("intro")

    # Fast cinematic loading screen (waits until all essential assets are ready)
    while boot_step < 4 or boot_progress < 1.0:
        dt = min(0.05, clock.tick(TARGET_FPS) / 1000.0)
        elapsed += dt
        boot_timer += dt
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                return
        if boot_step < 4 and boot_timer >= boot_step * 0.28:
            run_boot_step(boot_step)
            boot_step += 1
        target_p = boot_step / 4.0
        boot_progress += (target_p - boot_progress) * min(1.0, dt * 6.0)
        if boot_step >= 4 and boot_timer >= 1.45:
            boot_progress = 1.0
        msg_idx = min(len(LOADING_MESSAGES) - 1, int(boot_progress * len(LOADING_MESSAGES)))
        ui.draw_loading_screen(screen, space_preload, boot_progress, LOADING_MESSAGES[msg_idx], elapsed)
        pygame.display.update()
        await asyncio.sleep(0)

    assert audio is not None and vfx is not None and camera is not None and battlefield is not None

    # Settings state (all connected to live game systems)
    res_idx = 0
    settings = {
        "master_vol": audio.master_volume,
        "music_vol": audio.music_volume,
        "sfx_vol": audio.sfx_volume,
        "voice_vol": audio.voice_volume,
        "amb_vol": audio.ambience_volume,
        "quality_name": "High",
        "quality": 1.0,
        "res_label": RESOLUTION_PRESETS[res_idx][0],
        "shake": True,
        "reduced_vfx": False,
        "cinematics": True,
        "muted": False,
        "fullscreen": actual_fullscreen,
    }

    # Default P1 = THOR (left), P2 = THANOS (right), BOTH user-operated!
    p1_choice = "thor"
    p2_choice = "thanos"
    active_mode_id = "local_2p"  # local_2p, vs_ai, practice
    p2_is_ai = False
    practice_mode = False

    def mode_display_label() -> str:
        return {
            "local_2p": "LOCAL 2 PLAYER",
            "vs_ai": "PLAYER VS AI",
            "practice": "PRACTICE MODE",
        }.get(active_mode_id, "LOCAL 2 PLAYER")

    progression = ProgressionManager()

    # Buttons
    menu_buttons = ui.build_menu_buttons()
    progression_back_btn = Button(pygame.Rect(SCREEN_WIDTH // 2 - 120, 640, 240, 48), "BACK TO MENU", (168, 139, 250), "back")
    prog_char = "thor"
    prog_tab = "profile"
    prog_cat = "armor"
    prog_reset_confirm = False
    prog_hits: dict[str, pygame.Rect] = {}
    preview_fighters: dict[str, Fighter] = {}

    def get_preview_fighter(cid: str) -> Fighter:
        pf = preview_fighters.get(cid)
        if pf is None:
            pf = Fighter(1, cid, 200.0, 1, is_ai=False, level=progression.get(cid).level, equipped=progression.get(cid).equipped)
            pf.state = "victory"
            pf.glow_eyes = True
            preview_fighters[cid] = pf
        pf.level = progression.get(cid).level
        pf.apply_equipped(progression.get(cid).equipped)
        return pf
    char_buttons = [
        Button(pygame.Rect(205, 520, 230, 44), "SWAP P1 FIGHTER", (96, 224, 255), "swap_p1"),
        Button(pygame.Rect(845, 520, 230, 44), "SWAP P2 FIGHTER", (217, 70, 239), "swap_p2"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 140, 520, 280, 44), "P2: HUMAN / AI", (253, 224, 71), "toggle_ai"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 155, 592, 310, 54), "ENTER BATTLEFIELD", (253, 224, 71), "start", primary=True),
        Button(pygame.Rect(34, 34, 130, 42), "← BACK", (168, 139, 250), "back"),
    ]
    mode_cards = [
        (Button(pygame.Rect(150, 160, 460, 118), "LOCAL 2 PLAYER", (96, 224, 255), "local_2p"), "local_2p", "Two players fighting simultaneously on one keyboard"),
        (Button(pygame.Rect(670, 160, 460, 118), "PLAYER VS AI", (217, 70, 239), "vs_ai"), "vs_ai", "Challenge a reactive CPU Thor or Thanos"),
        (Button(pygame.Rect(150, 306, 460, 118), "PRACTICE MODE", (110, 230, 170), "practice"), "practice", "Auto-healing HP & full energy to master combos & ultimates"),
        (Button(pygame.Rect(670, 306, 460, 118), "CINEMATIC INTRO", (253, 224, 71), "cinematic"), "cinematic", "Watch the full movie opening sequence into battle"),
        (Button(pygame.Rect(410, 452, 460, 118), "CLASSIC PLATFORMER", (196, 165, 255), "platformer"), "platformer", "Bonus floating-ruins mode featuring Thanos's blaster gun"),
    ]
    modes_back_btn = Button(pygame.Rect(SCREEN_WIDTH // 2 - 120, 610, 240, 48), "BACK TO MENU", (168, 139, 250), "back")
    controls_back_btn = Button(pygame.Rect(SCREEN_WIDTH // 2 - 120, 628, 240, 48), "BACK TO MENU", (168, 139, 250), "back")
    settings_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 230, 108 + i * 44, 460, 38), "", (168, 139, 250), act)
        for i, act in enumerate([
            "master", "music", "sfx", "voice", "ambience",
            "quality", "resolution", "fullscreen", "shake", "reduced_vfx", "cinematics", "mute", "back",
        ])
    ]
    victory_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 390, 574, 240, 52), "REMATCH", (253, 224, 71), "rematch", primary=True),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 120, 574, 240, 52), "VIEW PROFILE", (217, 70, 239), "profile"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 + 150, 574, 240, 52), "MAIN MENU", (96, 224, 255), "menu"),
    ]
    pause_buttons = [
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 300, 300, 52), "RESUME", (110, 230, 170), "resume"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 368, 300, 52), "RESTART MATCH", (253, 224, 71), "restart"),
        Button(pygame.Rect(SCREEN_WIDTH // 2 - 150, 436, 300, 52), "MAIN MENU", (217, 70, 239), "menu"),
    ]

    # Fighters & live combat state
    p1 = Fighter(1, p1_choice, 360.0, 1, is_ai=False, level=progression.get(p1_choice).level, equipped=progression.get(p1_choice).equipped)
    p2 = Fighter(2, p2_choice, 920.0, -1, is_ai=p2_is_ai, level=progression.get(p2_choice).level, equipped=progression.get(p2_choice).equipped)
    projectiles: list[Projectile] = []
    round_timer = ROUND_DURATION
    match_duration = 0.0
    current_match_id = uuid.uuid4().hex[:12]
    match_awarded = False
    winner: Fighter | None = None
    paused = False
    p1_report: MatchRewardReport | None = None
    p2_report: MatchRewardReport | None = None
    levelup_queue: list[MatchRewardReport] = []
    levelup_timer = 0.0
    levelup_particle_timer = 0.0

    # Cinematic state & smooth transition wipe
    state = "TITLE_REVEAL"  # TITLE_REVEAL -> MENU -> ... -> INTRO -> FIGHT -> VICTORY
    reveal_time = 0.0
    intro_time = 0.0
    intro_flags: set[str] = set()
    victory_timer = 0.0
    firework_timer = 0.0
    trans_alpha = 0.0
    trans_color = (8, 5, 20)
    pending_state: str | None = None
    pending_callback = None

    def transition_to(target_state: str, color: tuple[int, int, int] = (8, 5, 20), callback=None) -> None:
        nonlocal pending_state, pending_callback, trans_alpha, trans_color
        pending_state = target_state
        pending_callback = callback
        trans_color = color
        trans_alpha = 18.0 if settings["reduced_vfx"] else 12.0

    def apply_settings() -> None:
        audio.set_volume("master", settings["master_vol"])
        audio.set_volume("music", settings["music_vol"])
        audio.set_volume("sfx", settings["sfx_vol"])
        audio.set_volume("voice", settings["voice_vol"])
        audio.set_volume("ambience", settings["amb_vol"])
        if audio.muted != settings["muted"]:
            audio.toggle_mute()
        vfx.quality = 0.45 if settings["reduced_vfx"] else settings["quality"]
        camera.shake_enabled = settings["shake"] and (not settings["reduced_vfx"])

    def start_match(skip_intro: bool = False) -> None:
        nonlocal p1, p2, round_timer, match_duration, current_match_id, match_awarded, winner, paused, state, intro_time, victory_timer, firework_timer
        nonlocal p1_report, p2_report, levelup_timer, levelup_particle_timer
        p1 = Fighter(
            1, p1_choice, 360.0, 1, is_ai=False,
            level=progression.get(p1_choice).level,
            unlock_all=practice_mode,
            equipped=progression.get(p1_choice).equipped,
        )
        p2 = Fighter(
            2, p2_choice, 920.0, -1, is_ai=p2_is_ai,
            level=progression.get(p2_choice).level,
            unlock_all=practice_mode,
            equipped=progression.get(p2_choice).equipped,
        )
        if practice_mode:
            p1.energy = p1.max_energy
            p2.energy = p2.max_energy
        p1_report = None
        p2_report = None
        current_match_id = uuid.uuid4().hex[:12]
        match_awarded = False
        levelup_queue.clear()
        levelup_timer = 0.0
        levelup_particle_timer = 0.0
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
        if skip_intro or not settings["cinematics"] or practice_mode:
            state = "FIGHT"
            audio.play_music("battle", fade_ms=300)
            vfx.spawn_callout("PRACTICE!" if practice_mode else "FIGHT!", 640, 290, (255, 224, 86), scale=1.9)
            audio.play_event("interface/fight_horn", x=640.0, bus="sfx", volume=0.9, priority=5)
        else:
            state = "INTRO"
            audio.play_music("intro", fade_ms=300)

    def handle_settings_action(action: str) -> None:
        nonlocal screen, res_idx
        if action in ("master", "music", "sfx", "voice", "ambience"):
            key_map = {"master": "master_vol", "music": "music_vol", "sfx": "sfx_vol", "voice": "voice_vol", "ambience": "amb_vol"}
            k = key_map[action]
            nxt = round(settings[k] + 0.2, 2)
            settings[k] = 0.0 if nxt > 1.05 else min(1.0, nxt)
        elif action == "quality":
            cycle = [("High", 1.0), ("Medium", 0.75), ("Low", 0.5)]
            idx = [c[0] for c in cycle].index(settings["quality_name"])
            settings["quality_name"], settings["quality"] = cycle[(idx + 1) % 3]
        elif action == "resolution":
            res_idx = (res_idx + 1) % len(RESOLUTION_PRESETS)
            settings["res_label"] = RESOLUTION_PRESETS[res_idx][0]
            if not settings["fullscreen"]:
                _, rw, rh = RESOLUTION_PRESETS[res_idx]
                try:
                    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
                    _ = (rw, rh)
                except Exception:
                    pass
        elif action == "fullscreen":
            want_full = not settings["fullscreen"]
            screen, actual_full = set_display_mode(SCREEN_WIDTH, SCREEN_HEIGHT, fullscreen=want_full)
            settings["fullscreen"] = actual_full
        elif action == "shake":
            settings["shake"] = not settings["shake"]
        elif action == "reduced_vfx":
            settings["reduced_vfx"] = not settings["reduced_vfx"]
        elif action == "cinematics":
            settings["cinematics"] = not settings["cinematics"]
        elif action == "mute":
            settings["muted"] = not settings["muted"]
        elif action == "back":
            transition_to("MENU")
        apply_settings()
        audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.75, priority=3)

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
            pr_rect = pygame.Rect(int(pr.x - pr.radius), int(pr.y - pr.radius), int(pr.radius * 2), int(pr.radius * 2))
            if pr.hit_cooldown <= 0 and pr_rect.colliderect(target.hurtbox):
                kb_dir = 1 if pr.vx >= 0 else -1
                owner._deal_direct_hit(target, pr.damage, kb_dir * 9.5, -5.5, 0.42, pr.color, vfx, camera, audio, is_heavy=True)
                vfx.spawn_explosion(pr.x, pr.y, pr.color, radius=62, rock_count=4)
                if pr.kind == "mjolnir":
                    pr.returning = True
                    pr.hit_cooldown = 0.38
                else:
                    projectiles.remove(pr)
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
                    pygame.draw.line(surf, pr.color, (round(pr.trail[i][0]), round(pr.trail[i][1])), (round(pr.trail[i + 1][0]), round(pr.trail[i + 1][1])), w)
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

        # Match entrance side to actual fighter selection!
        thanos_f = p1 if p1.char_id == "thanos" else p2
        thor_f = p1 if p1.char_id == "thor" else p2
        thanos_x = thanos_f.x
        thor_x = thor_f.x

        if t < 3.4:
            zoom = 1.0 + t * 0.08
            bw, bh = int(SCREEN_WIDTH * zoom), int(SCREEN_HEIGHT * zoom)
            sp = pygame.transform.smoothscale(battlefield.space_img, (bw, bh))
            screen.blit(sp, (-(bw - SCREEN_WIDTH) // 2, -(bh - SCREEN_HEIGHT) // 2))
            if t < 1.1:
                fade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
                fade.fill((0, 0, 0))
                fade.set_alpha(int(255 * (1.0 - t / 1.1)))
                screen.blit(fade, (0, 0))
            else:
                ui.draw_text_shadow(screen, "DEEP SPACE  •  SHATTERED WORLD", ui.f_med, (220, 200, 255), (SCREEN_WIDTH // 2, 118))
            ui.draw_letterbox(screen, 72)
        else:
            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, settings["quality"])
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)

            if t >= 3.4:
                if "portal" not in intro_flags:
                    intro_flags.add("portal")
                    audio.play_event("ambience/cosmic_drone_loop", x=thanos_x, bus="sfx", volume=0.9, priority=4)
                if t < 5.8:
                    prad = min(98.0, (t - 3.4) * 140.0) if t < 5.1 else max(0.0, (5.8 - t) * 140.0)
                    vfx.draw_portal(world, thanos_x, 460, prad, elapsed)
                if t >= 4.0:
                    if "thanos_land" not in intro_flags:
                        intro_flags.add("thanos_land")
                        audio.play_event("thanos/attacks/ground_smash", x=thanos_x, bus="sfx", volume=0.95, priority=5)
                        vfx.spawn_explosion(thanos_x, FLOOR_Y - 12, (196, 62, 248), radius=110, rock_count=12)
                        vfx.spawn_crack(thanos_x, FLOOR_Y, span=140, color=(206, 72, 255))
                        camera.add_shake(14.0, 0.35)
                        camera.focus_point(thanos_x, FLOOR_Y - 68, zoom=1.42, duration=2.0)
                    drop_t = min(1.0, (t - 4.0) / 0.25)
                    thanos_f.y = 280 + (FLOOR_Y - 280) * drop_t
                    thanos_f.glow_eyes = 4.2 < t < 6.4
                    thanos_f.draw(world, elapsed)

            if t >= 6.4:
                if "thor_storm" not in intro_flags:
                    intro_flags.add("thor_storm")
                    audio.play_layers([("thor/lightning/thunder", 1.0, 0.0, "sfx", 5), ("thor/lightning/zap", 0.9, 0.02, "sfx", 4)], x=thor_x)
                    battlefield.set_mood((12, 32, 68), 140.0, storm=1.0)
                    for i in range(5):
                        vfx.spawn_lightning(thor_x + (i - 2) * 45, 0, thor_x + (i - 2) * 18, FLOOR_Y, color=(108, 232, 255), width=12 if i == 2 else 6, life=0.38)
                    vfx.spawn_explosion(thor_x, FLOOR_Y - 14, (96, 224, 255), radius=140, rock_count=14)
                    vfx.spawn_crack(thor_x, FLOOR_Y, span=160, color=(96, 224, 255))
                    camera.add_shake(16.0, 0.38)
                    camera.focus_point(thor_x, FLOOR_Y - 68, zoom=1.42, duration=2.1)
                thor_f.y = FLOOR_Y
                thor_f.glow_eyes = True
                thor_f.draw(world, elapsed)

            vfx.draw_over(world, 0, 0)
            camera.update(dt)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            ui.draw_letterbox(screen, 64)

            if 4.2 <= t < 6.4:
                ui.draw_metallic_title(screen, "THANOS", ui.f_hero, (255, 228, 255), (168, 52, 235), (217, 70, 239), (SCREEN_WIDTH // 2, 165))
                ui.draw_text_shadow(screen, "THE MAD TITAN", ui.f_med, (255, 224, 120), (SCREEN_WIDTH // 2, 218))
            elif 6.4 <= t < 9.1:
                ui.draw_metallic_title(screen, "THOR", ui.f_hero, (255, 255, 255), (56, 189, 248), (56, 189, 248), (SCREEN_WIDTH // 2, 165))
                ui.draw_text_shadow(screen, "GOD OF THUNDER", ui.f_med, (220, 248, 255), (SCREEN_WIDTH // 2, 218))
            elif 9.1 <= t < 11.4:
                if "clash_title" not in intro_flags:
                    intro_flags.add("clash_title")
                    camera.focus_point(640, FLOOR_Y - 64, zoom=1.08, duration=1.8)
                    audio.play_music("battle", fade_ms=400)
                ui.draw_metallic_title(screen, "THOR VS THANOS", ui.f_hero, (255, 248, 190), (218, 152, 28), (253, 224, 71), (SCREEN_WIDTH // 2, 200))
                ui.draw_text_shadow(screen, "THE FATE OF THE UNIVERSE IS IN YOUR HANDS.", ui.f_med, (240, 235, 255), (SCREEN_WIDTH // 2, 260))
            elif 11.4 <= t < 14.6:
                sec = int(t - 11.4)
                labels = ["3", "2", "1", "FIGHT!"]
                if f"cd_{sec}" not in intro_flags:
                    intro_flags.add(f"cd_{sec}")
                    audio.play_event("interface/fight_horn" if sec >= 3 else "interface/countdown_beep", x=640.0, bus="sfx", volume=0.95, priority=5)
                    if sec >= 3:
                        vfx.flash((255, 235, 160), 140)
                ui.draw_metallic_title(screen, labels[min(3, sec)], ui.f_mega, (255, 255, 255), (253, 224, 71), (253, 224, 71), (SCREEN_WIDTH // 2, 310))

        skip_lbl = ui.f_xs.render("PRESS SPACE / ENTER / CLICK TO SKIP", True, (215, 210, 235))
        screen.blit(skip_lbl, skip_lbl.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 28)))
        if t >= 14.6:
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
                        audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.65, priority=3)
                    elif state in ("CHAR_SELECT", "PROGRESSION", "GAME_MODES", "CONTROLS", "SETTINGS"):
                        transition_to("MENU")
                        audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.65, priority=3)
                    elif state == "INTRO":
                        start_match(skip_intro=True)
                    elif state == "TITLE_REVEAL":
                        transition_to("MENU")
                    elif state == "VICTORY":
                        transition_to("MENU", callback=lambda: audio.play_music("intro"))
                    elif state == "MENU" and ev.key == pygame.K_ESCAPE:
                        running = False
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                audio.unlock()
                clicked_pos = ev.pos

        # Real-time audio engine tick & dynamic ambience beds
        audio.listener_x = camera.cx
        if state in ("TITLE_REVEAL", "MENU"):
            audio.set_ambience_mix(wind=0.22, storm=0.08, fire=0.05, cosmic=0.35)
        elif state == "INTRO":
            audio.set_ambience_mix(wind=0.35, storm=0.68 if intro_time >= 6.4 else 0.15, fire=0.25 if intro_time >= 3.4 else 0.0, cosmic=0.45)
        elif state == "FIGHT" and not paused:
            close_duck = 0.55 if camera.cinematic_override else 1.0
            audio.set_ambience_mix(
                wind=0.32 * close_duck,
                storm=(0.22 + battlefield.storm_intensity * 0.72) * close_duck,
                fire=0.28 * close_duck,
                cosmic=(0.24 + (0.38 if (p1.state == "ultimate" or p2.state == "ultimate") else 0.0)) * close_duck,
            )
            min_hp_pct = min(p1.hp / p1.max_hp, p2.hp / p2.max_hp)
            if p1.state != "ultimate" and p2.state != "ultimate" and not practice_mode:
                want_track = "intense" if min_hp_pct <= 0.40 else "battle"
                if audio.current_track != want_track:
                    audio.play_music(want_track, fade_ms=800)
        elif state == "VICTORY":
            audio.set_ambience_mix(wind=0.12, storm=0.0, fire=0.08, cosmic=0.12)
        else:
            audio.set_ambience_mix(wind=0.14, storm=0.05, fire=0.0, cosmic=0.18)

        shield_f = p1 if (state == "FIGHT" and not paused and p1.blocking and p1.char_id == "thanos") else (p2 if (state == "FIGHT" and not paused and p2.blocking and p2.char_id == "thanos") else None)
        audio.set_shield_hum(shield_f is not None, shield_f.x if shield_f is not None else 640.0)
        audio.update(raw_dt)

        keys = pygame.key.get_pressed()

        # ---------------- STATE: TITLE_REVEAL ----------------
        if state == "TITLE_REVEAL":
            reveal_time += raw_dt
            prog = min(1.0, reveal_time / 2.9)
            ui.draw_title_reveal(screen, battlefield.bg_img, prog, elapsed)
            if reveal_time >= 3.2 or clicked_pos or (pygame.K_SPACE in just_down) or (pygame.K_RETURN in just_down):
                transition_to("MENU", color=(20, 10, 38))

        # ---------------- STATE: MENU (Character Showcase) ----------------
        elif state == "MENU":
            for b in menu_buttons:
                if b.update_hover(mouse_pos, raw_dt):
                    audio.play_event("interface/ui_hover", x=b.rect.centerx, bus="sfx", volume=0.45, priority=1)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    b.trigger_press()
                    audio.play_event("interface/ui_click", x=b.rect.centerx, bus="sfx", volume=0.8, priority=3)
                    if b.action == "play":
                        transition_to("INTRO", color=(18, 8, 36), callback=lambda: start_match(skip_intro=False))
                    elif b.action == "char_select":
                        transition_to("CHAR_SELECT", color=(14, 18, 42))
                    elif b.action in ("progression", "prog_profile", "prog_abilities", "prog_achievements", "prog_customize"):
                        tab_map = {
                            "progression": "profile",
                            "prog_profile": "profile",
                            "prog_abilities": "abilities",
                            "prog_achievements": "achievements",
                            "prog_customize": "customize",
                        }
                        prog_tab = tab_map[b.action]
                        prog_reset_confirm = False
                        transition_to("PROGRESSION", color=(28, 18, 48))
                    elif b.action == "modes":
                        transition_to("GAME_MODES", color=(24, 10, 42))
                    elif b.action == "controls":
                        transition_to("CONTROLS")
                    elif b.action == "settings":
                        transition_to("SETTINGS")
            if pygame.K_RETURN in just_down:
                audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.8, priority=3)
                transition_to("INTRO", color=(18, 8, 36), callback=lambda: start_match(skip_intro=False))
            ui.draw_main_menu(
                screen, battlefield.bg_img, thor_showcase, thanos_showcase, mjolnir_showcase,
                menu_buttons, elapsed, mode_display_label(), mouse_pos=mouse_pos, reduced_vfx=settings["reduced_vfx"],
                progression=progression,
            )

        # ---------------- STATE: CHAR_SELECT ----------------
        elif state == "CHAR_SELECT":
            for b in char_buttons:
                if b.update_hover(mouse_pos, raw_dt):
                    audio.play_event("interface/ui_hover", x=b.rect.centerx, bus="sfx", volume=0.45, priority=1)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    b.trigger_press()
                    if b.action == "swap_p1":
                        p1_choice = "thanos" if p1_choice == "thor" else "thor"
                        audio.play_event("thor/lightning/zap" if p1_choice == "thor" else "thanos/infinity_stones/power", x=320.0, bus="sfx", volume=0.75, priority=3)
                        vfx.flash((96, 224, 255) if p1_choice == "thor" else (217, 70, 239), 75.0)
                    elif b.action == "swap_p2":
                        p2_choice = "thanos" if p2_choice == "thor" else "thor"
                        audio.play_event("thor/lightning/zap" if p2_choice == "thor" else "thanos/infinity_stones/power", x=960.0, bus="sfx", volume=0.75, priority=3)
                        vfx.flash((96, 224, 255) if p2_choice == "thor" else (217, 70, 239), 75.0)
                    elif b.action == "toggle_ai":
                        p2_is_ai = not p2_is_ai
                        active_mode_id = "vs_ai" if p2_is_ai else "local_2p"
                        audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.8, priority=3)
                    elif b.action == "start":
                        audio.play_event("interface/fight_horn", x=640.0, bus="sfx", volume=0.7, priority=4)
                        transition_to("INTRO", color=(18, 8, 36), callback=lambda: start_match(skip_intro=False))
                    elif b.action == "back":
                        audio.play_event("interface/ui_click", x=100.0, bus="sfx", volume=0.7, priority=3)
                        transition_to("MENU")
            vfx.update(raw_dt, raw_dt * 60.0, FLOOR_Y)
            ui.draw_char_select(screen, battlefield.space_img, p1_choice, p2_choice, p2_is_ai, portrait_thanos, portrait_thor, char_buttons, elapsed, progression=progression)
            vfx.draw_screen_flash(screen)

        # ---------------- STATE: PROGRESSION (Character Profile Hub) ----------------
        elif state == "PROGRESSION":
            if progression_back_btn.update_hover(mouse_pos, raw_dt):
                audio.play_event("interface/ui_hover", x=640.0, bus="sfx", volume=0.45, priority=1)
            if clicked_pos:
                if progression_back_btn.rect.collidepoint(clicked_pos):
                    prog_reset_confirm = False
                    audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.75, priority=3)
                    transition_to("MENU")
                else:
                    for key, rect in prog_hits.items():
                        if rect.collidepoint(clicked_pos):
                            audio.play_event("interface/ui_click", x=rect.centerx, bus="sfx", volume=0.7, priority=3)
                            if key.startswith("char:"):
                                prog_char = key.split(":", 1)[1]
                                prog_cat = "armor"
                                prog_reset_confirm = False
                            elif key.startswith("tab:"):
                                prog_tab = key.split(":", 1)[1]
                                prog_reset_confirm = False
                            elif key.startswith("cat:"):
                                prog_cat = key.split(":", 1)[1]
                            elif key.startswith("equip:"):
                                cid = key.split(":", 1)[1]
                                if progression.equip_cosmetic(prog_char, cid):
                                    get_preview_fighter(prog_char).apply_equipped(progression.get(prog_char).equipped)
                                    audio.play_event("thor/lightning/zap" if prog_char == "thor" else "thanos/infinity_stones/power", x=640.0, bus="sfx", volume=0.65, priority=3)
                            elif key == "reset_ask":
                                prog_reset_confirm = True
                            elif key == "reset_confirm_no":
                                prog_reset_confirm = False
                            elif key == "reset_confirm_yes":
                                progression.reset_progression(prog_char)
                                preview_fighters.pop(prog_char, None)
                                prog_reset_confirm = False
                            break
            pf_view = get_preview_fighter(prog_char) if prog_tab in ("profile", "customize") else None
            if pf_view is not None:
                pf_view.victory_time += raw_dt
            prog_hits = ui.draw_progression_screen(
                screen, battlefield.space_img, progression, portrait_thor, portrait_thanos,
                progression_back_btn, elapsed, active_char=prog_char, active_tab=prog_tab,
                active_cat=prog_cat, preview_fighter=pf_view, reset_confirm=prog_reset_confirm,
            )

        # ---------------- STATE: GAME_MODES ----------------
        elif state == "GAME_MODES":
            for b, mode_id, _ in mode_cards:
                if b.update_hover(mouse_pos, raw_dt):
                    audio.play_event("interface/ui_hover", x=b.rect.centerx, bus="sfx", volume=0.45, priority=1)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    b.trigger_press()
                    audio.play_event("interface/ui_click", x=b.rect.centerx, bus="sfx", volume=0.8, priority=3)
                    if mode_id == "local_2p":
                        active_mode_id = "local_2p"
                        p2_is_ai = False
                        practice_mode = False
                        transition_to("INTRO", color=(12, 24, 52), callback=lambda: start_match(skip_intro=False))
                    elif mode_id == "vs_ai":
                        active_mode_id = "vs_ai"
                        p2_is_ai = True
                        practice_mode = False
                        transition_to("INTRO", color=(24, 10, 48), callback=lambda: start_match(skip_intro=False))
                    elif mode_id == "practice":
                        active_mode_id = "practice"
                        p2_is_ai = False
                        practice_mode = True
                        transition_to("FIGHT", color=(14, 34, 28), callback=lambda: start_match(skip_intro=True))
                    elif mode_id == "cinematic":
                        practice_mode = False
                        transition_to("INTRO", color=(10, 6, 28), callback=lambda: start_match(skip_intro=False))
                    elif mode_id == "platformer":
                        await run_platformer_mode(screen, clock, audio)
                        audio.play_music("intro")
                        break
            if modes_back_btn.update_hover(mouse_pos, raw_dt):
                audio.play_event("interface/ui_hover", x=640.0, bus="sfx", volume=0.45, priority=1)
            if clicked_pos and modes_back_btn.rect.collidepoint(clicked_pos):
                audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.75, priority=3)
                transition_to("MENU")
            ui.draw_game_modes(screen, battlefield.space_img, mode_cards, active_mode_id, modes_back_btn, elapsed)

        # ---------------- STATE: CONTROLS ----------------
        elif state == "CONTROLS":
            if controls_back_btn.update_hover(mouse_pos, raw_dt):
                audio.play_event("interface/ui_hover", x=640.0, bus="sfx", volume=0.45, priority=1)
            if clicked_pos and controls_back_btn.rect.collidepoint(clicked_pos):
                audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.7, priority=3)
                transition_to("MENU")
            ui.draw_controls_screen(screen, battlefield.space_img, controls_back_btn, elapsed=elapsed)

        # ---------------- STATE: SETTINGS ----------------
        elif state == "SETTINGS":
            for b in settings_buttons:
                if b.update_hover(mouse_pos, raw_dt):
                    audio.play_event("interface/ui_hover", x=640.0, bus="sfx", volume=0.4, priority=1)
                if clicked_pos and b.rect.collidepoint(clicked_pos):
                    b.trigger_press()
                    handle_settings_action(b.action)
            ui.draw_settings_screen(screen, battlefield.space_img, settings, settings_buttons, elapsed=elapsed)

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
                    if not practice_mode:
                        round_timer = max(0.0, round_timer - sim_dt)
                    else:
                        # Auto-refill HP & energy in Practice Mode so players can test combos & ultimates freely
                        for pf in (p1, p2):
                            if pf.state not in ("hitstun", "knockdown", "ultimate"):
                                pf.hp = min(pf.max_hp, pf.hp + 120.0 * sim_dt)
                            pf.energy = pf.max_energy
                            pf.ult_cooldown = 0.0
                    match_duration += sim_dt
                    p1_ctrl = build_p1_controls(keys, just_down)
                    p2_ctrl = {} if p2.is_ai else build_p2_controls(keys, just_down)
                    p1.update(sim_dt, step, elapsed, p1_ctrl, p2, projectiles, battlefield, vfx, camera, audio)
                    p2.update(sim_dt, step, elapsed, p2_ctrl, p1, projectiles, battlefield, vfx, camera, audio)

                    if abs(p1.y - p2.y) < 92 and abs(p1.x - p2.x) < 62 and p1.state != "dodge" and p2.state != "dodge":
                        push = (62 - abs(p1.x - p2.x)) * 0.5
                        if p1.x <= p2.x:
                            p1.x = max(STAGE_LEFT, p1.x - push)
                            p2.x = min(STAGE_RIGHT, p2.x + push)
                        else:
                            p1.x = min(STAGE_RIGHT, p1.x + push)
                            p2.x = max(STAGE_LEFT, p2.x - push)

                    update_projectiles(sim_dt, step)
                    battlefield.update(sim_dt, elapsed, vfx, vfx.quality, audio=audio)
                    vfx.update(sim_dt, step, FLOOR_Y)

                    if (not practice_mode) and (not match_awarded) and (p1.hp <= 0 or p2.hp <= 0 or round_timer <= 0):
                        match_awarded = True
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
                        # Award balanced RPG XP, achievements, daily/weekly challenges & cosmetics EXACTLY ONCE!
                        is_draw = winner is None
                        p1_report = progression.award_match(
                            p1.char_id, winner is p1, is_draw,
                            p1.total_damage_dealt, p1.total_hits_landed, p1.highest_combo,
                            p1.perfect_blocks_count, p1.critical_hits_count, p1.ultimates_used_count,
                            p1.hp / p1.max_hp, p2.total_damage_dealt,
                            player_id=1, match_id=current_match_id, match_duration=match_duration,
                            damage_taken=p1.damage_taken,
                            lightning_attacks=p1.lightning_attacks_count,
                            gauntlet_attacks=p1.gauntlet_attacks_count,
                            combos_over_5=p1.combos_over_5_count,
                            only_hammer_used=(p1.char_id == "thor" and not p1.used_non_hammer),
                            only_infinity_used=(p1.char_id == "thanos" and p1.used_infinity_ability),
                        )
                        p2_report = progression.award_match(
                            p2.char_id, winner is p2, is_draw,
                            p2.total_damage_dealt, p2.total_hits_landed, p2.highest_combo,
                            p2.perfect_blocks_count, p2.critical_hits_count, p2.ultimates_used_count,
                            p2.hp / p2.max_hp, p1.total_damage_dealt,
                            player_id=2, match_id=current_match_id, match_duration=match_duration,
                            damage_taken=p2.damage_taken,
                            lightning_attacks=p2.lightning_attacks_count,
                            gauntlet_attacks=p2.gauntlet_attacks_count,
                            combos_over_5=p2.combos_over_5_count,
                            only_hammer_used=(p2.char_id == "thor" and not p2.used_non_hammer),
                            only_infinity_used=(p2.char_id == "thanos" and p2.used_infinity_ability),
                        )
                        levelup_queue.clear()
                        for rep in (p1_report, p2_report):
                            if rep.leveled_up:
                                levelup_queue.append(rep)
                        if levelup_queue:
                            levelup_timer = 0.0
                            levelup_particle_timer = 0.0
                            state = "LEVEL_UP"
                            lu = levelup_queue[0]
                            lu_f = p1 if lu.player_id == 1 else p2
                            lu_f.level_up_glow = 1.0
                            lu_f.glow_eyes = True
                            camera.focus_point(lu_f.x, lu_f.y - 68, zoom=1.48, duration=4.4)
                            vfx.rings.append(RingEffect(lu_f.x, lu_f.y - 58, 280, 0.72, lu_f.fx_primary, flatten=0.85, width=8))
                            if lu.char_id == "thor":
                                audio.play_layers([
                                    ("thor/lightning/thunder", 1.0, 0.0, "sfx", 5),
                                    ("thor/lightning/zap", 0.9, 0.04, "sfx", 4),
                                    ("interface/ult_ready", 1.0, 0.08, "sfx", 5),
                                ], x=lu_f.x)
                                vfx.flash((180, 245, 255), 195.0)
                            else:
                                audio.play_layers([
                                    ("thanos/ultimate/aftermath", 0.95, 0.0, "sfx", 5),
                                    ("thanos/infinity_stones/power", 0.85, 0.04, "sfx", 4),
                                    ("interface/ult_ready", 1.0, 0.08, "sfx", 5),
                                ], x=lu_f.x)
                                vfx.flash((235, 165, 255), 195.0)
                        elif winner is not None:
                            audio.play_music("victory", fade_ms=500)
                            audio.play_event("interface/ult_ready", x=winner.x, bus="sfx", volume=0.9, priority=5)
                            camera.focus_point(winner.x, winner.y - 68, zoom=1.36, duration=3.0)
                        else:
                            audio.play_music("defeat", fade_ms=500)
                            audio.play_event("thanos/reactions/ko_fall", x=640.0, bus="voice", volume=0.9, priority=5)

                camera.track_fighters(p1.x, p1.y, p2.x, p2.y)
                camera.update(raw_dt)

            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, vfx.quality)
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)
            p1.draw(world, elapsed)
            p2.draw(world, elapsed)
            draw_projectiles(world)
            vfx.draw_over(world, 0, 0)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            ui.draw_hud(screen, p1, p2, round_timer, elapsed, practice_mode=practice_mode)

            if paused:
                pov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                pov.fill((8, 6, 20, 178))
                screen.blit(pov, (0, 0))
                ui.draw_metallic_title(screen, "PAUSED", ui.f_hero, (255, 248, 190), (218, 152, 28), (253, 224, 71), (SCREEN_WIDTH // 2, 220))
                for b in pause_buttons:
                    if b.update_hover(mouse_pos, raw_dt):
                        audio.play_event("interface/ui_hover", x=640.0, bus="sfx", volume=0.45, priority=1)
                    if clicked_pos and b.rect.collidepoint(clicked_pos):
                        audio.play_event("interface/ui_click", x=640.0, bus="sfx", volume=0.75, priority=3)
                        if b.action == "resume":
                            paused = False
                        elif b.action == "restart":
                            start_match(skip_intro=True)
                        elif b.action == "menu":
                            paused = False
                            transition_to("MENU", callback=lambda: audio.play_music("intro"))
                    b.draw(screen, ui.f_med, elapsed=elapsed)

        # ---------------- STATE: LEVEL_UP CINEMATIC ----------------
        elif state == "LEVEL_UP":
            levelup_timer += raw_dt
            levelup_particle_timer -= raw_dt
            camera.update(raw_dt)
            battlefield.update(raw_dt, elapsed, vfx, vfx.quality, audio=audio)
            vfx.update(raw_dt, raw_dt * 60.0, FLOOR_Y)
            if levelup_queue:
                lu_cur = levelup_queue[0]
                lu_f = p1 if lu_cur.player_id == 1 else p2
                lu_f.level_up_glow = max(0.0, 1.0 - max(0.0, levelup_timer - 4.4) * 1.4)
                if levelup_particle_timer <= 0:
                    levelup_particle_timer = 0.07
                    for _ in range(3):
                        ang = random.uniform(0, 6.283)
                        spd = random.uniform(1.8, 5.2)
                        col = lu_f.fx_primary if lu_cur.char_id == "thor" else random.choice(INFINITY_COLORS)
                        vfx.particles.append(
                            Particle(
                                lu_f.x + math.cos(ang) * random.uniform(18, 58),
                                lu_f.y - 58 + math.sin(ang) * random.uniform(18, 58),
                                math.cos(ang) * spd,
                                math.sin(ang) * spd - 1.5,
                                random.uniform(3.5, 6.5),
                                random.uniform(0.32, 0.58),
                                col,
                                additive=True,
                            )
                        )
                    if lu_cur.char_id == "thor" and random.random() < 0.55:
                        vfx.spawn_lightning(lu_f.x + random.uniform(-110, 110), 0, lu_f.x + random.uniform(-24, 24), lu_f.y - 45, color=lu_f.fx_primary, core_color=lu_f.fx_secondary, width=6, life=0.18)
            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, vfx.quality)
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)
            p1.draw(world, elapsed)
            p2.draw(world, elapsed)
            vfx.draw_over(world, 0, 0)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            if levelup_queue:
                ui.draw_level_up_cinematic(screen, levelup_queue[0], elapsed, levelup_timer)
            skip_lu = (levelup_timer >= 5.1) or (clicked_pos is not None and levelup_timer > 0.55) or (pygame.K_SPACE in just_down) or (pygame.K_RETURN in just_down)
            if skip_lu:
                if levelup_queue:
                    done_lu = levelup_queue.pop(0)
                    done_f = p1 if done_lu.player_id == 1 else p2
                    done_f.level_up_glow = 0.0
                levelup_timer = 0.0
                levelup_particle_timer = 0.0
                if levelup_queue:
                    lu = levelup_queue[0]
                    lu_f = p1 if lu.player_id == 1 else p2
                    lu_f.level_up_glow = 1.0
                    lu_f.glow_eyes = True
                    camera.focus_point(lu_f.x, lu_f.y - 68, zoom=1.48, duration=4.4)
                    vfx.rings.append(RingEffect(lu_f.x, lu_f.y - 58, 280, 0.72, lu_f.fx_primary, flatten=0.85, width=8))
                    audio.play_event("interface/ult_ready", x=lu_f.x, bus="sfx", volume=0.95, priority=5)
                else:
                    state = "VICTORY"
                    victory_timer = 0.0
                    camera.cinematic_override = False
                    if winner is not None:
                        audio.play_music("victory", fade_ms=500)
                        camera.focus_point(winner.x, winner.y - 68, zoom=1.28, duration=2.6)
                    else:
                        audio.play_music("defeat", fade_ms=500)

        # ---------------- STATE: VICTORY ----------------
        elif state == "VICTORY":
            victory_timer += raw_dt
            firework_timer -= raw_dt
            sim_dt = camera.effective_dt(raw_dt)
            if sim_dt > 0:
                p1.update(sim_dt, sim_dt * 60.0, elapsed, {}, p2, projectiles, battlefield, vfx, camera, audio)
                p2.update(sim_dt, sim_dt * 60.0, elapsed, {}, p1, projectiles, battlefield, vfx, camera, audio)
                battlefield.update(sim_dt, elapsed, vfx, vfx.quality, audio=audio)
                vfx.update(sim_dt, sim_dt * 60.0, FLOOR_Y)
            if firework_timer <= 0 and not settings["reduced_vfx"]:
                firework_timer = 0.55
                vfx.spawn_fireworks(random.uniform(180, SCREEN_WIDTH - 180), random.uniform(110, 320))
            camera.update(raw_dt)
            world.fill((8, 6, 18))
            battlefield.draw_background(world, elapsed, vfx.quality)
            battlefield.draw_props(world, elapsed)
            vfx.draw_under(world, 0, 0)
            p1.draw(world, elapsed)
            p2.draw(world, elapsed)
            vfx.draw_over(world, 0, 0)
            camera.compose(world, screen)
            vfx.draw_screen_flash(screen)
            if victory_timer > 0.9:
                for b in victory_buttons:
                    if b.update_hover(mouse_pos, raw_dt):
                        audio.play_event("interface/ui_hover", x=b.rect.centerx, bus="sfx", volume=0.45, priority=1)
                    if clicked_pos and b.rect.collidepoint(clicked_pos):
                        audio.play_event("interface/ui_click", x=b.rect.centerx, bus="sfx", volume=0.8, priority=3)
                        if b.action == "rematch":
                            transition_to("FIGHT", color=(20, 10, 42), callback=lambda: start_match(skip_intro=True))
                        elif b.action == "profile":
                            prog_char = winner.char_id if winner is not None else p1.char_id
                            prog_tab = "profile"
                            prog_reset_confirm = False
                            transition_to("PROGRESSION", color=(24, 14, 48), callback=lambda: audio.play_music("intro"))
                        elif b.action == "menu":
                            transition_to("MENU", callback=lambda: audio.play_music("intro"))
                ui.draw_victory_screen(
                    screen, winner, p1, p2, match_duration, victory_buttons,
                    elapsed=elapsed, p1_report=p1_report, p2_report=p2_report,
                    anim_time=max(0.0, victory_timer - 0.9), progression=progression,
                )

        # Smooth cinematic transition overlay between screens
        if pending_state is not None or trans_alpha > 0.5:
            if pending_state is not None:
                trans_alpha = min(255.0, trans_alpha + raw_dt * (1600.0 if settings["reduced_vfx"] else 1100.0))
                if trans_alpha >= 255.0:
                    target = pending_state
                    cb = pending_callback
                    pending_state = None
                    pending_callback = None
                    state = target
                    if cb is not None:
                        cb()
            else:
                trans_alpha = max(0.0, trans_alpha - raw_dt * (1600.0 if settings["reduced_vfx"] else 900.0))
            if trans_alpha > 1.0:
                ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
                ov.fill((*trans_color, int(min(255.0, trans_alpha))))
                screen.blit(ov, (0, 0))

        pygame.display.update()
        await asyncio.sleep(0)

    audio.dispose()
    pygame.quit()


asyncio.run(main())
