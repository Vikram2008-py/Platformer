"""Cinematic camera with dynamic framing, zoom, shake, hit-stop, and slow motion."""
from __future__ import annotations

import random
import pygame


class CinematicCamera:
    """Tracks fighters smoothly and supports movie-style zooms & slow-mo impact cuts."""

    def __init__(self, width: int = 1280, height: int = 720) -> None:
        self.width = width
        self.height = height
        self.cx = width * 0.5
        self.cy = height * 0.54
        self.zoom = 1.0
        self.target_cx = self.cx
        self.target_cy = self.cy
        self.target_zoom = 1.0
        self.shake_mag = 0.0
        self.shake_timer = 0.0
        self.shake_duration = 0.16
        self.shake_enabled = True
        self.hitstop_timer = 0.0
        self.slowmo_timer = 0.0
        self.slowmo_scale = 0.35
        self.cinematic_override = False
        self.cinematic_timer = 0.0
        self._rng = random.Random(55)
        self.offset_x = 0
        self.offset_y = 0

    def reset(self) -> None:
        self.cx = self.width * 0.5
        self.cy = self.height * 0.54
        self.zoom = 1.0
        self.target_cx = self.cx
        self.target_cy = self.cy
        self.target_zoom = 1.0
        self.shake_mag = 0.0
        self.shake_timer = 0.0
        self.hitstop_timer = 0.0
        self.slowmo_timer = 0.0
        self.cinematic_override = False
        self.cinematic_timer = 0.0
        self.offset_x = 0
        self.offset_y = 0

    def add_shake(self, magnitude: float, duration: float = 0.16) -> None:
        if not self.shake_enabled:
            return
        if magnitude >= self.shake_mag or self.shake_timer <= 0:
            self.shake_mag = magnitude
            self.shake_timer = duration
            self.shake_duration = max(0.05, duration)

    def trigger_hitstop(self, duration: float = 0.06) -> None:
        self.hitstop_timer = max(self.hitstop_timer, duration)

    def trigger_slowmo(self, duration: float = 0.45, scale: float = 0.35) -> None:
        self.slowmo_timer = max(self.slowmo_timer, duration)
        self.slowmo_scale = scale

    def focus_point(self, x: float, y: float, zoom: float = 1.45, duration: float = 0.8) -> None:
        self.cinematic_override = True
        self.cinematic_timer = duration
        self.target_cx = x
        self.target_cy = y
        self.target_zoom = max(1.0, min(1.85, zoom))

    def track_fighters(self, x1: float, y1: float, x2: float, y2: float) -> None:
        if self.cinematic_override:
            return
        mid_x = (x1 + x2) * 0.5
        mid_y = (y1 + y2) * 0.5 - 52.0
        dist = abs(x1 - x2)
        desired_zoom = 1.18 - max(0.0, (dist - 220.0) / 1000.0)
        desired_zoom = max(1.0, min(1.22, desired_zoom))
        self.target_cx = max(self.width * 0.36, min(self.width * 0.64, mid_x))
        self.target_cy = max(self.height * 0.38, min(self.height * 0.58, mid_y))
        self.target_zoom = desired_zoom

    def effective_dt(self, raw_dt: float) -> float:
        """Advance hit-stop/slow-mo timers and return simulation dt."""
        if self.hitstop_timer > 0:
            self.hitstop_timer = max(0.0, self.hitstop_timer - raw_dt)
            return 0.0
        if self.slowmo_timer > 0:
            self.slowmo_timer = max(0.0, self.slowmo_timer - raw_dt)
            return raw_dt * self.slowmo_scale
        return raw_dt

    def update(self, raw_dt: float) -> None:
        if self.cinematic_override:
            self.cinematic_timer -= raw_dt
            if self.cinematic_timer <= 0:
                self.cinematic_override = False

        rate = min(1.0, raw_dt * 6.5)
        self.cx += (self.target_cx - self.cx) * rate
        self.cy += (self.target_cy - self.cy) * rate
        self.zoom += (self.target_zoom - self.zoom) * rate

        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - raw_dt)
            decay = self.shake_timer / max(0.05, self.shake_duration)
            self.offset_x = round(self._rng.uniform(-1.0, 1.0) * self.shake_mag * decay)
            self.offset_y = round(self._rng.uniform(-1.0, 1.0) * self.shake_mag * decay)
            if self.shake_timer <= 0:
                self.shake_mag = 0.0
        else:
            self.offset_x = 0
            self.offset_y = 0

    def compose(self, world_surf: pygame.Surface, dest: pygame.Surface) -> None:
        """Project world surface onto screen with smooth dynamic zoom and shake."""
        if self.zoom <= 1.015 and abs(self.cx - self.width * 0.5) < 4 and abs(self.cy - self.height * 0.5) < 4:
            dest.fill((8, 6, 18))
            dest.blit(world_surf, (self.offset_x, self.offset_y))
            return

        cw = max(120, int(self.width / self.zoom))
        ch = max(80, int(self.height / self.zoom))
        left = int(self.cx - cw * 0.5)
        top = int(self.cy - ch * 0.5)
        left = max(0, min(self.width - cw, left))
        top = max(0, min(self.height - ch, top))
        sub = world_surf.subsurface(pygame.Rect(left, top, cw, ch))
        scaled = pygame.transform.smoothscale(sub, (self.width, self.height))
        dest.blit(scaled, (self.offset_x, self.offset_y))
