"""Destructible cosmic battlefield with breakable props, floating rocks, fire, and lighting."""
from __future__ import annotations

import math
import random
from pathlib import Path
import pygame
from engine_fx import VFXEngine

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "platformer"
FLOOR_Y = 580


class DestructibleProp:
    """Interactive battlefield structure (pillar, crystal, wreckage) that cracks and shatters."""

    def __init__(self, x: float, kind: str, hp: float = 65.0) -> None:
        self.x = x
        self.kind = kind  # "pillar", "crystal", "wreck"
        self.hp = hp
        self.max_hp = hp
        self.alive = True
        self.shake = 0.0
        self.w = 46 if kind == "pillar" else (34 if kind == "crystal" else 64)
        self.h = 98 if kind == "pillar" else (68 if kind == "crystal" else 42)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - self.w * 0.5), int(FLOOR_Y - self.h), self.w, self.h)

    def hit(self, damage: float, vfx: VFXEngine, audio=None) -> bool:
        if not self.alive:
            return False
        self.hp -= damage
        self.shake = 0.24
        vfx.spawn_hit_sparks(self.x, FLOOR_Y - self.h * 0.5, (255, 168, 72) if self.kind != "crystal" else (192, 92, 255), count=8, speed=5.5)
        if self.hp <= 0:
            self.alive = False
            col = (192, 82, 255) if self.kind == "crystal" else (245, 128, 48)
            vfx.spawn_explosion(self.x, FLOOR_Y - self.h * 0.4, col, radius=68, rock_count=10)
            vfx.spawn_crack(self.x, FLOOR_Y, span=75, color=col)
            if audio:
                audio.play_layers([
                    ("explosions/exp_small", 0.75, 0.0, "sfx", 3),
                    ("impacts/debris", 0.7, 0.14, "sfx", 2),
                ], x=self.x)
            return True
        return False


