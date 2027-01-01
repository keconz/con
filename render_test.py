# -*- coding: utf-8 -*-
"""render_test.py — render snippet pendek (default 0-10s) 720x1280 @30fps H.264 + audio.
File baru (Phase 2). Tidak mengubah render.py.
Usage: python3 render_test.py out/test_10s.mp4 out/audio_full.wav [t_start=0] [t_end=10]
"""
import sys, time, subprocess
import cairocffi as cairo
import render

def main(out_path, audio_path, t_start=0.0, t_end=10.0, fw=720, fh=1280):
    FPS = render.FPS
    f0 = int(round(t_start * FPS)); f1 = int(round(t_end * FPS))
    dur = (f1 - f0) / FPS
    k = fw / render.W
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{fw}x{fh}", "-r", str(FPS), "-i", "-",
           "-t", f"{dur:.3f}", "-i", audio_path,
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.0", "-tune", "animation",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart",
           "-metadata", "title=PERSIB TALK — Render Test 10s (720x1280)",
           out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, fw, fh)
    ctx = cairo.Context(surf)
    t0 = time.time()
    for f in range(f0, f1):
        gt = f / FPS
        ctx.save(); ctx.scale(k, k)
        render.render_frame(ctx, gt)
        ctx.restore()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
        if (f - f0) % 30 == 0:
            print(f"frame {f - f0}/{f1 - f0}  t={gt:.2f}s  ({time.time() - t0:.1f}s)", flush=True)
    p.stdin.close()
    rc = p.wait()
    print("ffmpeg rc", rc, "frames", f1 - f0, "dur", dur, "elapsed", round(time.time() - t0, 1), "s")

if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], float(a[3]) if len(a) > 3 else 0.0, float(a[4]) if len(a) > 4 else 10.0)
