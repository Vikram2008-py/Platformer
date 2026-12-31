"""Preserved Thanos Platformer mode (with Infinity Blaster gun) playable from Main Menu."""
from __future__ import annotations

import asyncio
import math
import random
from pathlib import Path
import pygame

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"
INFINITY_COLORS = [
    (217, 70, 239),
    (56, 189, 248),
    (239, 68, 68),
    (249, 115, 22),
    (34, 197, 94),
    (253, 224, 71),
]


async def run_platformer_mode(screen: pygame.Surface, clock: pygame.time.Clock, audio=None) -> None:
    """Classic Thanos floating-ruins platformer with his gun, dash, double-jump & scarf."""
    W, H = screen.get_size()
    ox_base = (W - 1000) // 2
    oy_base = (H - 500) // 2

    def load_img(name: str, size: tuple[int, int] | None = None, alpha: bool = True) -> pygame.Surface:
        im = pygame.image.load(str(ASSETS_DIR / name))
        im = im.convert_alpha() if alpha else im.convert()
        if size is not None:
            im = pygame.transform.smoothscale(im, size)
        return im

    background = load_img("background.png", (1000, 500), alpha=False)
    p0 = load_img("platform0.png", (600, 100))
    p1 = load_img("platform1.png", (200, 50))
    p2 = load_img("platform2.png", (200, 50))
    idle_r = load_img("character.png", (70, 70))
    idle_l = pygame.transform.flip(idle_r, True, False)
    walk_r = [load_img(f"walk_{i}.png") for i in range(4)]
    walk_l = [pygame.transform.flip(s, True, False) for s in walk_r]
    jump_r = load_img("jump.png")
    jump_l = pygame.transform.flip(jump_r, True, False)
    fall_r = load_img("fall.png")
    fall_l = pygame.transform.flip(fall_r, True, False)
    gun_r = pygame.transform.scale(pygame.image.load(str(ASSETS_DIR / "gun.png")).convert_alpha(), (44, 19))
    gun_lv = pygame.transform.flip(gun_r, False, True)

    platforms = [
        {"img": p0, "x": 500, "base_y": 300.0, "off": -7, "amp": 0.0, "spd": 0.0, "ph": 0.0, "drop": False, "y": 293.0, "rect": p0.get_rect(center=(500, 300))},
        {"img": p1, "x": 300, "base_y": 200.0, "off": -2, "amp": 3.5, "spd": 1.35, "ph": 0.0, "drop": True, "y": 198.0, "rect": p1.get_rect(center=(300, 200))},
        {"img": p2, "x": 700, "base_y": 200.0, "off": -5, "amp": 4.0, "spd": 1.15, "ph": 2.1, "drop": True, "y": 195.0, "rect": p2.get_rect(center=(700, 200))},
    ]

    canvas = pygame.Surface((1000, 500))
    font = pygame.font.Font(None, 24)
    rng = random.Random(42)

    cx, cy = 500.0, 293.0
    vx, vy = 0.0, 0.0
    facing = 1
    on_ground = True
    cur_plat = platforms[0]
    jumps_left = 2
    dash_timer = 0.0
    dash_cd = 0.0
    drop_timer = 0.0
    fire_cd = 0.0
    gun_recoil = 0.0
    aim_angle = 0.0
    mouse_aim = False
    shot_idx = 0
    bullets: list[list] = []
    elapsed = 0.0
    walk_t = 0.0
    running = True

    while running:
        dt = min(0.035, clock.tick(60) / 1000.0)
        step = dt * 90.0
        elapsed += dt

        for pl in platforms:
            if pl["amp"] > 0:
                ny = pl["base_y"] + math.sin(elapsed * pl["spd"] + pl["ph"]) * pl["amp"]
                pl["rect"].centery = round(ny)
                pl["y"] = ny + pl["off"]
        if on_ground and cur_plat is not None:
            cy = cur_plat["y"]

        jump_press = False
        dash_press = False
        shoot_press = False
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                return
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    running = False
                elif ev.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
                    jump_press = True
                elif ev.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_x):
                    dash_press = True
                elif ev.key in (pygame.K_f, pygame.K_z, pygame.K_e, pygame.K_RETURN):
                    shoot_press = True
                    mouse_aim = False
                elif ev.key in (pygame.K_s, pygame.K_DOWN) and on_ground and cur_plat and cur_plat["drop"]:
                    drop_timer = 0.22
                    on_ground = False
                    cur_plat = None
                    cy += 3
                elif ev.key == pygame.K_r:
                    cx, cy, vx, vy, on_ground, cur_plat = 500.0, 293.0, 0.0, 0.0, True, platforms[0]
                    bullets.clear()
            elif ev.type == pygame.MOUSEMOTION:
                mouse_aim = True
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                shoot_press = True
                mouse_aim = True

        keys = pygame.key.get_pressed()
        mv = (-1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0) + (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0)
        if mv != 0 and dash_timer <= 0:
            facing = mv
        dash_cd = max(0.0, dash_cd - dt)
        drop_timer = max(0.0, drop_timer - dt)
        fire_cd = max(0.0, fire_cd - dt)
        gun_recoil = max(0.0, gun_recoil - dt * 50.0)

        if dash_press and dash_timer <= 0 and dash_cd <= 0:
            dash_timer = 0.14
            dash_cd = 0.45
            vx = (mv if mv else facing) * 11.4
            vy = 0.0
        if jump_press and jumps_left > 0:
            vy = -5.5
            on_ground = False
            cur_plat = None
            jumps_left -= 1

        if dash_timer > 0:
            dash_timer -= dt
            cx += vx * step
        else:
            vx = mv * 4.6 if mv else vx * 0.8
            cx += vx * step
            prev_y = cy
            vy = min(10.5, vy + 0.16 * step)
            cy += vy * step
            on_ground = False
            cur_plat = None
            if vy >= 0:
                for pl in platforms:
                    if pl["drop"] and drop_timer > 0:
                        continue
                    if pl["rect"].left < cx < pl["rect"].right and prev_y - 3 <= pl["y"] <= cy:
                        cy = pl["y"]
                        vy = 0.0
                        on_ground = True
                        cur_plat = pl
                        jumps_left = 2
                        break
        if cy > 590:
            cx, cy, vx, vy, on_ground, cur_plat = 500.0, 293.0, 0.0, 0.0, True, platforms[0]

        if mouse_aim:
            mx, my = pygame.mouse.get_pos()
            dx = (mx - ox_base) - (cx + facing * 10)
            dy = (my - oy_base) - (cy - 26)
            if dx * dx + dy * dy > 16:
                aim_angle = math.atan2(dy, dx)
        else:
            aim_angle = 0.0 if facing == 1 else math.pi

        if (shoot_press or keys[pygame.K_f] or keys[pygame.K_z] or pygame.mouse.get_pressed()[0]) and fire_cd <= 0:
            fire_cd = 0.16
            gun_recoil = 8.0
            col = INFINITY_COLORS[shot_idx % len(INFINITY_COLORS)]
            shot_idx += 1
            bullets.append([cx + facing * 10 + math.cos(aim_angle) * 28, cy - 29 + math.sin(aim_angle) * 28, math.cos(aim_angle) * 15, math.sin(aim_angle) * 15, col, 1.4])
            if audio:
                audio.play_sfx("energy_blast", 0.55)

        for b in bullets[:]:
            b[0] += b[2] * step
            b[1] += b[3] * step
            b[5] -= dt
            if b[5] <= 0 or b[0] < -40 or b[0] > 1040 or b[1] < -40 or b[1] > 540:
                bullets.remove(b)

        canvas.blit(background, (0, 0))
        for pl in platforms:
            canvas.blit(pl["img"], pl["rect"])
        if not on_ground:
            sp = (jump_r if vy < 0 else fall_r) if facing == 1 else (jump_l if vy < 0 else fall_l)
        elif abs(vx) > 0.4:
            walk_t += dt * 10
            sp = (walk_r if facing == 1 else walk_l)[int(walk_t) % 4]
        else:
            sp = idle_r if facing == 1 else idle_l
        canvas.blit(sp, sp.get_rect(midbottom=(round(cx), round(cy))))

        g_base = gun_r if math.cos(aim_angle) >= 0 else gun_lv
        g_rot = pygame.transform.rotate(g_base, -math.degrees(aim_angle))
        gx = cx + facing * 10 + math.cos(aim_angle) * (10 - gun_recoil)
        gy = cy - 29 + math.sin(aim_angle) * (10 - gun_recoil)
        canvas.blit(g_rot, g_rot.get_rect(center=(round(gx), round(gy))))

        for b in bullets:
            pygame.draw.circle(canvas, b[4], (round(b[0]), round(b[1])), 6)
            pygame.draw.circle(canvas, (255, 255, 240), (round(b[0]), round(b[1])), 3)

        hud = font.render("CLASSIC THANOS PLATFORMER  •  A/D Move  SPACE Jump  SHIFT Dash  F/CLICK Shoot  R Reset  ESC Back", True, (240, 232, 255))
        pygame.draw.rect(canvas, (16, 12, 34), (10, 10, hud.get_width() + 20, 32), border_radius=8)
        canvas.blit(hud, (20, 17))

        screen.fill((12, 10, 26))
        screen.blit(canvas, (ox_base, oy_base))
        pygame.display.update()
        await asyncio.sleep(0)