class Battlefield:
    """Manages cosmic backdrop, floating rocks, storm clouds, fire embers, and lighting mood."""

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = width
        self.height = height
        self.floor_y = FLOOR_Y
        self.rng = random.Random(2027)

        self.bg_img = pygame.transform.smoothscale(
            pygame.image.load(str(ASSETS_DIR / "battlefield_bg.png")).convert(),
            (width, height),
        )
        self.space_img = pygame.transform.smoothscale(
            pygame.image.load(str(ASSETS_DIR / "space_planet.png")).convert(),
            (width, height),
        )

        # Floating background rocks that react to heavy slams/explosions
        self.rocks = [
            [x, y, sz, ph, 0.0]
            for x, y, sz, ph in [
                (160, 290, 16, 0.0),
                (310, 230, 12, 1.3),
                (520, 265, 10, 2.4),
                (760, 220, 14, 3.6),
                (990, 285, 18, 4.9),
                (1140, 240, 11, 0.8),
            ]
        ]
        # Ambient embers & fire points along ruined horizon
        self.embers = [
            [self.rng.uniform(0, width), self.rng.uniform(180, FLOOR_Y), self.rng.uniform(22, 60), self.rng.uniform(1.6, 3.6), self.rng.uniform(0, 6.28)]
            for _ in range(38)
        ]
        # Drifting atmospheric fog / cloud bands
        self.clouds = [
            [self.rng.uniform(-160, width), self.rng.uniform(80, 260), self.rng.uniform(160, 310), self.rng.uniform(30, 56), self.rng.uniform(8, 22)]
            for _ in range(10)
        ]
        self.props: list[DestructibleProp] = []
        self.lighting_tint: tuple[int, int, int] = (0, 0, 0)
        self.lighting_alpha: float = 0.0
        self.storm_intensity: float = 0.0
        self.distant_bolt_timer = 4.0
        self.reset_props()

    def reset_props(self) -> None:
        self.props = [
            DestructibleProp(135, "pillar", 70),
            DestructibleProp(275, "crystal", 50),
            DestructibleProp(1005, "crystal", 50),
            DestructibleProp(1145, "pillar", 70),
            DestructibleProp(640, "wreck", 60),
        ]
        self.lighting_alpha = 0.0
        self.storm_intensity = 0.0

    def jolt_rocks(self, strength: float = 10.0) -> None:
        for rock in self.rocks:
            rock[4] = min(22.0, rock[4] + strength * self.rng.uniform(0.6, 1.3))

    def set_mood(self, tint: tuple[int, int, int], alpha: float, storm: float = 0.0) -> None:
        self.lighting_tint = tint
        self.lighting_alpha = max(0.0, min(200.0, alpha))
        self.storm_intensity = max(0.0, min(1.0, storm))

    def damage_props_in_radius(self, x: float, y: float, radius: float, damage: float, vfx: VFXEngine, audio=None) -> None:
        for prop in self.props:
            if not prop.alive:
                continue
            pr = prop.rect
            if abs(pr.centerx - x) < radius + pr.width * 0.5 and abs(pr.centery - y) < radius + pr.height * 0.5:
                prop.hit(damage, vfx, audio)

    def update(self, dt: float, elapsed: float, vfx: VFXEngine, quality: float = 1.0, audio=None) -> None:
        for rock in self.rocks:
            rock[4] = max(0.0, rock[4] - dt * 14.0)
        for p in self.props:
            if p.shake > 0:
                p.shake = max(0.0, p.shake - dt)
        for e in self.embers:
            e[1] -= e[2] * dt
            e[0] += math.sin(elapsed * 1.4 + e[4]) * 18.0 * dt
            if e[1] < -12:
                e[1] = FLOOR_Y + self.rng.uniform(0, 40)
                e[0] = self.rng.uniform(0, self.width)
        for c in self.clouds:
            c[0] += c[4] * (1.0 + self.storm_intensity * 1.8) * dt
            if c[0] - c[2] > self.width + 60:
                c[0] = -c[2] - 40
        # Ambient distant storm lightning synced with distant spatial thunder!
        self.distant_bolt_timer -= dt * (1.0 + self.storm_intensity * 4.5)
        if self.distant_bolt_timer <= 0 and quality >= 0.7:
            self.distant_bolt_timer = self.rng.uniform(2.8, 6.2) if self.storm_intensity < 0.3 else self.rng.uniform(0.35, 1.1)
            lx = self.rng.uniform(120, self.width - 120)
            col = (120, 224, 255) if self.storm_intensity > 0.2 else (196, 130, 255)
            vfx.spawn_lightning(lx, 0, lx + self.rng.uniform(-60, 60), self.rng.uniform(220, 380), color=col, width=3, life=0.14, jitter=22.0)
            if audio is not None and self.storm_intensity > 0.25:
                audio.play_event("thor/lightning/thunder", x=lx, bus="ambience", volume=0.32 + self.storm_intensity * 0.28, priority=1, cooldown=1.4)

        # Gentle return of environmental mood
        self.lighting_alpha = max(0.0, self.lighting_alpha - dt * 65.0)
        self.storm_intensity = max(0.0, self.storm_intensity - dt * 0.45)

    def draw_background(self, surface: pygame.Surface, elapsed: float, quality: float = 1.0) -> None:
        surface.blit(self.bg_img, (0, 0))

        # Drifting storm cloud layers
        if quality >= 0.55:
            cloud_surf = pygame.Surface((self.width, 320), pygame.SRCALPHA)
            for cx, cy, rw, rh, _ in self.clouds:
                a = int(34 + 46 * self.storm_intensity)
                col = (22, 34, 62, a) if self.storm_intensity > 0.25 else (44, 26, 62, a)
                pygame.draw.ellipse(cloud_surf, col, (int(cx - rw), int(cy - rh), int(rw * 2), int(rh * 2)))
            surface.blit(cloud_surf, (0, 0))

        # Subtle floating cosmic boulders (jolt upward during heavy hits)
        for bx, by, sz, ph, jolt in self.rocks:
            ry = by + math.sin(elapsed * 1.1 + ph) * 8.0 - jolt
            pts = [(bx - sz, ry), (bx - sz * 0.4, ry - sz * 0.8), (bx + sz * 0.9, ry - sz * 0.35), (bx + sz * 0.7, ry + sz * 0.7), (bx - sz * 0.5, ry + sz * 0.6)]
            pygame.draw.polygon(surface, (48, 36, 62), [(int(x), int(y)) for x, y in pts])
            pygame.draw.polygon(surface, (116, 76, 134), [(int(x), int(y)) for x, y in pts], width=1)

        # Ambient rising fire embers
        for ex, ey, _, sz, ph in self.embers:
            pulse = 0.6 + 0.4 * math.sin(elapsed * 5.0 + ph)
            col = (255, int(120 + 95 * pulse), 48) if ex > 200 else (218, 96, 255)
            pygame.draw.circle(surface, col, (round(ex), round(ey)), max(1, round(sz * pulse)))

        # Environmental mood lighting overlay (ultimate darkening / storm tint)
        if self.lighting_alpha > 2.0:
            ov = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            ov.fill((*self.lighting_tint, int(self.lighting_alpha)))
            surface.blit(ov, (0, 0))

    def draw_props(self, surface: pygame.Surface, elapsed: float) -> None:
        for prop in self.props:
            if not prop.alive:
                continue
            sx = round(math.sin(elapsed * 60.0) * 5.0) if prop.shake > 0 else 0
            r = prop.rect.move(sx, 0)
            dmg = 1.0 - prop.hp / prop.max_hp
            if prop.kind == "pillar":
                pygame.draw.rect(surface, (52, 42, 68), r, border_radius=4)
                pygame.draw.rect(surface, (108, 84, 132), r, width=2, border_radius=4)
                pygame.draw.rect(surface, (78, 62, 98), (r.x - 6, r.y, r.w + 12, 12), border_radius=3)
                if dmg > 0.25:
                    pygame.draw.line(surface, (255, 136, 48), (r.x + 8, r.y + 18), (r.centerx + 4, r.centery), 2)
                    pygame.draw.line(surface, (255, 136, 48), (r.centerx + 4, r.centery), (r.right - 8, r.bottom - 14), 2)
            elif prop.kind == "crystal":
                pts = [(r.centerx, r.top), (r.right, r.centery - 8), (r.right - 6, r.bottom), (r.left + 6, r.bottom), (r.left, r.centery - 8)]
                glow = 0.65 + 0.35 * math.sin(elapsed * 3.8 + prop.x)
                col = (int(138 + 75 * glow), int(44 + 30 * glow), int(218 + 32 * glow))
                pygame.draw.polygon(surface, col, pts)
                pygame.draw.polygon(surface, (242, 198, 255), pts, width=2)
                if dmg > 0.3:
                    pygame.draw.line(surface, (255, 250, 220), (r.centerx, r.top + 8), (r.centerx - 6, r.bottom - 10), 2)
            else:
                pts = [(r.left, r.bottom), (r.left + 10, r.top + 6), (r.centerx + 4, r.top), (r.right - 4, r.top + 14), (r.right, r.bottom)]
                pygame.draw.polygon(surface, (62, 48, 58), pts)
                pygame.draw.polygon(surface, (148, 92, 62), pts, width=2)
                # Flickering fire on wreckage
                f_h = 10 + math.sin(elapsed * 12.0 + prop.x) * 4
                pygame.draw.polygon(surface, (255, 132, 36), [(r.centerx - 10, r.top + 8), (r.centerx, r.top - f_h), (r.centerx + 10, r.top + 8)])
                pygame.draw.polygon(surface, (255, 232, 120), [(r.centerx - 5, r.top + 8), (r.centerx, r.top - f_h * 0.55), (r.centerx + 5, r.top + 8)])
