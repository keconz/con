# -*- coding: utf-8 -*-
"""gen_vo.py — VO bahasa Indonesia per baris (edge-tts) untuk "Malam Tahun Baru".

Output:
  vo/<id>.wav       44.1 kHz mono, hening depan/belakang dipangkas
  vo_meta.json      durasi + waktu kata (WordBoundary) relatif ke awal wav

Pemakaian:
  python3 gen_vo.py                 # pakai BASE_RATE di bawah
  python3 gen_vo.py --rate 12       # base rate +12% untuk semua karakter
  python3 gen_vo.py --measure 0     # hanya ukur durasi total, wav tidak ditulis
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import wave

import edge_tts
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VO_DIR = os.path.join(HERE, "vo")
META_PATH = os.path.join(HERE, "vo_meta.json")
SR = 44100

# Karakter: suara + offset pitch/rate. Dua suara pria dibedakan pitch + rate.
CHARS = {
    "Acil":  {"voice": "id-ID-ArdiNeural", "pitch": "+16Hz", "dr": +6, "label": "mengeluh, agak tinggi"},
    "Neng":  {"voice": "id-ID-GadisNeural", "pitch": "+3Hz", "dr": +8, "label": "perempuan, cerewet"},
    "Bagus": {"voice": "id-ID-ArdiNeural", "pitch": "-14Hz", "dr": -3, "label": "santai, kalem"},
}

LINES = [
    ("l01", "Acil",  "Ya ampun, malam tahun baru bukannya bakar-bakaran, malah bakar tenaga di Indomaret!"),
    ("l02", "Neng",  "Namanya juga karyawan, Cil. Orang lain menghitung mundur pergantian tahun, kita menghitung stok barang!"),
    ("l03", "Bagus", "Sudahlah, yang penting malam ini kita tetap bisa merayakan tahun baru."),
    ("l04", "Acil",  "Memangnya kita mau merayakan apa, Gus?"),
    ("l05", "Bagus", "Merayakan pergantian tahun... dari shift sore ke shift malam!"),
    ("l06", "Neng",  "Eh, kalian lihat jam! Sebentar lagi jam dua belas!"),
    ("l07", "Acil",  "Wah, akhirnya! Selamat tinggal tahun lama, semoga tahun baru kita lebih sejahtera!"),
    ("l08", "Bagus", "Aamiin! Semoga tahun depan gaji naik, bonus banyak, dan libur panjang!"),
    ("l09", "Neng",  "Aamiin paling keras!"),
    ("l10", "Acil",  "Lho, ada pesan dari grup kerja!"),
    ("l11", "Neng",  "Apa katanya, Cil?"),
    ("l12", "Acil",  "Besok tanggal satu, semua karyawan masuk jam enam pagi!"),
    ("l13", "Bagus", "Berarti tahun baru kita dimulai dengan semangat baru!"),
    ("l14", "Neng",  "Semangat apaan, Gus?!"),
    ("l15", "Acil",  "Semangat mencari lowongan kerja!"),
]

LAUGHS = [
    ("laugh_acil", "Acil",  "Hahaha hahaha hahaha!"),
    ("laugh_neng", "Neng",  "Hahaha hahaha!"),
    ("laugh_bagus", "Bagus", "Hahaha hahaha hahaha!"),
]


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


async def _synth(text, voice, rate, pitch):
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio = bytearray()
    words = []
    async for ch in comm.stream():
        if ch["type"] == "audio":
            audio.extend(ch["data"])
        elif ch["type"] == "WordBoundary":
            words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
    return bytes(audio), words


def trim(mp3_bytes, words, out_wav, pad_head=0.045, pad_tail=0.07):
    """Pangkas hening depan/belakang, tulis wav, kembalikan (durasi, words relatif)."""
    tmp = out_wav + ".raw.mp3"
    with open(tmp, "wb") as f:
        f.write(mp3_bytes)
    x = _decode(tmp)
    os.remove(tmp)
    if not words:
        dur = len(x) / SR
        _write_wav(out_wav, x)
        return dur, []
    t0 = max(0.0, words[0]["t"] - pad_head)
    t1 = min(len(x) / SR, max(w["t"] + w["d"] for w in words) + pad_tail)
    y = x[int(t0 * SR):int(t1 * SR)].copy()
    k = int(0.006 * SR)
    if len(y) > 2 * k:
        y[:k] *= np.linspace(0, 1, k)
        y[-k:] *= np.linspace(1, 0, k)
    # normalisasi RMS ringan supaya semua baris selevel (peak <= 0.94)
    rms = float(np.sqrt(np.mean(y ** 2)) + 1e-9)
    target = 0.105
    g = min(target / rms, 0.94 / (float(np.max(np.abs(y))) + 1e-9))
    y *= g
    _write_wav(out_wav, y)
    wr = [{"w": w["w"], "t": round(max(0.0, w["t"] - t0), 3), "d": round(w["d"], 3)} for w in words]
    return len(y) / SR, wr


async def run(base_rate, measure):
    os.makedirs(VO_DIR, exist_ok=True)
    meta = {"base_rate": base_rate, "chars": CHARS, "lines": [], "laughs": []}
    total = 0.0
    jobs = [(lid, who, txt, False) for lid, who, txt in LINES] + \
           [(lid, who, txt, True) for lid, who, txt in LAUGHS]
    for lid, who, text, is_laugh in jobs:
        c = CHARS[who]
        rate = f"{int(round(base_rate + c['dr'])):+d}%"
        mp3, words = await _synth(text, c["voice"], rate, c["pitch"])
        wav = os.path.join(VO_DIR, f"{lid}.wav")
        if measure:
            tmp = wav + ".measure.mp3"
            with open(tmp, "wb") as f:
                f.write(mp3)
            x = _decode(tmp)
            os.remove(tmp)
            t0 = words[0]["t"] - 0.045 if words else 0.0
            t1 = max(w["t"] + w["d"] for w in words) + 0.07 if words else len(x) / SR
            dur = max(0.1, t1 - t0)
            wr = []
        else:
            dur, wr = trim(mp3, words, wav)
        rec = {"id": lid, "who": who, "text": text, "file": f"vo/{lid}.wav",
               "dur": round(dur, 3), "rate": rate, "pitch": c["pitch"], "voice": c["voice"],
               "words": wr}
        (meta["laughs"] if is_laugh else meta["lines"]).append(rec)
        if not is_laugh:
            total += dur
        print(f"  {lid} {who:5s} {rate:>5s} {dur:5.2f}s  {text[:56]}")
    meta["vo_total"] = round(total, 3)
    meta["measure"] = bool(measure)
    print(f"TOTAL VO (15 baris): {total:.2f}s  (base_rate {base_rate:+d}%)")
    if not measure:
        with open(META_PATH, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
        print("wrote", META_PATH)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=int, default=0)
    ap.add_argument("--measure", action="store_true")
    a = ap.parse_args()
    asyncio.run(run(a.rate, a.measure))
