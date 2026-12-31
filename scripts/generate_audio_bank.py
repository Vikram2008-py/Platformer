"""Generates the organized cinematic OGG audio bank for THOR VS THANOS.

Uses pure Python DSP (FM synthesis, filtered noise, sub-bass drops, harmonic chimes,
stereo-friendly ambience & orchestral-style music loops) encoded via ffmpeg libvorbis.
"""
from __future__ import annotations

import math
import pathlib
import random
import shutil
import struct
import subprocess
import tempfile
import wave

ROOT = pathlib.Path(__file__).resolve().parent.parent
AUDIO_ROOT = ROOT / "assets" / "audio"
SR = 22050


def write_ogg(rel_path: str, samples: list[float], bitrate: str = "40k") -> None:
    out_path = AUDIO_ROOT / f"{rel_path}.ogg"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.92 / max(1.0, peak)
    clamped = [max(-0.98, min(0.98, s * scale)) for s in samples]
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(struct.pack(f"<{len(clamped)}h", *(int(s * 32767) for s in clamped)))
        if shutil.which("ffmpeg"):
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis", "-b:a", bitrate, str(out_path)],
                check=True,
            )
        else:
            shutil.copy(wav_path, out_path.with_suffix(".wav"))
    finally:
        pathlib.Path(wav_path).unlink(missing_ok=True)


def env(t: float, dur: float, atk: float = 0.008, rel: float = 0.08) -> float:
    if t < atk:
        return t / max(1e-5, atk)
    if t > dur - rel:
        return max(0.0, (dur - t) / max(1e-5, rel))
    return 1.0


def lp(buf: list[float], alpha: float) -> list[float]:
    out = []
    y = 0.0
    for x in buf:
        y += alpha * (x - y)
        out.append(y)
    return out


def hp(buf: list[float], alpha: float) -> list[float]:
    low = lp(buf, alpha)
    return [buf[i] - low[i] for i in range(len(buf))]


def noise(dur: float, rng: random.Random) -> list[float]:
    return [rng.uniform(-1.0, 1.0) for _ in range(int(SR * dur))]


def sub_drop(dur: float, f_start: float, f_end: float, decay: float = 6.0) -> list[float]:
    out = []
    phase = 0.0
    for i in range(int(SR * dur)):
        t = i / SR
        f = f_end + (f_start - f_end) * math.exp(-t * decay * 1.6)
        phase += 2 * math.pi * f / SR
        out.append(math.sin(phase) * math.exp(-t * decay))
    return out


def make_loop_seamless(buf: list[float], xfade: float = 0.15) -> list[float]:
    n = int(SR * xfade)
    if len(buf) < n * 3:
        return buf
    out = buf[:]
    for i in range(n):
        w = i / n
        out[i] = out[i] * w + out[-n + i] * (1.0 - w)
    return out[:-n]


