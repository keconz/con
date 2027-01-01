# -*- coding: utf-8 -*-
"""mix_audio.py — rakit VO 6 segmen (vo/*.mp3) menjadi satu track 48kHz mono.
Dipakai oleh render_test.py / render.py video.  (file baru, Phase 2)
Usage: python3 mix_audio.py out/audio_full.wav
"""
import sys, json, os, subprocess, wave
import numpy as np

SR = 48000
D = json.load(open("timeline.json"))
TOTAL = D["total"]

def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)

def main(out_path):
    n = int(round(TOTAL * SR))
    buf = np.zeros(n, dtype=np.float64)
    for s in D["segments"]:
        if s["kind"] != "beat":
            continue
        x = decode(s["audio"])
        dur = s["eff_end"] + 0.16
        m = int(round(dur * SR))
        if len(x) < m:
            x = np.concatenate([x, np.zeros(m - len(x))])
        x = x[:m].copy()
        # fade-out 0.14s di ujung + fade-in kecil 12ms biar tidak klik
        fo = int(0.14 * SR); fi = int(0.012 * SR)
        x[-fo:] *= np.linspace(1.0, 0.0, fo) ** 1.6
        x[:fi] *= np.linspace(0.0, 1.0, fi)
        i0 = int(round(s["vo_start"] * SR))
        i1 = min(n, i0 + m)
        buf[i0:i1] += x[: i1 - i0]
        print(f"  {s['id']}: start {s['vo_start']:.3f}s dur {dur:.3f}s peak {20*np.log10(np.max(np.abs(x))+1e-9):.1f} dBFS")
    peak = np.max(np.abs(buf))
    gain = 0.89 / peak if peak > 0 else 1.0
    buf *= gain
    rms = 20 * np.log10(np.sqrt(np.mean(buf ** 2)) + 1e-12)
    print(f"  peak sebelum {20*np.log10(peak):.2f} dBFS -> gain {20*np.log10(gain):+.2f} dB -> peak {20*np.log10(np.max(np.abs(buf))):.2f} dBFS, rms {rms:.1f} dBFS")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    pcm = np.clip(buf * 32767.0, -32768, 32767).astype("<i2")
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print("  wrote", out_path, os.path.getsize(out_path), "bytes", f"{n/SR:.3f}s")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out/audio_full.wav")
