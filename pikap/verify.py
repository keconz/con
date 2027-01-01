# -*- coding: utf-8 -*-
"""verify.py - QA otomatis untuk hasil hook: ffprobe + cek frame tidak kosong.

    python3 verify.py out/hook.mp4 [frames_dir]

Exit code 1 kalau ada syarat yang gagal. Ringkasan ditulis ke stdout (dan
otomatis masuk GITHUB_STEP_SUMMARY oleh workflow).
"""
import json
import os
import subprocess
import sys

import numpy as np
import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))


def probe(path):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                                   "-of", "json", path])
    return json.loads(raw)


def load_png(path):
    s = cairo.ImageSurface.create_from_png(path)
    w, h = s.get_width(), s.get_height()
    buf = np.frombuffer(bytes(s.get_data()), dtype=np.uint8).reshape(h, s.get_stride() // 4, 4)[:, :w, :3]
    return buf.astype(np.float32) / 255.0


def main():
    path = sys.argv[1]
    fdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "out", "frames")
    tl = json.load(open(os.path.join(HERE, "hook_timeline.json")))
    exp_frames = int(tl["total_frames"])
    if os.path.exists(os.path.join(HERE, "vo_meta.json")):
        exp_frames = int(round(float(json.load(open(os.path.join(HERE, "vo_meta.json")))["total"]) * 30))

    j = probe(path)
    fmt = j["format"]
    v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    au = [s for s in j["streams"] if s["codec_type"] == "audio"]
    dur = float(fmt["duration"])
    size = int(fmt["size"])
    checks = []

    def chk(name, ok, val):
        checks.append((name, bool(ok), str(val)))

    chk("vidéo h264", v["codec_name"] == "h264", v["codec_name"])
    chk("resolusi 720x1280", (v["width"], v["height"]) == (720, 1280), f'{v["width"]}x{v["height"]}')
    chk("pix_fmt yuv420p", v.get("pix_fmt") == "yuv420p", v.get("pix_fmt"))
    chk("fps 30", v["r_frame_rate"] == "30/1", v["r_frame_rate"])
    chk(f"jumlah frame = {exp_frames}", int(v.get("nb_frames", 0)) == exp_frames, v.get("nb_frames"))
    chk("durasi wajar (4.0-4.8 s)", 4.0 <= dur <= 4.8, f"{dur:.3f}")
    chk("ada audio", len(au) == 1, len(au))
    if au:
        a = au[0]
        chk("audio aac mono 48k", a["codec_name"] == "aac" and a["channels"] == 1 and a["sample_rate"] == "48000",
            f'{a["codec_name"]} {a["channels"]}ch {a["sample_rate"]}')
    chk("ukuran > 250 KB", size > 250_000, f"{size} byte")

    stats = []
    frames = sorted(f for f in os.listdir(fdir) if f.lower().endswith(".png"))
    chk("frame QA tersedia (>=4)", len(frames) >= 4, len(frames))
    imgs = []
    for f in frames:
        img = load_png(os.path.join(fdir, f))
        lum = img.mean(axis=2)
        bright = float((lum > 0.72).mean())       # area caption/badge kuning-putih
        dark = float((lum < 0.08).mean())
        stats.append((f, float(lum.mean()), float(lum.std()), bright, dark))
        imgs.append(img)
        chk(f"frame {f} tidak kosong", lum.std() > 0.05 and lum.mean() > 0.05 and lum.mean() < 0.75,
            f"mean {lum.mean():.3f} std {lum.std():.3f}")
    if len(imgs) >= 2:
        d = float(np.abs(imgs[0] - imgs[-1]).mean())
        chk("frame awal vs akhir berbeda (dolly + teks)", d > 0.01, f"diff {d:.4f}")

    ok_all = all(c[1] for c in checks)
    lines = ["## QA hook Pikap", "", f"- file: `{os.path.basename(path)}`", f"- durasi: {dur:.3f} s, {size} byte, {fmt.get('bit_rate')} bps",
             f"- video: {v['codec_name']} {v.get('profile')} {v['width']}x{v['height']} {v.get('pix_fmt')} @ {v['r_frame_rate']} fps, {v.get('nb_frames')} frame",
             ""]
    if au:
        a = au[0]
        lines += [f"- audio: {a['codec_name']} {a['channels']}ch {a['sample_rate']} Hz, {int(a.get('bit_rate', 0))} bps", ""]
    lines += ["| cek | hasil | nilai |", "|---|---|---|"]
    for n, o, val in checks:
        lines.append(f"| {n} | {'PASS' if o else 'FAIL'} | {val} |")
    lines += ["", "| frame | mean lum | std | porsi terang | porsi gelap |", "|---|---|---|---|---|"]
    for f, m, sd, b, dk in stats:
        lines.append(f"| {f} | {m:.3f} | {sd:.3f} | {b:.3f} | {dk:.3f} |")
    out = "\n".join(lines)
    print(out)
    try:
        with open(os.path.join(HERE, "out", "verify.md"), "w") as fh:
            fh.write(out + "\n")
        gs = os.environ.get("GITHUB_STEP_SUMMARY")
        if gs:
            with open(gs, "a") as fh:
                fh.write(out + "\n")
    except Exception as e:
        print("gagal tulis ringkasan:", e)
    print("SEMUA CEK PASS" if ok_all else "ADA CEK GAGAL")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
