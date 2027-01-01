# -*- coding: utf-8 -*-
"""Render frames with cairo and pipe to ffmpeg. Usage:
   python3 render.py stills t1,t2,...   (global seconds -> stills/frame_<t>.png, half-size)
   python3 render.py video out.mp4 audio.wav
"""
import sys, json, os, math, subprocess, time
import cairocffi as cairo
from sticklib import *
import ui, scenes

D = json.load(open("timeline.json"))
SEGMENTS = D["segments"]
TOTAL = D["total"]
FPS = D["fps"]

def find_seg(gt):
    for s in SEGMENTS:
        if s["start"] <= gt < s["end"]:
            return s
    return SEGMENTS[-1]

def render_frame(ctx, gt):
    ctx.save()
    # global fade in/out
    fade = 1.0
    if gt < 0.35: fade = clamp(gt / 0.35)
    if gt > TOTAL - 0.45: fade = clamp((TOTAL - gt) / 0.45)
    # base fill
    ctx.set_source_rgba(0.016, 0.024, 0.065, 1.0); ctx.paint()
    seg = find_seg(gt)
    tb = gt - seg["start"]
    # global camera shake events (time, amp, dur)
    shake = (0.0, 0.0)
    for (te, amp, dur) in scenes.SHAKES:
        if te <= gt <= te + dur:
            k = 1 - (gt - te) / dur
            shake = (amp * k * math.sin((gt - te) * 62 + 1.0), amp * k * 0.8 * math.cos((gt - te) * 53))
            break
    ctx.save()
    ctx.translate(shake[0], shake[1])
    scenes.scene(seg, ctx, tb, gt)
    ctx.restore()
    # HUD
    if seg["kind"] == "beat":
        idx = [s["id"] for s in SEGMENTS if s["kind"] == "beat"].index(seg["id"])
        ui.draw_header(ctx, idx, 6, 1.0, gt)
        ui.draw_caption(ctx, seg, tb, gt)
    # transitions (wipe) around boundaries
    for b in scenes.WIPES:
        te, color = b
        p = (gt - (te - 0.24)) / 0.48
        if 0 < p < 1:
            ui.draw_wipe(ctx, p, color)
    if fade < 1.0:
        ctx.set_source_rgba(0.0, 0.005, 0.02, 1.0 - fade); ctx.paint()
    ctx.restore()

def stills(times, scale=0.5, outdir="stills"):
    os.makedirs(outdir, exist_ok=True)
    for gt in times:
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
        ctx = cairo.Context(surf)
        render_frame(ctx, gt)
        surf.flush()
        path = f"{outdir}/f_{gt:06.2f}.png"
        surf.write_to_png(path)
        # downscaled copy for vision QA
        subprocess.run(["convert", path, "-resize", f"{int(100*scale)}%", f"{outdir}/s_{gt:06.2f}.png"], check=True)
    print("stills written")

def sheet(times, out, cols=3, scale=0.30):
    """contact sheet of small frames"""
    smalls = []
    for gt in times:
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); ctx = cairo.Context(surf)
        render_frame(ctx, gt); surf.flush()
        p = f"/tmp/_sheet_{os.getpid()}_{gt:.2f}.png"; surf.write_to_png(p); smalls.append(p)
    w = int(W * scale); h = int(H * scale)
    rows = (len(smalls) + cols - 1) // cols
    cmd = ["montage"] + smalls + ["-tile", f"{cols}x{rows}", "-geometry", f"{w}x{h}+6+6", "-background", "#111827", out]
    subprocess.run(cmd, check=True)
    for p in smalls: os.remove(p)
    print("sheet:", out)

def video(out_path, audio_path):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio_path,
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-level", "4.2", "-tune", "animation",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-movflags", "+faststart", "-shortest",
           "-metadata", "title=PERSIB TALK — Bagus & Samsul: 0-0 Lagi?",
           out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = D["total_frames"]
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    t0 = time.time()
    for f in range(n):
        gt = f / FPS
        render_frame(ctx, gt)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
        if f % 150 == 0:
            print(f"frame {f}/{n} ({time.time()-t0:.1f}s)", flush=True)
    p.stdin.close()
    rc = p.wait()
    print("ffmpeg rc", rc)

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        stills([float(x) for x in sys.argv[2].split(",")], float(sys.argv[3]) if len(sys.argv) > 3 else 0.5)
    elif mode == "sheet":
        sheet([float(x) for x in sys.argv[2].split(",")], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
    elif mode == "video":
        video(sys.argv[2], sys.argv[3])
