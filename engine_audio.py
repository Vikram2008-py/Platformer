"""Dynamic cinematic audio engine with safe pygame.mixer fallback for Web/headless."""
from __future__ import annotations

from pathlib import Path
import pygame

AUDIO_DIR = Path(__file__).resolve().parent / "assets" / "audio"


class AudioEngine:
    """Manages dynamic music tracks (intro/battle/ultimate/victory) and SFX."""

    def __init__(self) -> None:
        self.available = False
        self.muted = False
        self.music_volume = 0.55
        self.sfx_volume = 0.72
        self.current_track: str | None = None
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._music_paths: dict[str, Path] = {}

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.available = True
        except Exception:
            self.available = False
            return

        if not AUDIO_DIR.exists():
            return

        for ext in (".ogg", ".wav"):
            for path in sorted(AUDIO_DIR.glob(f"*{ext}")):
                stem = path.stem
                if stem.startswith("music_"):
                    self._music_paths.setdefault(stem, path)
                elif stem not in self._sounds:
                    try:
                        snd = pygame.mixer.Sound(str(path))
                        self._sounds[stem] = snd
                    except Exception:
                        pass

        self.apply_volumes()

    def apply_volumes(self) -> None:
        if not self.available:
            return
        mv = 0.0 if self.muted else max(0.0, min(1.0, self.music_volume))
        sv = 0.0 if self.muted else max(0.0, min(1.0, self.sfx_volume))
        try:
            pygame.mixer.music.set_volume(mv)
        except Exception:
            pass
        for snd in self._sounds.values():
            try:
                snd.set_volume(sv)
            except Exception:
                pass

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        self.apply_volumes()
        return self.muted

    def set_music_volume(self, value: float) -> None:
        self.music_volume = max(0.0, min(1.0, value))
        self.apply_volumes()

    def set_sfx_volume(self, value: float) -> None:
        self.sfx_volume = max(0.0, min(1.0, value))
        self.apply_volumes()

    def play_music(self, track: str, loops: int = -1, fade_ms: int = 400) -> None:
        if not self.available:
            return
        key = track if track.startswith("music_") else f"music_{track}"
        if self.current_track == key:
            return
        path = self._music_paths.get(key)
        if path is None:
            return
        try:
            pygame.mixer.music.load(str(path))
            mv = 0.0 if self.muted else self.music_volume
            pygame.mixer.music.set_volume(mv)
            pygame.mixer.music.play(loops=loops, fade_ms=fade_ms)
            self.current_track = key
        except Exception:
            pass

    def stop_music(self, fade_ms: int = 250) -> None:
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

    def play_sfx(self, name: str, volume_scale: float = 1.0) -> None:
        if not self.available or self.muted or self.sfx_volume <= 0.001:
            return
        snd = self._sounds.get(name)
        if snd is None:
            return
        try:
            ch = snd.play()
            if ch is not None:
                v = max(0.0, min(1.0, self.sfx_volume * volume_scale))
                ch.set_volume(v)
        except Exception:
            pass
