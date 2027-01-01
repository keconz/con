# -*- coding: utf-8 -*-
"""mix_hook.py - campur audio hook: VO (vo/a|b|c.wav) + ambience hujan + pop badge.
Output WAV 48 kHz mono 16-bit. Kalau file VO tidak ada (edge-tts gagal di
runner), tetap menulis ambience saja supaya video tidak bisu total.

    python3 mix_hook.py out/audio.wav
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000


def load_total():
    p = os.path.join(HERE, "vo_meta.json")
    if os.path.exists(p):
        return float(json.load(open(p))["total"]), json.load(open(p))
    tl = json.load(open(os.path.join(HERE, "hook_timeline.json")))
    return float(tl["total"]), None


def decode_48k(path):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64).copy()


def add(buf, x, t0, gain=1.0):
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or i0 + len(x) <= 0:
        return
    j0 = max(0, i0)
    k0 = j0 - i0
    n = min(len(x) - k0, len(buf) - j0)
    if n > 0:
        buf[j0:j0 + n] += x[k0:k0 + n] * gain


def rain_bed(n, rng):
    """Hujan: hiss band-tinggi + gemuruh rendah + tetes-tetes acak (deterministik)."""
    t = np.arange(n) / SR
    w = rng.standard_normal(n)
    # hiss: beda antar sampel (highpass) lalu dihaluskan sedikit
    hiss = np.diff(w, prepend=0.0)
    hiss = np.convolve(hiss, np.ones(3) / 3.0, mode="same")
    hiss /= (np.std(hiss) + 1e-9)
    gust = 0.82 + 0.18 * np.sin(2 * math.pi * 0.31 * t + 0.4) * np.sin(2 * math.pi * 0.11 * t)
    bed = hiss * gust * 0.050
    # gemuruh rendah (lowpass via box)
    k = 240
    low = np.cumsum(w)
    low = (low - np.roll(low, k)) / k
    low /= (np.std(low) + 1e-9)
    bed += low * 0.030
    # tetes
    drops = np.zeros(n)
    nd = int(3.2 * n / SR * 14)
    for _ in range(nd):
        t0 = rng.uniform(0.0, n / SR - 0.08)
        f = rng.uniform(1400, 4200)
        d = rng.uniform(0.012, 0.045)
        a = rng.uniform(0.02, 0.085)
        m = int(d * 6 * SR)
        i0 = int(t0 * SR)
        if i0 + m >= n:
            continue
        tt = np.arange(m) / SR
        drops[i0:i0 + m] += a * np.exp(-tt / d * 2.2) * np.sin(2 * math.pi * f * tt)
    return bed + drops, t


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out", "audio.wav")
    total, meta = load_total()
    n = int(round(total * SR))
    buf = np.zeros(n)
    rng = np.random.default_rng(20270101)
    amb, _ = rain_bed(n, rng)
    # fade ambience supaya tidak "klik"
    fi, fo = int(0.25 * SR), int(0.40 * SR)
    env = np.ones(n)
    env[:fi] = np.linspace(0, 1, fi)
    env[-fo:] = np.linspace(1, 0, fo)
    buf += amb * env

    vo_peak = 0.0
    have_vo = False
    vo_tmp = np.zeros(n)
    if meta:
        for key in ("a", "b", "c"):
            ch = meta["chunks"].get(key)
            if not ch:
                continue
            p = os.path.join(HERE, ch["file"])
            if not os.path.exists(p):
                print("VO hilang:", p)
                continue
            x = decode_48k(p)
            add(vo_tmp, x, ch["t0"])
            have_vo = True
    if have_vo:
        pk = float(np.max(np.abs(vo_tmp)))
        if pk > 1e-6:
            vo_tmp *= 0.90 / pk
            vo_peak = pk
        buf += vo_tmp

    # pop di badge (sine sweep turun) + "tick" kecil
    if meta and meta.get("badge_t") is not None:
        tb = float(meta["badge_t"]) - 0.03
        m = int(0.16 * SR)
        tt = np.arange(m) / SR
        f = 780.0 * np.exp(-tt / 0.05) + 150.0
        ph = 2 * math.pi * np.cumsum(f) / SR
        pop = np.sin(ph) * np.exp(-tt / 0.045) * 0.20
        add(buf, pop, tb)
    # "whoosh" masuk halus (noise band) pada 0..0.35 s
    m = int(0.35 * SR)
    tt = np.arange(m) / SR
    wn = rng.standard_normal(m)
    wn = np.diff(wn, prepend=0.0)
    wn /= (np.std(wn) + 1e-9)
    wh = wn * np.sin(math.pi * tt / 0.35) ** 2 * 0.045
    add(buf, wh, 0.0)

    # limiter lunak
    buf = np.tanh(buf * 1.05) / 1.05
    buf = np.clip(buf, -0.98, 0.98)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((buf * 32767.0).astype(np.int16).tobytes())
    print(json.dumps({"out": out_path, "dur": round(n / SR, 2), "vo": have_vo,
                      "vo_peak_raw": round(vo_peak, 3), "peak_final": round(float(np.max(np.abs(buf))), 3)}))


if __name__ == "__main__":
    main()
