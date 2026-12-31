"""Real-time dynamic spatial audio engine for THOR VS THANOS.

Supports:
- Organized variation pools (anti-repetition + subtle volume variance)
- Stereo spatial panning & distance attenuation from world coordinates
- 5 independent volume buses: master, music, sfx (combat), voice, ambience + mute
- Priority-based voice pool (prevents clipping/distortion during rapid combos)
- Per-event cooldowns & delayed scheduled layers (e.g. build -> silence -> SNAP -> aftermath)
- Dynamic music transitions (intro/battle/intense/ultimate/victory/defeat) & ducking
- Dynamic environmental ambience beds (wind/storm/fire/cosmic_drone)
- Lightweight event subscription bus (deduplicated) & safe browser autoplay unlock
- Full backwards compatibility with legacy play_sfx / play_music helpers
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Callable
import pygame

AUDIO_DIR = Path(__file__).resolve().parent / "assets" / "audio"

# Backwards-compatible aliases so existing callers continue working seamlessly
LEGACY_ALIASES: dict[str, str] = {
    "punch_light": "impacts/hit_light",
    "punch_heavy": "impacts/hit_heavy",
    "hammer_hit": "impacts/hammer_hit",
    "thunder": "thor/lightning/thunder",
    "lightning": "thor/lightning/zap",
    "explosion": "explosions/exp_big",
    "energy_charge": "thor/lightning/charge",
    "energy_blast": "thanos/attacks/energy_blast",
    "portal": "ambience/cosmic_drone_loop",
    "footstep": "thor/movement/footstep",
    "ground_slam": "thanos/attacks/ground_smash",
    "whoosh": "impacts/miss_whoosh",
    "shield_block": "impacts/block_normal",
    "perfect_block": "impacts/block_perfect",
    "teleport": "thanos/movement/dodge",
    "grapple": "thanos/attacks/grapple_throw",
    "snap": "thanos/ultimate/snap",
    "ko_impact": "explosions/exp_big",
    "countdown_beep": "interface/countdown_beep",
    "fight_horn": "interface/fight_horn",
    "victory_fanfare": "interface/ult_ready",
    "defeat_sting": "thanos/reactions/ko_fall",
    "ui_click": "interface/ui_click",
}

BUS_NAMES = ("master", "music", "sfx", "voice", "ambience")


class _ActiveVoice:
    __slots__ = ("channel", "priority", "event_key", "started_at")

    def __init__(self, channel: pygame.mixer.Channel, priority: int, event_key: str, started_at: float) -> None:
        self.channel = channel
        self.priority = priority
        self.event_key = event_key
        self.started_at = started_at


class _ScheduledLayer:
    __slots__ = ("delay", "event_key", "x", "bus", "volume", "priority", "cooldown")

    def __init__(self, delay: float, event_key: str, x: float, bus: str, volume: float, priority: int, cooldown: float) -> None:
        self.delay = delay
        self.event_key = event_key
        self.x = x
        self.bus = bus
        self.volume = volume
        self.priority = priority
        self.cooldown = cooldown


class AudioEngine:
    """Centralized real-time cinematic audio manager for pygame + pygbag."""

    AMBIENCE_KEYS = ("wind", "storm", "fire", "cosmic")

    def __init__(self, listener_width: float = 1280.0) -> None:
        self.available = False
        self.unlocked = False
        self.muted = False
        self.listener_width = max(1.0, listener_width)
        self.listener_x = listener_width * 0.5

        # Independent volume buses
        self.master_volume = 0.85
        self.music_volume = 0.52
        self.sfx_volume = 0.78
        self.voice_volume = 0.80
        self.ambience_volume = 0.38

        self.current_track: str | None = None
        self._music_paths: dict[str, Path] = {}
        self._pools: dict[str, list[pygame.mixer.Sound]] = {}
        self._last_variant: dict[str, int] = {}
        self._last_played: dict[str, float] = {}
        self._active_voices: list[_ActiveVoice] = []
        self._scheduled: list[_ScheduledLayer] = []
        self._subscribers: dict[str, list[Callable]] = {}
        self._rng = random.Random(3001)
        self._clock = 0.0

        # Music & ambience dynamic modulation
        self._duck_timer = 0.0
        self._duck_level = 1.0          # 0.0 = dramatic silence, 1.0 = full volume
        self._target_duck = 1.0
        self._ambience_channels: dict[str, pygame.mixer.Channel] = {}
        self._ambience_sounds: dict[str, pygame.mixer.Sound] = {}
        self._ambience_targets: dict[str, float] = {k: 0.0 for k in self.AMBIENCE_KEYS}
        self._ambience_levels: dict[str, float] = {k: 0.0 for k in self.AMBIENCE_KEYS}
        self._shield_channel: pygame.mixer.Channel | None = None
        self._sfx_channels: list[pygame.mixer.Channel] = []
        self._ambience_started = False

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(24)
            self.available = True
        except Exception:
            self.available = False
            return

        # Reserve channels: 0..3 ambience loops, 4 shield hum, 5..23 prioritized SFX/voice pool
        try:
            for idx, key in enumerate(self.AMBIENCE_KEYS):
                self._ambience_channels[key] = pygame.mixer.Channel(idx)
            self._shield_channel = pygame.mixer.Channel(4)
            self._sfx_channels = [pygame.mixer.Channel(i) for i in range(5, 24)]
        except Exception:
            self._sfx_channels = []

        self._load_library()
        self.apply_volumes()

    # -----------------------------------------------------------------------
    # Asset discovery & grouping into variation pools
    # -----------------------------------------------------------------------
    def _load_library(self) -> None:
        if not AUDIO_DIR.exists():
            return
        for ext in (".ogg", ".wav"):
            for path in sorted(AUDIO_DIR.rglob(f"*{ext}")):
                rel = path.relative_to(AUDIO_DIR).with_suffix("").as_posix()
                if rel.startswith("music/"):
                    short = rel.split("/", 1)[1]
                    self._music_paths.setdefault(short, path)
                    continue
                if rel.startswith("ambience/"):
                    try:
                        snd = pygame.mixer.Sound(str(path))
                        if "wind" in rel:
                            self._ambience_sounds.setdefault("wind", snd)
                        elif "storm" in rel:
                            self._ambience_sounds.setdefault("storm", snd)
                        elif "fire" in rel:
                            self._ambience_sounds.setdefault("fire", snd)
                        elif "cosmic" in rel:
                            self._ambience_sounds.setdefault("cosmic", snd)
                    except Exception:
                        pass
                # Group numbered variations like `footstep_0`, `footstep_1`, `footstep_2` into pool `footstep`
                base = rel
                if "_" in rel.rsplit("/", 1)[-1]:
                    head, tail = rel.rsplit("_", 1)
                    if tail.isdigit():
                        base = head
                try:
                    snd = pygame.mixer.Sound(str(path))
                    self._pools.setdefault(base, []).append(snd)
                except Exception:
                    pass

    # -----------------------------------------------------------------------
    # Browser autoplay unlock & volume bus control
    # -----------------------------------------------------------------------
    def unlock(self) -> None:
        """Resume/initialize looping ambience safely on first user gesture."""
        if not self.available or self.unlocked:
            return
        self.unlocked = True
        self._start_ambience_loops()
        if self.current_track is not None:
            try:
                pygame.mixer.music.set_volume(self._effective_music_gain())
            except Exception:
                pass

    def _start_ambience_loops(self) -> None:
        if not self.available or self._ambience_started:
            return
        self._ambience_started = True
        for key, ch in self._ambience_channels.items():
            snd = self._ambience_sounds.get(key)
            if snd is not None:
                try:
                    ch.set_volume(0.0, 0.0)
                    ch.play(snd, loops=-1)
                except Exception:
                    pass

    def _bus_gain(self, bus: str) -> float:
        if self.muted:
            return 0.0
        base = {
            "music": self.music_volume,
            "sfx": self.sfx_volume,
            "voice": self.voice_volume,
            "ambience": self.ambience_volume,
            "master": 1.0,
        }.get(bus, self.sfx_volume)
        return max(0.0, min(1.0, self.master_volume * base))

    def _effective_music_gain(self) -> float:
        return max(0.0, min(1.0, self._bus_gain("music") * self._duck_level))

    def _set_stereo(self, channel: pygame.mixer.Channel, gain: float, pan: float) -> None:
        """Constant-power stereo panning (-1.0 left .. 0.0 center .. +1.0 right)."""
        p = max(-1.0, min(1.0, pan))
        angle = (p + 1.0) * (math.pi * 0.25)
        left = gain * math.cos(angle)
        right = gain * math.sin(angle)
        try:
            channel.set_volume(left, right)
        except TypeError:
            try:
                channel.set_volume(gain)
            except Exception:
                pass
        except Exception:
            pass

    def apply_volumes(self) -> None:
        if not self.available:
            return
        try:
            pygame.mixer.music.set_volume(self._effective_music_gain())
        except Exception:
            pass
        amb_base = self._bus_gain("ambience") * self._duck_level
        for key, ch in self._ambience_channels.items():
            lvl = self._ambience_levels.get(key, 0.0) * amb_base
            pan = -0.35 if key == "cosmic" else (0.35 if key == "storm" else 0.0)
            self._set_stereo(ch, lvl, pan)

    def set_volume(self, bus: str, value: float) -> None:
        v = max(0.0, min(1.0, value))
        if bus == "master":
            self.master_volume = v
        elif bus == "music":
            self.music_volume = v
        elif bus == "sfx":
            self.sfx_volume = v
        elif bus == "voice":
            self.voice_volume = v
        elif bus == "ambience":
            self.ambience_volume = v
        self.apply_volumes()

    def set_music_volume(self, value: float) -> None:
        self.set_volume("music", value)

    def set_sfx_volume(self, value: float) -> None:
        self.set_volume("sfx", value)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        self.apply_volumes()
        return self.muted

    # -----------------------------------------------------------------------
    # Music & dramatic silence / ducking
    # -----------------------------------------------------------------------
    def play_music(self, track: str, loops: int = -1, fade_ms: int = 450) -> None:
        if not self.available:
            return
        key = track.removeprefix("music_").removeprefix("music/")
        if self.current_track == key:
            return
        path = self._music_paths.get(key)
        if path is None:
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self._effective_music_gain())
            pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            self.current_track = key
        except Exception:
            pass

    def stop_music(self, fade_ms: int = 300) -> None:
        if not self.available:
            return
        try:
            if fade_ms > 0:
                pygame.mixer.music.fadeout(fade_ms)
            else:
                pygame.mixer.music.stop()
            self.current_track = None
        except Exception:
            pass

    def duck(self, level: float, duration: float) -> None:
        """Briefly dip music & ambience (e.g. dramatic silence right before Infinity Snap!)."""
        self._target_duck = max(0.0, min(1.0, level))
        self._duck_timer = max(self._duck_timer, duration)
        if level <= 0.05:
            self._duck_level = level
            self.apply_volumes()

    def set_ambience_mix(self, wind: float = 0.3, storm: float = 0.2, fire: float = 0.25, cosmic: float = 0.22) -> None:
        self._ambience_targets["wind"] = max(0.0, min(1.0, wind))
        self._ambience_targets["storm"] = max(0.0, min(1.0, storm))
        self._ambience_targets["fire"] = max(0.0, min(1.0, fire))
        self._ambience_targets["cosmic"] = max(0.0, min(1.0, cosmic))

    def set_shield_hum(self, active: bool, world_x: float = 640.0) -> None:
        if not self.available or self._shield_channel is None:
            return
        pool = self._pools.get("thanos/attacks/shield_hum")
        if not pool:
            return
        try:
            if active:
                if not self._shield_channel.get_busy():
                    self._shield_channel.play(pool[0], loops=-1)
                pan, atten = self._spatial_params(world_x)
                self._set_stereo(self._shield_channel, self._bus_gain("sfx") * 0.42 * atten, pan)
            elif self._shield_channel.get_busy():
                self._shield_channel.fadeout(90)
        except Exception:
            pass

    # -----------------------------------------------------------------------
    # Spatial calculation, prioritized voice pool & variation selection
    # -----------------------------------------------------------------------
    def _spatial_params(self, world_x: float | None) -> tuple[float, float]:
        if world_x is None:
            return (0.0, 1.0)
        pan = (world_x - self.listener_width * 0.5) / (self.listener_width * 0.5)
        pan = max(-0.92, min(0.92, pan))
        dist = abs(world_x - self.listener_x) / (self.listener_width * 0.85)
        atten = max(0.45, 1.0 - dist * 0.42)
        return (pan, atten)

    def _pick_variant(self, key: str, pool: list[pygame.mixer.Sound]) -> pygame.mixer.Sound:
        if len(pool) == 1:
            return pool[0]
        prev = self._last_variant.get(key, -1)
        idx = self._rng.randrange(len(pool))
        if idx == prev:
            idx = (idx + 1) % len(pool)
        self._last_variant[key] = idx
        return pool[idx]

    def _acquire_channel(self, priority: int) -> pygame.mixer.Channel | None:
        if not self._sfx_channels:
            try:
                return pygame.mixer.find_channel(True)
            except Exception:
                return None
        # Prefer free channel
        for ch in self._sfx_channels:
            try:
                if not ch.get_busy():
                    return ch
            except Exception:
                return ch
        # Voice stealing: replace oldest lowest-priority voice if caller >= its priority
        self._active_voices = [v for v in self._active_voices if getattr(v.channel, "get_busy", lambda: False)()]
        if self._active_voices:
            victim = min(self._active_voices, key=lambda v: (v.priority, v.started_at))
            if priority >= victim.priority:
                try:
                    victim.channel.stop()
                except Exception:
                    pass
                self._active_voices.remove(victim)
                return victim.channel
        return None

    # -----------------------------------------------------------------------
    # Public playback API
    # -----------------------------------------------------------------------
    def play_event(
        self,
        event_key: str,
        x: float | None = None,
        bus: str = "sfx",
        volume: float = 1.0,
        priority: int = 2,
        cooldown: float = 0.045,
        jitter: float = 0.09,
    ) -> bool:
        """Play a variation-pooled, spatially panned, cooldown-gated sound event."""
        if not self.available or self.muted:
            return False
        resolved = LEGACY_ALIASES.get(event_key, event_key)
        pool = self._pools.get(resolved)
        if not pool:
            return False
        last = self._last_played.get(resolved, -999.0)
        if self._clock - last < cooldown:
            return False
        ch = self._acquire_channel(priority)
        if ch is None:
            return False
        snd = self._pick_variant(resolved, pool)
        pan, atten = self._spatial_params(x)
        var_mul = 1.0 + self._rng.uniform(-jitter, jitter)
        gain = max(0.0, min(1.0, self._bus_gain(bus) * volume * atten * var_mul))
        if gain <= 0.005:
            return False
        try:
            ch.play(snd)
            self._set_stereo(ch, gain, pan)
            self._last_played[resolved] = self._clock
            self._active_voices.append(_ActiveVoice(ch, priority, resolved, self._clock))
            self.emit("sound_played", event_key=resolved, x=x, gain=gain)
            return True
        except Exception:
            return False

    def schedule_layer(
        self,
        delay: float,
        event_key: str,
        x: float | None = 640.0,
        bus: str = "sfx",
        volume: float = 1.0,
        priority: int = 2,
        cooldown: float = 0.03,
    ) -> None:
        if delay <= 0.001:
            self.play_event(event_key, x=x, bus=bus, volume=volume, priority=priority, cooldown=cooldown)
        elif len(self._scheduled) < 48:
            self._scheduled.append(_ScheduledLayer(delay, event_key, 640.0 if x is None else x, bus, volume, priority, cooldown))

    def play_layers(self, layers: list[tuple], x: float | None = None) -> None:
        """Play synchronized multi-layer stack: tuples of (event_key, volume, delay, bus, priority)."""
        for item in layers:
            ek = item[0]
            vol = item[1] if len(item) > 1 else 1.0
            delay = item[2] if len(item) > 2 else 0.0
            bus = item[3] if len(item) > 3 else "sfx"
            prio = item[4] if len(item) > 4 else 3
            self.schedule_layer(delay, ek, x=x, bus=bus, volume=vol, priority=prio)

    def play_sfx(self, name: str, volume_scale: float = 1.0, x: float | None = None) -> None:
        """Backwards-compatible alias routed through the spatial voice-pooled engine."""
        self.play_event(name, x=x, bus="sfx", volume=volume_scale, priority=2)

    def play_hit_stack(
        self,
        attacker_char: str,
        defender_char: str,
        x: float,
        is_heavy: bool = False,
        is_crit: bool = False,
        is_counter: bool = False,
        is_ultimate: bool = False,
        is_ko: bool = False,
        uses_lightning: bool = False,
    ) -> None:
        """Character-specific layered collision audio synced to exact hit frame."""
        layers: list[tuple] = []
        if is_ko:
            layers.extend([
                ("explosions/exp_big", 1.0, 0.0, "sfx", 5),
                ("impacts/bass_sub", 1.0, 0.0, "sfx", 5),
                (f"{defender_char}/reactions/ko_fall", 0.9, 0.14, "voice", 5),
                ("impacts/debris", 0.65, 0.28, "sfx", 2),
            ])
        elif is_ultimate:
            layers.extend([
                ("impacts/bass_sub", 1.0, 0.0, "sfx", 5),
                ("explosions/exp_big", 0.95, 0.0, "sfx", 5),
                ("explosions/ground_crack", 0.85, 0.06, "sfx", 4),
                ("impacts/debris", 0.72, 0.22, "sfx", 3),
                (f"{defender_char}/reactions/grunt_hit", 0.9, 0.05, "voice", 4),
            ])
        else:
            if attacker_char == "thor":
                layers.append(("impacts/hammer_hit" if is_heavy else "thor/attacks/light_punch", 0.92 if is_heavy else 0.78, 0.0, "sfx", 4))
                if uses_lightning or is_heavy:
                    layers.append(("thor/lightning/zap", 0.72, 0.02, "sfx", 3))
            else:
                layers.append(("thanos/attacks/heavy_punch" if is_heavy else "thanos/attacks/light_punch", 0.95 if is_heavy else 0.82, 0.0, "sfx", 4))
                layers.append(("impacts/hit_heavy" if is_heavy else "impacts/hit_light", 0.75, 0.0, "sfx", 3))
            if is_heavy:
                layers.append(("impacts/bass_sub", 0.88, 0.0, "sfx", 4))
                layers.append(("explosions/ground_crack", 0.68, 0.05, "sfx", 3))
                layers.append(("impacts/debris", 0.55, 0.2, "sfx", 2))
            layers.append((f"{defender_char}/reactions/grunt_hit", 0.78 if is_heavy else 0.58, 0.03, "voice", 3))

        if is_crit:
            layers.append(("impacts/crit_hit", 0.92, 0.0, "sfx", 5))
        elif is_counter:
            layers.append(("impacts/counter_hit", 0.85, 0.0, "sfx", 4))

        self.play_layers(layers, x=x)

    # -----------------------------------------------------------------------
    # Update loop (scheduled layers, ducking recovery, dynamic ambience mix)
    # -----------------------------------------------------------------------
    def update(self, dt: float) -> None:
        if not self.available:
            return
        self._clock += dt

        # Fire delayed synchronized layers
        if self._scheduled:
            remaining: list[_ScheduledLayer] = []
            for item in self._scheduled:
                item.delay -= dt
                if item.delay <= 0:
                    self.play_event(item.event_key, x=item.x, bus=item.bus, volume=item.volume, priority=item.priority, cooldown=item.cooldown)
                else:
                    remaining.append(item)
            self._scheduled = remaining

        # Ducking recovery
        if self._duck_timer > 0:
            self._duck_timer = max(0.0, self._duck_timer - dt)
            if self._duck_timer <= 0:
                self._target_duck = 1.0
        self._duck_level += (self._target_duck - self._duck_level) * min(1.0, dt * 4.5)

        # Smooth ambience bed transitions
        for key in self.AMBIENCE_KEYS:
            tgt = self._ambience_targets[key]
            cur = self._ambience_levels[key]
            self._ambience_levels[key] = cur + (tgt - cur) * min(1.0, dt * 3.0)

        # Prune finished voices & refresh volumes
        if self._active_voices:
            self._active_voices = [v for v in self._active_voices if getattr(v.channel, "get_busy", lambda: False)()]
        self.apply_volumes()

    # -----------------------------------------------------------------------
    # Event subscription & cleanup
    # -----------------------------------------------------------------------
    def subscribe(self, event_name: str, callback: Callable) -> None:
        listeners = self._subscribers.setdefault(event_name, [])
        if callback not in listeners:
            listeners.append(callback)

    def emit(self, event_name: str, **payload) -> None:
        for cb in self._subscribers.get(event_name, ()):
            try:
                cb(**payload)
            except Exception:
                pass

    def stop_all_sfx(self) -> None:
        self._scheduled.clear()
        self._active_voices.clear()
        if not self.available:
            return
        for ch in self._sfx_channels:
            try:
                ch.stop()
            except Exception:
                pass
        if self._shield_channel:
            try:
                self._shield_channel.stop()
            except Exception:
                pass

    def dispose(self) -> None:
        self.stop_all_sfx()
        self.stop_music(0)
        for ch in self._ambience_channels.values():
            try:
                ch.stop()
            except Exception:
                pass
        self._subscribers.clear()
