"""AAA-style 2D VFX engine: lightning bolts, portals, beams, shocks, cracks, fire, debris."""
from __future__ import annotations

import math
import random
import pygame

INFINITY_COLORS = [
    (217, 70, 239),   # Power (Purple)
    (56, 189, 248),   # Space (Blue/Cyan)
    (239, 68, 68),    # Reality (Red)
    (249, 115, 22),   # Soul (Orange)
    (34, 197, 94),    # Time (Green)
    (253, 224, 71),   # Mind (Yellow)
]


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "size", "life", "max_life", "color", "gravity", "shrink", "additive")

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        size: float,
        life: float,
        color: tuple[int, int, int],
        gravity: float = 0.0,
        shrink: bool = True,
        additive: bool = False,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.size = size
        self.life = life
        self.max_life = max(0.01, life)
        self.color = color
        self.gravity = gravity
        self.shrink = shrink
        self.additive = additive


class RingEffect:
    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color", "flatten", "width")

    def __init__(
        self,
        x: float,
        y: float,
        max_radius: float,
        life: float,
        color: tuple[int, int, int],
        flatten: float = 0.35,
        width: int = 4,
    ) -> None:
        self.x = x
        self.y = y
        self.radius = 8.0
        self.max_radius = max_radius
        self.life = life
        self.max_life = max(0.01, life)
        self.color = color
        self.flatten = flatten
        self.width = width


class LightningBolt:
    __slots__ = ("points", "color", "core_color", "life", "max_life", "width", "branches")

    def __init__(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[int, int, int] = (96, 224, 255),
        core_color: tuple[int, int, int] = (242, 252, 255),
        life: float = 0.22,
        width: int = 5,
        jitter: float = 28.0,
        segments: int = 8,
        rng: random.Random | None = None,
    ) -> None:
        r = rng or random
        pts: list[tuple[float, float]] = [(x1, y1)]
        dx = x2 - x1
        dy = y2 - y1
        dist = max(1.0, math.hypot(dx, dy))
        nx, ny = -dy / dist, dx / dist
        for i in range(1, segments):
            t = i / segments
            env = math.sin(t * math.pi)
            off = r.uniform(-jitter, jitter) * env
            pts.append((x1 + dx * t + nx * off, y1 + dy * t + ny * off))
        pts.append((x2, y2))
        self.points = pts
        self.branches: list[list[tuple[float, float]]] = []
        # 2 crisp secondary fork branches
        for _ in range(2):
            idx = r.randint(1, max(1, len(pts) - 2))
            bx, by = pts[idx]
            ang = math.atan2(dy, dx) + r.uniform(-0.9, 0.9)
            blen = r.uniform(28.0, 82.0)
            mid_x = bx + math.cos(ang) * blen * 0.5 + r.uniform(-12, 12)
            mid_y = by + math.sin(ang) * blen * 0.5 + r.uniform(-12, 12)
            end_x = bx + math.cos(ang) * blen
            end_y = by + math.sin(ang) * blen
            self.branches.append([(bx, by), (mid_x, mid_y), (end_x, end_y)])
        self.color = color
        self.core_color = core_color
        self.life = life
        self.max_life = max(0.01, life)
        self.width = width


class GroundCrack:
    __slots__ = ("points", "color", "life", "max_life", "glow_width")

    def __init__(self, x: float, y: float, span: float, color: tuple[int, int, int], rng: random.Random) -> None:
        pts = [(x, y)]
        cur_x, cur_y = x, y
        steps = rng.randint(4, 6)
        side = -1 if rng.random() < 0.5 else 1
        for i in range(steps):
            cur_x += side * (span / steps) * rng.uniform(0.7, 1.3)
            cur_y += rng.uniform(4.0, 14.0)
            pts.append((cur_x, min(715.0, cur_y)))
        self.points = pts
        self.color = color
        self.life = 14.0
        self.max_life = 14.0
        self.glow_width = rng.randint(3, 6)


class DebrisRock:
    __slots__ = ("x", "y", "vx", "vy", "rot", "vrot", "size", "color", "life", "max_life", "pts")

    def __init__(self, x: float, y: float, vx: float, vy: float, size: float, color: tuple[int, int, int], rng: random.Random) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.rot = rng.uniform(0, 6.28)
        self.vrot = rng.uniform(-7.0, 7.0)
        self.size = size
        self.color = color
        self.life = rng.uniform(0.7, 1.6)
        self.max_life = self.life
        self.pts = [
            (math.cos(a) * size * rng.uniform(0.65, 1.15), math.sin(a) * size * rng.uniform(0.6, 1.1))
            for a in (0.0, 1.25, 2.5, 3.8, 5.1)
        ]


