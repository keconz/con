# -*- coding: utf-8 -*-
"""mix_audio.py — rakit VO + SFX sintetis + ambience + pad lembut jadi satu track stereo 48 kHz.

Semua SFX & musik dibuat sendiri dengan numpy (bebas royalti, tanpa file eksternal).
Usage: python3 mix_audio.py out/audio.wav
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
rng = np.random.default_rng(20270101)


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def env_ar(n, a=0.005, r=0.05):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    na, nr = min(na, n), min(nr, n)
    e[:na] *= np.linspace(0, 1, na) ** 0.7
    e[-nr:] *= np.linspace(1, 0, nr) ** 1.4
    return e


def fft_filter(x, lo=None, hi=None, slope=4):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    g = np.ones_like(f)
    if lo:
        g *= 1 / (1 + (lo / np.maximum(f, 1e-3)) ** slope)
    if hi:
        g *= 1 / (1 + (f / hi) ** slope)
    return np.fft.irfft(X * g, n)


def tone(freq, dur, decay=6.0, kind="sine", f_end=None, detune=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = freq * (1 + detune * t)
    if f_end is not None:
        f = np.geomspace(freq, f_end, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == "sine":
        y = np.sin(ph)
    elif kind == "tri":
        y = 2 / np.pi * np.arcsin(np.sin(ph))
    elif kind == "saw":
        y = 2 * ((ph / (2 * np.pi)) % 1) - 1
    elif kind == "square":
        y = np.sign(np.sin(ph))
    return y * np.exp(-decay * t)


def noise(dur, lo=None, hi=None, decay=0.0, seed=None):
    n = int(dur * SR)
    r = np.random.default_rng(seed if seed is not None else rng.integers(1 << 30))
    y = r.standard_normal(n)
    if lo or hi:
        y = fft_filter(y, lo, hi, slope=3)
    t = np.arange(n) / SR
    if decay:
        y *= np.exp(-decay * t)
    return y


def mix_at(buf, x, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 >= buf.shape[0]:
        return
    x = x[: buf.shape[0] - i0]
    gl = gain * np.sqrt(0.5 * (1 - pan))
    gr = gain * np.sqrt(0.5 * (1 + pan))
    buf[i0:i0 + len(x), 0] += x * gl
    buf[i0:i0 + len(x), 1] += x * gr


# ---------------- SFX ----------------
def sfx_whoosh(dur=0.45, seed=1):
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    e = np.sin(np.pi * u) ** 1.6
    y = noise(dur, 300, 3500, seed=seed)
    # sweep feel: campur komponen LPF makin buka
    y2 = noise(dur, 900, 7000, seed=seed + 1)
    w = u ** 1.5
    y = (y * (1 - w) + y2 * w) * e
    return y / (np.max(np.abs(y)) + 1e-9) * 0.9


def sfx_slam():
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    body = np.sin(2 * np.pi * np.cumsum(np.geomspace(125, 42, n)) / SR) * np.exp(-t * 11)
    click = noise(0.42, 800, 6000, seed=7) * np.exp(-t * 60) * 0.8
    tail = noise(0.42, 60, 500, seed=8) * np.exp(-t * 9) * 0.5
    y = body + click + tail
    return y / (np.max(np.abs(y)) + 1e-9)


def sfx_pop():
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    f = np.geomspace(880, 320, n)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 34)
    y += noise(0.16, 1500, 8000, seed=3) * np.exp(-t * 90) * 0.35
    return y / (np.max(np.abs(y)) + 1e-9)


def sfx_sparkle():
    out = np.zeros(int(0.75 * SR))
    notes = [1318.5, 1568.0, 1975.5, 2637.0, 3136.0, 3951.0]
    for i, f in enumerate(notes):
        y = tone(f, 0.32, decay=13.0) * 0.55
        i0 = int(i * 0.055 * SR)
        out[i0:i0 + len(y)] += y[: len(out) - i0]
    return out / (np.max(np.abs(out)) + 1e-9)


def sfx_tick(i=0):
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    f = 2100 if i % 2 == 0 else 1600
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 140) * 0.7
    y += noise(0.05, 2000, 9000, seed=40 + i) * np.exp(-t * 220) * 0.5
    return y / (np.max(np.abs(y)) + 1e-9)


def sfx_firework_far(seed=11):
    dur = 1.9
    n = int(dur * SR)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(np.geomspace(95, 48, n)) / SR) * np.exp(-t * 5.5) * 1.0
    crack = noise(dur, 500, 5000, decay=0.0, seed=seed)
    e = np.exp(-((t - 0.28) ** 2) / 0.09) * 0.65 + np.exp(-t * 3.3) * (t > 0.2) * 0.35
    crack = crack * e * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 17 * t)) * np.exp(-t * 2))
    y = boom * 0.9 + crack * 0.8
    y = fft_filter(y, 35, 4200, slope=3)
    return y / (np.max(np.abs(y)) + 1e-9)


def sfx_firework_big(seed=21):
    dur = 2.6
    n = int(dur * SR)
    t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(np.geomspace(120, 38, n)) / SR) * np.exp(-t * 4.2)
    crack = noise(dur, 600, 9000, seed=seed)
    crackle = (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t + seed)) * np.exp(-t * 2.4)
    crack = crack * crackle * (t > 0.06)
    whiz = noise(dur, 2500, 9000, seed=seed + 5) * np.exp(-((t - 0.12) ** 2) / 0.008) * 0.5
    y = boom * 1.0 + crack * 0.85 + whiz
    y = fft_filter(y, 30, 12000, slope=3)
    return np.tanh(y * 1.6) / 1.4


def sfx_phone_buzz(dur=0.55):
    n = int(dur * SR)
    t = np.arange(n) / SR
    carrier = np.sign(np.sin(2 * np.pi * 172 * t)) * 0.6 + np.sin(2 * np.pi * 344 * t) * 0.25
    am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 30 * t))
    e = np.ones(n)
    # dua pulsa getar
    for c in (0.10, 0.34):
        e *= 1 - 0.85 * np.exp(-((t - c) ** 2) / 0.0012)
    y = carrier * am * e
    y = fft_filter(y, 90, 1600, slope=3)
    return y / (np.max(np.abs(y)) + 1e-9)


def sfx_phone_ding():
    dur = 0.9
    out = np.zeros(int(dur * SR))
    for i, (f, dt) in enumerate([(1318.5, 0.0), (1760.0, 0.13)]):
        y = (tone(f, 0.55, decay=7.0) + 0.35 * tone(f * 2, 0.55, decay=12.0)) * 0.7
        i0 = int(dt * SR)
        out[i0:i0 + len(y)] += y[: len(out) - i0]
    return out / (np.max(np.abs(out)) + 1e-9)


def sfx_cheer(dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    y = noise(dur, 350, 2600, seed=77) + 0.6 * noise(dur, 700, 4200, seed=78)
    mod = 1 + 0.25 * np.sin(2 * np.pi * 3.1 * t) * np.sin(2 * np.pi * 1.3 * t)
    e = np.minimum(1, t / 0.25) * np.exp(-np.maximum(0, t - 0.35) * 2.2)
    y = y * mod * e
    return y / (np.max(np.abs(y)) + 1e-9)


SFX = {
    "whoosh": sfx_whoosh, "slam": sfx_slam, "pop": sfx_pop, "sparkle": sfx_sparkle,
    "firework_far": sfx_firework_far, "firework_big": sfx_firework_big,
    "phone_buzz": sfx_phone_buzz, "phone_ding": sfx_phone_ding, "cheer": sfx_cheer,
}


def make_pad(total):
    """Pad chord lembut 4 akord berulang (Cmaj7 - Am7 - Fmaj7 - G), -30an dBFS."""
    n = int(total * SR)
    y = np.zeros(n)
    chords = [
        [130.81, 196.00, 246.94, 329.63],   # C  G  B  E
        [110.00, 164.81, 220.00, 261.63],   # A  E  G  C
        [87.31, 130.81, 174.61, 220.00],    # F  C  F  A
        [98.00, 146.83, 196.00, 246.94],    # G  D  G  B
    ]
    seg = total / len(chords)
    for i, ch in enumerate(chords):
        t0 = i * seg
        nseg = int((seg + 1.5) * SR)
        tt = np.arange(nseg) / SR
        e = np.clip(tt / 0.9, 0, 1) * np.clip((seg + 1.2 - tt) / 1.2, 0, 1)
        v = np.zeros(nseg)
        for f in ch:
            v += np.sin(2 * np.pi * f * tt) * 0.5 + np.sin(2 * np.pi * 2 * f * tt + 0.3) * 0.10
        v *= e * (0.9 + 0.1 * np.sin(2 * np.pi * 0.25 * tt))
        i0 = int(t0 * SR)
        m = min(nseg, n - i0)
        y[i0:i0 + m] += v[:m]
    return y / (np.max(np.abs(y)) + 1e-9)


def make_ambience(total):
    n = int(total * SR)
    t = np.arange(n) / SR
    hum = noise(total, 30, 160, seed=900) * 0.8 + 0.5 * np.sin(2 * np.pi * 50 * t) * 0.4
    hum = fft_filter(hum, 25, 240, slope=2)
    air = noise(total, 400, 2400, seed=901) * 0.15
    y = hum * 0.8 + air
    return y / (np.max(np.abs(y)) + 1e-9)


def main(out_path):
    tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
    total = tl["total"]
    n = int(round(total * SR))
    buf = np.zeros((n, 2), dtype=np.float64)
    PAN = {"Acil": 0.0, "Bagus": 0.38, "Neng": -0.34}

    # --- ambience + pad ---
    amb = make_ambience(total)
    pad = make_pad(total)
    buf[:, 0] += amb * 0.020 + pad * 0.030
    buf[:, 1] += amb * 0.020 + pad * 0.030

    # --- SFX ---
    tick_i = 0
    for e in tl["sfx"]:
        name = e["name"]
        if name == "tick":
            x = sfx_tick(tick_i); tick_i += 1
        elif name == "whoosh":
            x = sfx_whoosh(e.get("dur", 0.42), seed=tick_i * 7 + 3)
        elif name == "firework_far":
            x = sfx_firework_far(seed=int(e["t"] * 1000) % 9999)
        elif name == "firework_big":
            x = sfx_firework_big(seed=int(e["t"] * 1000) % 9999)
        elif name == "cheer":
            x = sfx_cheer(e.get("dur", 1.6))
        else:
            x = SFX[name]()
        base = {"whoosh": 0.42, "slam": 0.60, "pop": 0.42, "sparkle": 0.30, "tick": 0.20,
                "firework_far": 0.30, "firework_big": 0.62, "phone_buzz": 0.42, "phone_ding": 0.46,
                "cheer": 0.16}[name]
        pan = 0.25 * np.sin(e["t"] * 1.7)
        mix_at(buf, x, e["t"], base * e.get("vol", 1.0), pan)

    # --- VO ---
    report = []
    for b in tl["beats"]:
        x = decode(os.path.join(HERE, b["file"]))
        # samakan RMS tiap baris (peak dijaga), fade out kecil di ujung
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9
        g = min(0.135 / rms, 0.80 / (np.max(np.abs(x)) + 1e-9))
        x = x * g
        fo = int(0.05 * SR)
        x[-fo:] *= np.linspace(1, 0, fo)
        mix_at(buf, x, b["t0"], 1.0, PAN.get(b["who"], 0.0))
        report.append((b["id"], b["who"], b["t0"], b["dur"], 20 * np.log10(np.max(np.abs(x)) + 1e-9)))
    for lg in tl["laughs"]:
        x = decode(os.path.join(HERE, lg["file"]))
        rms = np.sqrt(np.mean(x ** 2)) + 1e-9
        g = min(0.115 / rms, 0.72 / (np.max(np.abs(x)) + 1e-9))
        x = x * g
        mix_at(buf, x, lg["t0"], 1.0, PAN.get(lg["who"], 0.0))

    # fade out 0.5 s di ujung
    fo = int(0.5 * SR)
    buf[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    buf[: int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]

    peak = np.max(np.abs(buf))
    gain = 0.84 / (peak + 1e-9)          # -1.5 dBFS
    buf *= gain
    rms_db = 20 * np.log10(np.sqrt(np.mean(buf ** 2)) + 1e-12)
    print(f"peak sebelum {20*np.log10(peak):.2f} dBFS -> gain {20*np.log10(gain):+.2f} dB -> peak {20*np.log10(np.max(np.abs(buf))):.2f} dBFS, rms {rms_db:.1f} dBFS")
    for r in report:
        print(f"  {r[0]} {r[1]:5s} t={r[2]:6.2f} dur={r[3]:5.2f} peak={r[4]:5.1f} dBFS")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print("wrote", out_path, os.path.getsize(out_path), "bytes", f"{n/SR:.3f}s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "audio.wav"))