def build_all() -> None:
    rng = random.Random(2028)

    # Clear legacy flat .ogg files so assets/audio stays neatly organized
    for old in AUDIO_ROOT.glob("*.ogg"):
        old.unlink()

    # =========================================================================
    # MUSIC (cinematic dynamic loops)
    # =========================================================================
    # Intro: deep mysterious cosmic drone + rising low brass
    dur = 8.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        sw = 0.75 + 0.25 * math.sin(2 * math.pi * t / dur)
        d = (
            math.sin(2 * math.pi * 49.0 * t) * 0.40
            + math.sin(2 * math.pi * 73.42 * t) * 0.28
            + math.sin(2 * math.pi * 110.0 * t + math.sin(t * 1.2)) * 0.16
            + math.sin(2 * math.pi * 220.0 * t + 0.5 * math.sin(t * 2.5)) * 0.08
        )
        pulse = 0.65 + 0.35 * math.sin(2 * math.pi * 0.5 * t)
        buf.append(math.tanh(d * 1.15) * sw * pulse * 0.78)
    write_ogg("music/intro", make_loop_seamless(buf), "44k")

    # Normal battle: driving orchestral war drums + brass chord progression
    dur = 8.0
    chords = [(73.42, 110.0, 146.83), (58.27, 87.31, 116.54), (65.41, 98.0, 130.81), (55.0, 82.41, 110.0)]
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        f1, f2, f3 = chords[int((t / dur) * 4) % 4]
        beat = (t * 2.0) % 1.0
        eighth = (t * 4.0) % 1.0
        kick = math.sin(2 * math.pi * (95 * math.exp(-beat * 16) + 40) * beat) * math.exp(-beat * 9.5) * 0.52
        tom = math.sin(2 * math.pi * (145 * math.exp(-eighth * 18) + 62) * eighth) * math.exp(-eighth * 15) * 0.18
        brass = (math.sin(2 * math.pi * f1 * t) * 0.35 + math.sin(2 * math.pi * f2 * t) * 0.24 + math.sin(2 * math.pi * f3 * t) * 0.2) * (0.7 + 0.3 * math.sin(2 * math.pi * 4 * t))
        strings = math.sin(2 * math.pi * f3 * 2 * t) * math.exp(-eighth * 9) * 0.15
        buf.append(math.tanh((kick + tom + brass * 0.72 + strings) * 1.15) * 0.72)
    write_ogg("music/battle", make_loop_seamless(buf), "48k")

    # Intense combat (low HP escalation: double-time drums + higher dramatic strings)
    dur = 6.0
    chords = [(73.42, 110.0, 174.61), (65.41, 98.0, 155.56), (58.27, 87.31, 146.83), (55.0, 82.41, 138.59)]
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        f1, f2, f3 = chords[int((t / dur) * 4) % 4]
        beat = (t * 3.0) % 1.0
        sixteenth = (t * 6.0) % 1.0
        kick = math.sin(2 * math.pi * (112 * math.exp(-beat * 15) + 42) * beat) * math.exp(-beat * 8.5) * 0.55
        snare = rng.uniform(-1, 1) * math.exp(-sixteenth * 22) * 0.22
        brass = (math.sin(2 * math.pi * f1 * t) * 0.36 + math.sin(2 * math.pi * f2 * t) * 0.26 + math.sin(2 * math.pi * f3 * 2 * t) * 0.18) * (0.75 + 0.25 * math.sin(2 * math.pi * 6 * t))
        buf.append(math.tanh((kick + snare + brass * 0.78) * 1.25) * 0.74)
    write_ogg("music/intense", make_loop_seamless(buf), "48k")

    # Ultimate escalation
    dur = 4.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        k = t / dur
        beat = (t * 3.2) % 1.0
        kick = math.sin(2 * math.pi * (118 * math.exp(-beat * 15) + 44) * beat) * math.exp(-beat * 8) * 0.52
        swell = sum(math.sin(2 * math.pi * f * t) * a for f, a in [(73.42, 0.3), (146.83, 0.26), (220.0, 0.22), (293.66, 0.18), (440.0 * (1 + 0.02 * math.sin(t * 18)), 0.16 * (0.35 + 0.65 * k))])
        buf.append(math.tanh((kick + swell * 0.7) * 1.28) * 0.76)
    write_ogg("music/ultimate", make_loop_seamless(buf), "48k")

    # Victory triumphant brass fanfare loop
    dur = 6.0
    prog = [(130.81, 196.0, 261.63, 329.63), (146.83, 220.0, 293.66, 369.99), (164.81, 246.94, 329.63, 392.0)]
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        chord = prog[int((t / dur) * 3) % 3]
        lt = t % 2.0
        s = sum(math.sin(2 * math.pi * f * t) * (0.28 if idx < 2 else 0.18) for idx, f in enumerate(chord))
        buf.append(s * (0.68 + 0.32 * math.exp(-lt * 1.6)) * 0.74)
    write_ogg("music/victory", make_loop_seamless(buf), "40k")

    # Defeat somber low horn
    dur = 5.0
    buf = []
    for i in range(int(SR * dur)):
        t = i / SR
        s = math.sin(2 * math.pi * (82.4 - 16 * (t / dur)) * t) * 0.45 + math.sin(2 * math.pi * (123.4 - 22 * (t / dur)) * t) * 0.28
        buf.append(s * (0.7 + 0.3 * math.cos(t * 1.8)) * 0.65)
    write_ogg("music/defeat", make_loop_seamless(buf), "36k")

    # =========================================================================
    # AMBIENCE (seamless dynamic environmental loops)
    # =========================================================================
    dur = 4.0
    wn = lp(noise(dur, rng), 0.045)
    buf = [wn[i] * (2.2 + 0.8 * math.sin(2 * math.pi * 0.35 * (i / SR))) for i in range(len(wn))]
    write_ogg("ambience/wind_loop", make_loop_seamless(buf), "32k")

    st = lp(noise(dur, rng), 0.09)
    crk = hp(noise(dur, rng), 0.5)
    buf = [st[i] * 2.0 + (crk[i] * 0.18 if math.sin(i / SR * 13.0) > 0.88 else 0.0) for i in range(len(st))]
    write_ogg("ambience/storm_loop", make_loop_seamless(buf), "32k")

    fr = lp(noise(dur, rng), 0.16)
    buf = [fr[i] * 1.4 + (rng.uniform(-0.8, 0.8) * 0.35 if rng.random() < 0.004 else 0.0) for i in range(len(fr))]
    write_ogg("ambience/fire_loop", make_loop_seamless(buf), "32k")

    buf = [(math.sin(2 * math.pi * 52.0 * (i / SR)) * 0.45 + math.sin(2 * math.pi * 78.2 * (i / SR)) * 0.25 + math.sin(2 * math.pi * 156.4 * (i / SR) + math.sin(i / SR * 3.0)) * 0.12) * (0.75 + 0.25 * math.sin(2 * math.pi * 0.5 * (i / SR))) for i in range(int(SR * dur))]
    write_ogg("ambience/cosmic_drone_loop", make_loop_seamless(buf), "32k")

    # =========================================================================
    # THOR SOUNDS
    # =========================================================================
    for v in range(3):
        n = lp(noise(0.11, rng), 0.18 + v * 0.04)
        sub = sub_drop(0.11, 130 + v * 12, 46, 26)
        write_ogg(f"thor/movement/footstep_{v}", [n[i] * 1.2 + sub[i] * 0.45 for i in range(len(n))], "32k")

    n = lp(noise(0.18, rng), 0.16)
    write_ogg("thor/movement/jump", [n[i] * 1.6 * math.sin(math.pi * i / len(n)) for i in range(len(n))], "32k")
    n = lp(noise(0.28, rng), 0.09); sd = sub_drop(0.28, 125, 34, 10)
    write_ogg("thor/movement/land", [math.tanh((n[i] * 2.0 * math.exp(-i / SR * 12) + sd[i] * 0.9) * 1.3) for i in range(len(n))], "36k")
    n = lp(noise(0.22, rng), 0.22)
    write_ogg("thor/movement/dodge", [(n[i] * 1.8 + math.sin(2 * math.pi * (420 + 280 * i / len(n)) * (i / SR)) * 0.22) * math.sin(math.pi * i / len(n)) for i in range(len(n))], "36k")

    for v in range(3):
        n = lp(noise(0.24, rng), 0.14 + v * 0.03)
        hum = [math.sin(2 * math.pi * (220 + v * 35 + 140 * (i / len(n))) * (i / SR)) * 0.28 for i in range(len(n))]
        write_ogg(f"thor/attacks/hammer_swing_{v}", [(n[i] * 2.1 + hum[i]) * math.sin(math.pi * i / len(n)) for i in range(len(n))], "36k")

    for v in range(2):
        sd = sub_drop(0.18, 200 + v * 25, 52, 18)
        cr = hp(noise(0.18, rng), 0.25)
        write_ogg(f"thor/attacks/light_punch_{v}", [math.tanh((sd[i] * 0.9 + cr[i] * 0.45 * math.exp(-i / SR * 32)) * 1.4) for i in range(len(sd))], "36k")

    for v in range(2):
        sd = sub_drop(0.32, 175 + v * 20, 38, 10)
        cr = lp(noise(0.32, rng), 0.28)
        write_ogg(f"thor/attacks/heavy_punch_{v}", [math.tanh((sd[i] * 1.0 + cr[i] * 0.9 * math.exp(-i / SR * 14)) * 1.5) for i in range(len(sd))], "40k")

    # Hammer throw (accelerating electric whoosh)
    dur = 0.45
    n = lp(noise(dur, rng), 0.2)
    buf = [(n[i] * 1.7 + math.sin(2 * math.pi * (260 + 540 * (i / SR / dur) ** 1.4) * (i / SR)) * 0.4) * env(i / SR, dur, 0.02, 0.14) for i in range(len(n))]
    write_ogg("thor/attacks/hammer_throw", buf, "40k")

    # Hammer recall (magical ascending metallic chime)
    dur = 0.42
    buf = [(math.sin(2 * math.pi * (620 - 240 * (i / SR / dur)) * (i / SR)) * 0.36 + math.sin(2 * math.pi * 1240 * (i / SR)) * 0.25 + rng.uniform(-0.4, 0.4) * math.exp(-i / SR * 12) * 0.35) * env(i / SR, dur, 0.01, 0.15) for i in range(int(SR * dur))]
    write_ogg("thor/attacks/hammer_recall", buf, "40k")

    dur = 0.30
    n = hp(noise(dur, rng), 0.18)
    write_ogg("thor/attacks/aerial_whoosh", [(n[i] * 0.9 + math.sin(2 * math.pi * (680 + 300 * math.sin(i / SR * 30)) * (i / SR)) * 0.24) * math.sin(math.pi * i / len(n)) for i in range(len(n))], "36k")

    # Lightning / thunder
    for v in range(2):
        dur = 0.42
        n = hp(noise(dur, rng), 0.2)
        buf = [math.tanh((math.sin(2 * math.pi * (880 + v * 160 + 620 * math.sin(i / SR * 92)) * (i / SR)) * 0.36 * math.exp(-i / SR * 9) + n[i] * 0.85 * math.exp(-i / SR * 14)) * 1.4) for i in range(len(n))]
        write_ogg(f"thor/lightning/zap_{v}", buf, "40k")

    for v in range(2):
        dur = 1.65
        n = noise(dur, rng)
        rumble = lp(n, 0.045 + v * 0.01)
        crack = [n[i] * math.exp(-i / SR * (10 + v * 2)) for i in range(len(n))]
        buf = [math.tanh((rumble[i] * 3.4 * math.exp(-i / SR * 1.35) + crack[i] * 0.95) * 1.15) * env(i / SR, dur, 0.004, 0.38) for i in range(len(n))]
        write_ogg(f"thor/lightning/thunder_{v}", buf, "44k")

    dur = 0.85
    buf = [(math.sin(2 * math.pi * (240 + 780 * (i / SR / dur) ** 2) * (i / SR)) * 0.45 + rng.uniform(-0.6, 0.6) * (i / SR / dur) * 0.25) * env(i / SR, dur, 0.05, 0.08) for i in range(int(SR * dur))]
    write_ogg("thor/lightning/charge", buf, "40k")

    dur = 1.05
    buf = [(math.sin(2 * math.pi * (120 + 620 * (i / SR / dur) ** 2.2) * (i / SR)) * 0.48 + rng.uniform(-0.7, 0.7) * (i / SR / dur) * 0.32) * env(i / SR, dur, 0.05, 0.08) for i in range(int(SR * dur))]
    write_ogg("thor/ultimate/build", buf, "44k")

    dur = 1.35
    sd = sub_drop(dur, 165, 26, 2.2)
    n = lp(noise(dur, rng), 0.08)
    buf = [math.tanh((sd[i] * 1.25 + n[i] * 2.8 * math.exp(-i / SR * 2.2) + math.sin(2 * math.pi * 880 * (i / SR)) * math.exp(-i / SR * 11) * 0.3) * 1.4) for i in range(len(n))]
    write_ogg("thor/ultimate/slam", buf, "48k")

    # Thor reactions / voice cues (low resonant heroic effort synthesis)
    for v in range(2):
        dur = 0.24
        f0 = 148 + v * 18
        buf = [(math.sin(2 * math.pi * (f0 - 38 * i / len(buf if False else range(int(SR*dur)))) * (i / SR)) * 0.55 + math.sin(2 * math.pi * (f0 * 2.0) * (i / SR)) * 0.25 + rng.uniform(-0.3, 0.3) * 0.25) * env(i / SR, dur, 0.015, 0.1) for i in range(int(SR * dur))]
        write_ogg(f"thor/reactions/grunt_hit_{v}", lp(buf, 0.26), "32k")

    dur = 0.75
    n = lp(noise(dur, rng), 0.09)
    write_ogg("thor/reactions/heavy_breath", [n[i] * 1.5 * math.sin(math.pi * i / len(n)) for i in range(len(n))], "32k")
    dur = 0.65
    write_ogg("thor/reactions/ko_fall", [math.sin(2 * math.pi * (145 * math.exp(-i / SR * 2.2) + 60) * (i / SR)) * 0.6 * math.exp(-i / SR * 3.0) for i in range(int(SR * dur))], "32k")

    # =========================================================================
    # THANOS SOUNDS
    # =========================================================================
    for v in range(3):
        n = lp(noise(0.14, rng), 0.12 + v * 0.02)
        sd = sub_drop(0.14, 98 + v * 10, 32, 20)
        write_ogg(f"thanos/movement/footstep_{v}", [math.tanh((n[i] * 1.4 + sd[i] * 0.85) * 1.2) for i in range(len(n))], "32k")

    sd = sub_drop(0.22, 110, 42, 12); n = lp(noise(0.22, rng), 0.1)
    write_ogg("thanos/movement/jump", [(sd[i] * 0.6 + n[i] * 1.2) * math.sin(math.pi * i / len(n)) for i in range(len(n))], "32k")
    sd = sub_drop(0.36, 105, 28, 7); n = lp(noise(0.36, rng), 0.07)
    write_ogg("thanos/movement/land", [math.tanh((sd[i] * 1.15 + n[i] * 2.2 * math.exp(-i / SR * 10)) * 1.4) for i in range(len(n))], "36k")
    dur = 0.28
    buf = [(math.sin(2 * math.pi * (190 + 780 * (i / SR / dur)) * (i / SR)) * 0.45 + rng.uniform(-0.6, 0.6) * 0.25) * math.exp(-i / SR * 8.5) for i in range(int(SR * dur))]
    write_ogg("thanos/movement/dodge", buf, "36k")

    for v in range(2):
        sd = sub_drop(0.22, 145 + v * 14, 38, 13)
        n = lp(noise(0.22, rng), 0.2)
        write_ogg(f"thanos/attacks/light_punch_{v}", [math.tanh((sd[i] * 1.05 + n[i] * 0.7 * math.exp(-i / SR * 26)) * 1.4) for i in range(len(sd))], "36k")

    for v in range(2):
        sd = sub_drop(0.42, 130 + v * 12, 26, 7.0)
        n = lp(noise(0.42, rng), 0.16)
        write_ogg(f"thanos/attacks/heavy_punch_{v}", [math.tanh((sd[i] * 1.3 + n[i] * 1.1 * math.exp(-i / SR * 11)) * 1.6) for i in range(len(sd))], "40k")

    for v in range(2):
        dur = 0.18
        buf = [(math.sin(2 * math.pi * (520 + v * 85) * (i / SR)) * 0.35 + math.sin(2 * math.pi * (960 - v * 60) * (i / SR)) * 0.2) * math.exp(-i / SR * 18) for i in range(int(SR * dur))]
        write_ogg(f"thanos/attacks/gauntlet_move_{v}", buf, "32k")

    sd = sub_drop(0.62, 118, 24, 4.2); n = lp(noise(0.62, rng), 0.08)
    write_ogg("thanos/attacks/ground_smash", [math.tanh((sd[i] * 1.35 + n[i] * 2.8 * math.exp(-i / SR * 4.2)) * 1.45) for i in range(len(n))], "44k")

    dur = 0.52
    buf = [(math.sin(2 * math.pi * (460 * math.exp(-i / SR * 3.5) + 92) * (i / SR)) * 0.55 + math.sin(2 * math.pi * (230 * math.exp(-i / SR * 2.8) + 60) * (i / SR)) * 0.4 + rng.uniform(-0.7, 0.7) * 0.28 * math.exp(-i / SR * 6)) * env(i / SR, dur, 0.01, 0.16) for i in range(int(SR * dur))]
    write_ogg("thanos/attacks/energy_blast", buf, "40k")

    sd = sub_drop(0.32, 125, 42, 9); n = lp(noise(0.32, rng), 0.15)
    write_ogg("thanos/attacks/grapple_throw", [math.tanh((sd[i] * 0.9 + n[i] * 1.4 * math.exp(-i / SR * 12)) * 1.3) for i in range(len(n))], "36k")

    dur = 0.65
    buf = [(math.sin(2 * math.pi * 185 * (i / SR)) * 0.4 + math.sin(2 * math.pi * 190 * (i / SR)) * 0.35 + math.sin(2 * math.pi * 370 * (i / SR)) * 0.15) * (0.7 + 0.3 * math.sin(i / SR * 18)) for i in range(int(SR * dur))]
    write_ogg("thanos/attacks/shield_hum", make_loop_seamless(buf, 0.08), "32k")

    # Individual 6 Infinity Stone chimes
    stone_freqs = {
        "power": (185.0, 277.18),
        "space": (329.63, 493.88),
        "reality": (233.08, 349.23),
        "soul": (261.63, 392.0),
        "time": (293.66, 440.0),
        "mind": (392.0, 587.33),
    }
    for name, (f1, f2) in stone_freqs.items():
        dur = 0.46
        buf = [(math.sin(2 * math.pi * (f1 + 40 * (i / SR / dur)) * (i / SR)) * 0.4 + math.sin(2 * math.pi * (f2 + 65 * (i / SR / dur)) * (i / SR)) * 0.35) * env(i / SR, dur, 0.02, 0.2) for i in range(int(SR * dur))]
        write_ogg(f"thanos/infinity_stones/{name}", buf, "36k")

    # Thanos Ultimate: build -> (engine inserts dramatic silence!) -> snap -> aftermath
    dur = 0.95
    buf = [(math.sin(2 * math.pi * (80 + 380 * (i / SR / dur) ** 2.2) * (i / SR)) * 0.55 + math.sin(2 * math.pi * (160 + 520 * (i / SR / dur) ** 2.2) * (i / SR)) * 0.28) * env(i / SR, dur, 0.05, 0.04) for i in range(int(SR * dur))]
    write_ogg("thanos/ultimate/build", buf, "44k")

    dur = 0.38
    buf = [math.tanh((rng.uniform(-1, 1) * math.exp(-i / SR * 110) * 1.6 + math.sin(2 * math.pi * 1680 * (i / SR)) * math.exp(-i / SR * 45) * 0.65 + math.sin(2 * math.pi * 920 * (i / SR)) * math.exp(-i / SR * 60) * 0.45) * 1.3) for i in range(int(SR * dur))]
    write_ogg("thanos/ultimate/snap", buf, "44k")

    dur = 1.6
    sd = sub_drop(dur, 115, 22, 1.8); n = lp(noise(dur, rng), 0.06)
    buf = [math.tanh((sd[i] * 1.3 + n[i] * 2.6 * math.exp(-i / SR * 1.6) + math.sin(2 * math.pi * 220 * (i / SR)) * math.exp(-i / SR * 3.0) * 0.22) * 1.3) for i in range(len(n))]
    write_ogg("thanos/ultimate/aftermath", buf, "48k")

    # Thanos deeper reactions
    for v in range(2):
        dur = 0.28
        f0 = 96 + v * 10
        buf = [(math.sin(2 * math.pi * (f0 - 24 * i / int(SR * dur)) * (i / SR)) * 0.62 + math.sin(2 * math.pi * f0 * 2 * (i / SR)) * 0.25 + rng.uniform(-0.3, 0.3) * 0.2) * env(i / SR, dur, 0.018, 0.12) for i in range(int(SR * dur))]
        write_ogg(f"thanos/reactions/grunt_hit_{v}", lp(buf, 0.2), "32k")

    n = lp(noise(0.85, rng), 0.065)
    write_ogg("thanos/reactions/heavy_breath", [n[i] * 1.7 * math.sin(math.pi * i / len(n)) for i in range(len(n))], "32k")
    write_ogg("thanos/reactions/ko_fall", [math.sin(2 * math.pi * (95 * math.exp(-i / SR * 1.8) + 36) * (i / SR)) * 0.72 * math.exp(-i / SR * 2.4) for i in range(int(SR * 0.8))], "32k")

    # =========================================================================
    # IMPACTS, EXPLOSIONS & INTERFACE
    # =========================================================================
    for v in range(3):
        sd = sub_drop(0.14, 185 + v * 22, 48, 22); n = hp(noise(0.14, rng), 0.3)
        write_ogg(f"impacts/hit_light_{v}", [math.tanh((sd[i] * 0.9 + n[i] * 0.55 * math.exp(-i / SR * 38)) * 1.35) for i in range(len(sd))], "36k")
    for v in range(2):
        sd = sub_drop(0.24, 162 + v * 18, 38, 13); n = lp(noise(0.24, rng), 0.26)
        write_ogg(f"impacts/hit_medium_{v}", [math.tanh((sd[i] * 1.1 + n[i] * 0.85 * math.exp(-i / SR * 20)) * 1.45) for i in range(len(sd))], "36k")
    for v in range(3):
        sd = sub_drop(0.36, 148 + v * 12, 28, 8); n = lp(noise(0.36, rng), 0.18)
        write_ogg(f"impacts/hit_heavy_{v}", [math.tanh((sd[i] * 1.3 + n[i] * 1.2 * math.exp(-i / SR * 12)) * 1.55) for i in range(len(sd))], "40k")
    for v in range(3):
        sd = sub_drop(0.38, 175 + v * 15, 36, 9)
        ring = [(math.sin(2 * math.pi * (820 + v * 75) * (i / SR)) + 0.55 * math.sin(2 * math.pi * (1290 + v * 65) * (i / SR))) * math.exp(-i / SR * 13) * 0.4 for i in range(len(sd))]
        write_ogg(f"impacts/hammer_hit_{v}", [math.tanh((sd[i] * 1.15 + ring[i]) * 1.4) for i in range(len(sd))], "40k")

    dur = 0.42
    sd = sub_drop(dur, 180, 30, 8)
    sh = [math.sin(2 * math.pi * 1320 * (i / SR)) * math.exp(-i / SR * 10) * 0.35 + math.sin(2 * math.pi * 1980 * (i / SR)) * math.exp(-i / SR * 14) * 0.25 for i in range(len(sd))]
    write_ogg("impacts/crit_hit", [math.tanh((sd[i] * 1.35 + sh[i]) * 1.5) for i in range(len(sd))], "40k")
    write_ogg("impacts/counter_hit", [math.tanh((sd[i] * 1.1 + math.sin(2 * math.pi * 980 * (i / SR)) * math.exp(-i / SR * 12) * 0.45) * 1.4) for i in range(len(sd))], "36k")
    write_ogg("impacts/block_normal", [(math.sin(2 * math.pi * 410 * (i / SR)) * 0.48 + math.sin(2 * math.pi * 615 * (i / SR)) * 0.34) * math.exp(-i / SR * 17) for i in range(int(SR * 0.22))], "32k")
    write_ogg("impacts/block_perfect", [(math.sin(2 * math.pi * 880 * (i / SR)) * 0.38 + math.sin(2 * math.pi * 1320 * (i / SR)) * 0.35 + math.sin(2 * math.pi * 1760 * (i / SR)) * 0.25) * math.exp(-i / SR * 6.0) for i in range(int(SR * 0.48))], "40k")
    n = lp(noise(0.18, rng), 0.16)
    write_ogg("impacts/miss_whoosh", [n[i] * 1.6 * math.sin(math.pi * i / len(n)) for i in range(len(n))], "32k")
    write_ogg("impacts/bass_sub", sub_drop(0.45, 110, 24, 5.5), "36k")
    for v in range(2):
        n = lp(noise(0.35, rng), 0.22 - v * 0.04)
        write_ogg(f"impacts/debris_{v}", [n[i] * 1.3 * math.exp(-i / SR * 8) * (1 if math.sin(i / SR * (32 + v * 9)) > -0.2 else 0.2) for i in range(len(n))], "32k")

    for v in range(2):
        dur = 0.65
        n = lp(noise(dur, rng), 0.11); sd = sub_drop(dur, 102 + v * 12, 26, 4.5)
        write_ogg(f"explosions/exp_small_{v}", [math.tanh((n[i] * 2.2 * math.exp(-i / SR * 3.8) + sd[i] * 1.0) * 1.35) for i in range(len(n))], "40k")
    for v in range(2):
        dur = 1.15
        n = lp(noise(dur, rng), 0.08); sd = sub_drop(dur, 92 + v * 10, 22, 2.4)
        write_ogg(f"explosions/exp_big_{v}", [math.tanh((n[i] * 3.1 * math.exp(-i / SR * 2.1) + sd[i] * 1.25) * 1.4) for i in range(len(n))], "44k")
    n = lp(noise(0.48, rng), 0.14); sd = sub_drop(0.48, 128, 30, 7.0)
    write_ogg("explosions/ground_crack", [math.tanh((sd[i] * 0.9 + n[i] * 1.9 * math.exp(-i / SR * 6.5)) * 1.35) for i in range(len(n))], "36k")

    write_ogg("interface/ui_click", [math.sin(2 * math.pi * 720 * (i / SR)) * math.exp(-i / SR * 40) * 0.55 for i in range(int(SR * 0.08))], "32k")
    write_ogg("interface/ui_hover", [math.sin(2 * math.pi * 540 * (i / SR)) * math.exp(-i / SR * 55) * 0.35 for i in range(int(SR * 0.05))], "32k")
    write_ogg("interface/countdown_beep", [(math.sin(2 * math.pi * 520 * (i / SR)) * 0.52 + math.sin(2 * math.pi * 1040 * (i / SR)) * 0.2) * env(i / SR, 0.22, 0.005, 0.08) for i in range(int(SR * 0.22))], "32k")
    dur = 0.78
    write_ogg("interface/fight_horn", [math.tanh(sum(math.sin(2 * math.pi * f * (i / SR)) * a for f, a in [(196, 0.45), (293.66, 0.35), (392, 0.3), (587.33, 0.16)]) * 1.3) * env(i / SR, dur, 0.02, 0.28) for i in range(int(SR * dur))], "40k")
    dur = 0.55
    write_ogg("interface/ult_ready", [(math.sin(2 * math.pi * (440 + 440 * (i / SR / dur)) * (i / SR)) * 0.4 + math.sin(2 * math.pi * 1320 * (i / SR)) * 0.25) * env(i / SR, dur, 0.02, 0.18) for i in range(int(SR * dur))], "36k")

    total_files = list(AUDIO_ROOT.rglob("*.ogg"))
    total_kb = sum(p.stat().st_size for p in total_files) / 1024.0
    print(f"Generated {len(total_files)} organized OGG files ({total_kb:.1f} KB total) under assets/audio/")


if __name__ == "__main__":
    build_all()