class CalloutText:
    """Floating combat feedback popups: CRITICAL HIT, PERFECT BLOCK, COMBO x5, etc."""

    __slots__ = ("text", "x", "y", "vy", "color", "scale", "life", "max_life")

    def __init__(self, text: str, x: float, y: float, color: tuple[int, int, int], scale: float = 1.0, life: float = 0.85) -> None:
        self.text = text
        self.x = x
        self.y = y
        self.vy = -52.0
        self.color = color
        self.scale = scale
        self.life = life
        self.max_life = max(0.01, life)


class Afterimage:
    __slots__ = ("surf", "midbottom", "life", "max_life")

    def __init__(self, surf: pygame.Surface, midbottom: tuple[int, int], life: float = 0.2) -> None:
        self.surf = surf
        self.midbottom = midbottom
        self.life = life
        self.max_life = max(0.01, life)


class BeamEffect:
    __slots__ = ("x1", "y1", "x2", "y2", "color", "width", "life", "max_life")

    def __init__(self, x1: float, y1: float, x2: float, y2: float, color: tuple[int, int, int], width: int, life: float) -> None:
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.color = color
        self.width = width
        self.life = life
        self.max_life = max(0.01, life)


class VFXEngine:
    """Centralized FX manager supporting quality scaling & cinematic toggles."""

    def __init__(self) -> None:
        self.rng = random.Random(1337)
        self.particles: list[Particle] = []
        self.rings: list[RingEffect] = []
        self.bolts: list[LightningBolt] = []
        self.cracks: list[GroundCrack] = []
        self.debris: list[DebrisRock] = []
        self.afterimages: list[Afterimage] = []
        self.beams: list[BeamEffect] = []
        self.callouts: list[CalloutText] = []
        self.flash_color: tuple[int, int, int] = (255, 255, 255)
        self.flash_alpha: float = 0.0
        self.quality: float = 1.0  # 0.5 = Low, 0.8 = Medium, 1.0 = High
        self._callout_font: pygame.font.Font | None = None

    def clear(self) -> None:
        self.particles.clear()
        self.rings.clear()
        self.bolts.clear()
        self.cracks.clear()
        self.debris.clear()
        self.afterimages.clear()
        self.beams.clear()
        self.callouts.clear()
        self.flash_alpha = 0.0

    def flash(self, color: tuple[int, int, int], alpha: float = 160.0) -> None:
        if alpha > self.flash_alpha:
            self.flash_color = color
            self.flash_alpha = min(230.0, alpha)

    def spawn_hit_sparks(self, x: float, y: float, color: tuple[int, int, int], count: int = 12, speed: float = 7.0) -> None:
        n = max(3, int(count * self.quality))
        cap = int(340 * self.quality) + 60
        if len(self.particles) > cap:
            del self.particles[:n]
        for _ in range(n):
            ang = self.rng.uniform(0, 6.283)
            spd = self.rng.uniform(speed * 0.35, speed)
            col = color if self.rng.random() < 0.65 else (255, 252, 230)
            self.particles.append(
                Particle(
                    x=x + self.rng.uniform(-6, 6),
                    y=y + self.rng.uniform(-6, 6),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - 1.2,
                    size=self.rng.uniform(2.5, 6.0),
                    life=self.rng.uniform(0.18, 0.42),
                    color=col,
                    gravity=0.14,
                    additive=True,
                )
            )

    def spawn_explosion(self, x: float, y: float, color: tuple[int, int, int], radius: float = 85.0, rock_count: int = 8) -> None:
        self.rings.append(RingEffect(x, y, radius, 0.38, color, flatten=0.85, width=6))
        self.rings.append(RingEffect(x, y, radius * 0.65, 0.28, (255, 245, 200), flatten=0.85, width=4))
        self.spawn_hit_sparks(x, y, color, count=24, speed=11.0)
        # Fire & smoke plumes
        for _ in range(max(4, int(14 * self.quality))):
            ang = self.rng.uniform(0, 6.283)
            spd = self.rng.uniform(1.2, 5.4)
            is_smoke = self.rng.random() < 0.42
            col = (56, 48, 66) if is_smoke else self.rng.choice([color, (255, 160, 48), (255, 235, 130)])
            self.particles.append(
                Particle(
                    x=x + self.rng.uniform(-14, 14),
                    y=y + self.rng.uniform(-14, 14),
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd - (1.8 if is_smoke else 0.5),
                    size=self.rng.uniform(9.0, 20.0) if is_smoke else self.rng.uniform(5.0, 12.0),
                    life=self.rng.uniform(0.45, 0.95) if is_smoke else self.rng.uniform(0.24, 0.5),
                    color=col,
                    gravity=-0.04 if is_smoke else 0.06,
                    shrink=not is_smoke,
                    additive=not is_smoke,
                )
            )
        self.spawn_debris(x, y, rock_count)
        self.flash(color, 105.0)

    def spawn_dust(self, x: float, y: float, count: int = 8, spread: float = 4.2, color: tuple[int, int, int] = (205, 194, 218)) -> None:
        for _ in range(max(2, int(count * self.quality))):
            self.particles.append(
                Particle(
                    x=x + self.rng.uniform(-16, 16),
                    y=y - self.rng.uniform(1, 8),
                    vx=self.rng.uniform(-spread, spread),
                    vy=self.rng.uniform(-3.6, -0.6),
                    size=self.rng.uniform(5.0, 11.5),
                    life=self.rng.uniform(0.28, 0.58),
                    color=color,
                    gravity=0.04,
                )
            )

    def spawn_debris(self, x: float, y: float, count: int = 6) -> None:
        for _ in range(max(2, int(count * self.quality))):
            col = self.rng.choice([(78, 62, 92), (56, 44, 72), (108, 86, 118)])
            self.debris.append(
                DebrisRock(
                    x=x + self.rng.uniform(-22, 22),
                    y=y - self.rng.uniform(2, 16),
                    vx=self.rng.uniform(-7.5, 7.5),
                    vy=self.rng.uniform(-12.5, -4.5),
                    size=self.rng.uniform(5.0, 12.5),
                    color=col,
                    rng=self.rng,
                )
            )

    def spawn_crack(self, x: float, y: float, span: float = 110.0, color: tuple[int, int, int] = (255, 128, 48)) -> None:
        if len(self.cracks) > 22:
            self.cracks.pop(0)
        for _ in range(2):
            self.cracks.append(GroundCrack(x, y + 4, span, color, self.rng))

    def spawn_lightning(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: tuple[int, int, int] = (96, 224, 255),
        width: int = 5,
        life: float = 0.22,
        jitter: float = 28.0,
        core_color: tuple[int, int, int] = (242, 252, 255),
    ) -> None:
        self.bolts.append(LightningBolt(x1, y1, x2, y2, color=color, core_color=core_color, width=width, life=life, jitter=jitter, rng=self.rng))

    def spawn_fireworks(self, x: float, y: float, palette: list[tuple[int, int, int]] | None = None) -> None:
        colors = palette or INFINITY_COLORS
        col = self.rng.choice(colors)
        self.rings.append(RingEffect(x, y, 72, 0.45, col, flatten=1.0, width=3))
        for i in range(max(8, int(20 * self.quality))):
            ang = (i / 20.0) * 6.283 + self.rng.uniform(-0.1, 0.1)
            spd = self.rng.uniform(3.2, 8.8)
            self.particles.append(
                Particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd, self.rng.uniform(3.0, 5.5), self.rng.uniform(0.55, 1.05), col, gravity=0.1, additive=True)
            )

    def spawn_callout(self, text: str, x: float, y: float, color: tuple[int, int, int], scale: float = 1.0) -> None:
        self.callouts.append(CalloutText(text, x, y, color, scale=scale))

    def spawn_afterimage(self, surf: pygame.Surface, midbottom: tuple[int, int], life: float = 0.18) -> None:
        if len(self.afterimages) > 18:
            self.afterimages.pop(0)
        self.afterimages.append(Afterimage(surf, midbottom, life=life))

    def spawn_beam(self, x1: float, y1: float, x2: float, y2: float, color: tuple[int, int, int], width: int = 22, life: float = 0.25) -> None:
        self.beams.append(BeamEffect(x1, y1, x2, y2, color, width, life))

    def update(self, dt: float, step: float, floor_y: float = 580.0) -> None:
        for p in self.particles[:]:
            p.life -= dt
            if p.life <= 0:
                self.particles.remove(p)
                continue
            p.vy += p.gravity * step
            p.x += p.vx * step
            p.y += p.vy * step

        for r in self.rings[:]:
            r.life -= dt
            if r.life <= 0:
                self.rings.remove(r)
                continue
            prog = 1.0 - r.life / r.max_life
            r.radius = 8.0 + (r.max_radius - 8.0) * (1.0 - (1.0 - prog) ** 2)

        for b in self.bolts[:]:
            b.life -= dt
            if b.life <= 0:
                self.bolts.remove(b)

        for c in self.cracks[:]:
            c.life -= dt
            if c.life <= 0:
                self.cracks.remove(c)

        for d in self.debris[:]:
            d.life -= dt
            if d.life <= 0:
                self.debris.remove(d)
                continue
            d.vy += 0.48 * step
            d.x += d.vx * step
            d.y += d.vy * step
            d.rot += d.vrot * dt
            if d.y > floor_y + 4 and d.vy > 0:
                d.y = floor_y + 4
                d.vy *= -0.42
                d.vx *= 0.72

        for a in self.afterimages[:]:
            a.life -= dt
            if a.life <= 0:
                self.afterimages.remove(a)

        for bm in self.beams[:]:
            bm.life -= dt
            if bm.life <= 0:
                self.beams.remove(bm)

        for co in self.callouts[:]:
            co.life -= dt
            if co.life <= 0:
                self.callouts.remove(co)
                continue
            co.y += co.vy * dt
            co.vy *= 0.94

        if self.flash_alpha > 0:
            self.flash_alpha = max(0.0, self.flash_alpha - dt * 480.0)

    def draw_portal(self, surface: pygame.Surface, cx: float, cy: float, radius: float, elapsed: float, color: tuple[int, int, int] = (182, 72, 255)) -> None:
        """Animated swirling dimensional portal vortex."""
        if radius < 4:
            return
        r = int(radius)
        surf = pygame.Surface((r * 2 + 24, r * 2 + 24), pygame.SRCALPHA)
        mc = r + 12
        # Outer cosmic glow rings
        for ring_i in range(4):
            rr = max(6, int(r * (1.0 - ring_i * 0.16)))
            alpha = 90 + ring_i * 38
            pygame.draw.ellipse(surf, (*color, alpha), (mc - int(rr * 0.68), mc - rr, int(rr * 1.36), rr * 2), width=max(2, 6 - ring_i))
        # Dark void center
        pygame.draw.ellipse(surf, (18, 6, 36, 235), (mc - int(r * 0.42), mc - int(r * 0.62), int(r * 0.84), int(r * 1.24)))
        # Rotating energy spiral sparks
        for i in range(18):
            ang = elapsed * 5.2 + i * (6.283 / 18.0)
            dist = r * (0.48 + 0.42 * math.sin(elapsed * 3.0 + i))
            sx = mc + math.cos(ang) * dist * 0.68
            sy = mc + math.sin(ang) * dist
            scol = (255, 224, 130) if i % 3 == 0 else (238, 170, 255)
            pygame.draw.circle(surf, scol, (int(sx), int(sy)), 3)
        surface.blit(surf, surf.get_rect(center=(round(cx), round(cy))))

    def draw_ground_cracks(self, surface: pygame.Surface, ox: int, oy: int) -> None:
        for c in self.cracks:
            alpha = max(0, min(255, int(230 * min(1.0, c.life / 3.0))))
            pts = [(round(px + ox), round(py + oy)) for px, py in c.points]
            if len(pts) < 2:
                continue
            pygame.draw.lines(surface, (18, 8, 28), False, pts, c.glow_width + 4)
            col = (int(c.color[0] * alpha / 255), int(c.color[1] * alpha / 255), int(c.color[2] * alpha / 255))
            pygame.draw.lines(surface, col, False, pts, c.glow_width)
            core = (min(255, col[0] + 60), min(255, col[1] + 80), min(255, col[2] + 60))
            pygame.draw.lines(surface, core, False, pts, 1)

    def draw_under(self, surface: pygame.Surface, ox: int, oy: int) -> None:
        """Render afterimages, shockwave rings, and cracks behind fighters."""
        self.draw_ground_cracks(surface, ox, oy)
        for a in self.afterimages:
            g = a.surf.copy()
            g.set_alpha(max(0, round(155 * (a.life / a.max_life))))
            surface.blit(g, g.get_rect(midbottom=(a.midbottom[0] + ox, a.midbottom[1] + oy)))

        for r in self.rings:
            alpha = max(0, round(235 * (r.life / r.max_life)))
            rw = max(4, round(r.radius * 2))
            rh = max(4, round(r.radius * 2 * r.flatten))
            rs = pygame.Surface((rw + 8, rh + 8), pygame.SRCALPHA)
            pygame.draw.ellipse(rs, (*r.color, alpha), (4, 4, rw, rh), width=r.width)
            surface.blit(rs, rs.get_rect(center=(round(r.x + ox), round(r.y + oy))))

    def draw_over(self, surface: pygame.Surface, ox: int, oy: int) -> None:
        """Render beams, lightning bolts, debris, particles, and floating callouts."""
        for bm in self.beams:
            ratio = max(0.0, bm.life / bm.max_life)
            w = max(2, round(bm.width * ratio))
            p1 = (round(bm.x1 + ox), round(bm.y1 + oy))
            p2 = (round(bm.x2 + ox), round(bm.y2 + oy))
            pygame.draw.line(surface, bm.color, p1, p2, w + 10)
            pygame.draw.line(surface, (255, 245, 255), p1, p2, max(2, w // 2))

        for b in self.bolts:
            ratio = max(0.0, b.life / b.max_life)
            pts = [(round(px + ox), round(py + oy)) for px, py in b.points]
            gw = max(2, round((b.width + 6) * ratio))
            cw = max(1, round(b.width * ratio))
            pygame.draw.lines(surface, b.color, False, pts, gw)
            pygame.draw.lines(surface, b.core_color, False, pts, cw)
            for br in b.branches:
                bpts = [(round(px + ox), round(py + oy)) for px, py in br]
                pygame.draw.lines(surface, b.color, False, bpts, max(1, gw // 2))
                pygame.draw.lines(surface, b.core_color, False, bpts, 1)

        for d in self.debris:
            c, s = math.cos(d.rot), math.sin(d.rot)
            pts = [(round(d.x + px * c - py * s + ox), round(d.y + px * s + py * c + oy)) for px, py in d.pts]
            pygame.draw.polygon(surface, d.color, pts)
            pygame.draw.polygon(surface, (18, 12, 26), pts, width=1)

        for p in self.particles:
            ratio = max(0.0, p.life / p.max_life)
            rad = max(1, round(p.size * (ratio if p.shrink else 1.0)))
            ps = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
            alpha = max(0, min(255, round((240 if p.additive else 185) * ratio)))
            pygame.draw.circle(ps, (*p.color, alpha), (rad, rad), rad)
            if p.additive and rad >= 3:
                pygame.draw.circle(ps, (255, 255, 245, alpha), (rad, rad), max(1, rad // 2))
            surface.blit(ps, (round(p.x - rad + ox), round(p.y - rad + oy)))

        if self.callouts:
            if self._callout_font is None:
                self._callout_font = pygame.font.Font(None, 40)
            for co in self.callouts:
                ratio = max(0.0, co.life / co.max_life)
                surf = self._callout_font.render(co.text, True, co.color)
                if abs(co.scale - 1.0) > 0.05:
                    surf = pygame.transform.smoothscale(
                        surf,
                        (max(8, int(surf.get_width() * co.scale)), max(8, int(surf.get_height() * co.scale))),
                    )
                shadow = self._callout_font.render(co.text, True, (12, 8, 22))
                if abs(co.scale - 1.0) > 0.05:
                    shadow = pygame.transform.smoothscale(shadow, surf.get_size())
                alpha = max(0, min(255, round(255 * min(1.0, ratio * 1.8))))
                surf.set_alpha(alpha)
                shadow.set_alpha(alpha)
                rect = surf.get_rect(center=(round(co.x + ox), round(co.y + oy)))
                surface.blit(shadow, (rect.x + 2, rect.y + 3))
                surface.blit(surf, rect)

    def draw_screen_flash(self, surface: pygame.Surface) -> None:
        if self.flash_alpha > 2.0:
            fl = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            fl.fill((*self.flash_color, int(self.flash_alpha)))
            surface.blit(fl, (0, 0))
