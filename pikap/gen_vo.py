# -*- coding: utf-8 -*-
"""gen_vo.py - VO bahasa Indonesia (edge-tts) untuk hook Pikap TB Kecon Makmur.

Output:
  vo/a.wav, vo/b.wav, vo/c.wav   (44.1 kHz mono, jeda antar-kata dirapatkan)
  vo_meta.json                   (waktu kata absolut untuk sinkron caption)

Chunk:
  a) "Pikap bak terbuka ini."       -> mulai 0.10 s
  b) "Dari kode?"                   -> saat badge muncul
  c) "Bukan difoto, bukan direkam." -> setelah b
Kalau edge-tts gagal (mis. tanpa internet) script keluar != 0; render lalu
memakai hook_timeline.json statis + ambience saja.
"""
import asyncio
import json
import os
import subprocess
import wave

import numpy as np
import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
VO_DIR = os.path.join(HERE, "vo")
VOICE = "id-ID-GadisNeural"
TOTAL = 3.6
SR = 44100

CHUNKS = [
    ("a", "Pikap bak terbuka ini."),
    ("b", "Dari kode?"),
    ("c", "Bukan difoto, bukan direkam."),
]


async def _synth(text, path, rate):
    comm = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
    words = []
    with open(path, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
    return words


def _decode(path):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _write_wav(path, x):
    x = np.clip(x, -1.0, 1.0)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767.0).astype(np.int16).tobytes())


def tighten(mp3, words, out_wav, max_gap=0.09, lead=0.03, tail=0.05):
    """Potong hening depan/belakang & rapatkan jeda antar-kata jadi <= max_gap.
    Return (durasi, words_rel)."""
    x = _decode(mp3)
    n = len(x) / SR
    iv = sorted((max(0.0, w["t"] - lead), min(n, w["t"] + w["d"] + tail)) for w in words)
    # gabung interval yang tumpang tindih
    merged = []
    for a, b in iv:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    start0 = merged[0][0]
    pieces, cuts, cur, cut = [], [], merged[0][0], 0.0
    for i, (a, b) in enumerate(merged):
        if i > 0:
            gap = a - cur
            keep = min(gap, max_gap)
            cut += gap - keep
            a = cur + keep
        cuts.append(cut)
        if a > cur:
            pieces.append((cur, a))
        pieces.append((a, b))
        cur = b
    end0 = min(n, cur + tail)
    if end0 > cur:
        pieces.append((cur, end0))
    y = np.concatenate([x[int(a * SR):int(b * SR)] for a, b in pieces])
    k = int(0.004 * SR)
    if len(y) > 2 * k:
        y[:k] *= np.linspace(0, 1, k)
        y[-k:] *= np.linspace(1, 0, k)
    _write_wav(out_wav, y)

    def map_t(t):
        idx = 0
        for i, (a, b) in enumerate(merged):
            if t >= a:
                idx = i
        return max(0.0, t - start0 - cuts[idx])

    # d relatif mulai awal potongan
    wr = []
    for w in words:
        t0 = map_t(w["t"])
        wr.append({"w": w["w"], "t": round(t0, 3), "d": round(w["d"], 3)})
    return len(y) / SR, wr


def build(rate):
    os.makedirs(VO_DIR, exist_ok=True)
    res = {}
    for key, text in CHUNKS:
        mp3 = os.path.join(VO_DIR, f"{key}_raw.mp3")
        wav = os.path.join(VO_DIR, f"{key}.wav")
        words = asyncio.run(_synth(text, mp3, rate))
        if not words:
            raise RuntimeError("edge-tts tidak mengembalikan WordBoundary")
        dur, wr = tighten(mp3, words, wav)
        res[key] = {"path": wav, "words": wr, "dur": dur}
    return res


def word_list(words, t0, want):
    out = []
    i = 0
    for wd in words:
        cleaned = "".join(ch for ch in wd["w"].lower() if ch.isalnum())
        if i < len(want) and cleaned == want[i]:
            out.append({"w": wd["w"], "t": round(t0 + wd["t"], 3)})
            i += 1
    return out


def main():
    chosen = None
    for rate in ("+8%", "+14%", "+20%", "+28%", "+36%", "+44%", "+50%"):
        res = build(rate)
        a0 = 0.10
        badge_t = max(1.30, a0 + res["a"]["dur"] + 0.11)
        b0 = badge_t - 0.03
        c0 = max(b0 + res["b"]["dur"] + 0.09, 1.70)
        c_end = c0 + res["c"]["dur"]
        print(f"rate {rate}: a_dur {res['a']['dur']:.2f} badge {badge_t:.2f} b_dur {res['b']['dur']:.2f} c0 {c0:.2f} c_end {c_end:.2f}", flush=True)
        chosen = (rate, res, a0, badge_t, b0, c0, c_end)
        if c_end <= TOTAL - 0.15:
            break
    rate, res, a0, badge_t, b0, c0, c_end = chosen
    total = TOTAL
    if c_end > TOTAL - 0.15:
        import math
        total = math.ceil((c_end + 0.18) * 10) / 10.0
    l1 = word_list(res["a"]["words"], a0, ["pikap", "bak", "terbuka", "ini"])
    l2 = word_list(res["c"]["words"], c0, ["bukan", "difoto", "bukan", "direkam"])
    if len(l2) == 4:              # tanda baca untuk tampilan caption
        l2[1]["w"] = "difoto,"
        l2[3]["w"] = "direkam."
    meta = {
        "voice": VOICE, "rate": rate, "total": total,
        "chunks": {
            "a": {"t0": a0, "dur": round(res["a"]["dur"], 3), "file": "vo/a.wav"},
            "b": {"t0": round(b0, 3), "dur": round(res["b"]["dur"], 3), "file": "vo/b.wav"},
            "c": {"t0": round(c0, 3), "dur": round(res["c"]["dur"], 3), "file": "vo/c.wav"},
        },
        "badge_t": round(badge_t, 3),
        "line1_words": l1,
        "line2_words": l2,
        "ends": round(c_end, 3),
    }
    for fn in ("vo_meta.json", os.path.join("vo", "timeline.json")):
        with open(os.path.join(HERE, fn), "w") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))
    print("c_end", round(c_end, 2), "total", total, "OK" if c_end < total else "LEBIH")


if __name__ == "__main__":
    main()
