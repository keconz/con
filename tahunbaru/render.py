# -*- coding: utf-8 -*-
"""render.py — render video "MALAM TAHUN BARU, MALAH DISURUH LEMBUR!" (60 dtk, 720x1280, 30 fps)."""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time

import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from gfx import W, H, PAD, LW, LH, clamp, lerp, smooth, seg, rgb, set_col, radial, linear, draw_text, FONT_BODY, FONT_DISPLAY
import world
import figure
import overlays

BG = (0.02, 0.025, 0.06)
TWO_PI = 2 * math.pi


def ensure_fonts():
    fdir = os.path.join(HERE, "fonts")
    dst = os.path.expanduser("~/.fonts")
    os.makedirs(dst, exist_ok=True)
    for f in os.listdir(fdir):
        if f.lower().endswith((".ttf", ".otf")):
            t = os.path.join(dst, f)
            if not os.path.exists(t) or os.path.getsize(t) != os.path.getsize(os.path.join(fdir, f)):
                shutil.copyfile(os.path.join(fdir, f), t)
    subprocess.run(["fc-cache", "-f"], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ------------------------------------------------------------------ kamera
def speaker_weights(t, tl):
    w = {"Acil": 0.0, "Neng": 0.0, "Bagus": 0.0}
    for b in tl["beats"]:
        if b["t0"] - 0.12 <= t <= b["t1"] + 0.15:
            k = seg(t, b["t0"] - 0.12, b["t0"] + 0.04) * (1 - seg(t, b["t1"] - 0.02, b["t1"] + 0.15))
            w[b["who"]] = max(w[b["who"]], k)
    for lg in tl["laughs"]:
        if lg["t0"] - 0.05 <= t <= lg["t0"] + lg["dur"] + 0.1:
            w[lg["who"]] = max(w[lg["who"]], 0.9)
    return w


def camera_at(t, tl, wts):
    mt = tl["midnight_t"]
    tamat = tl["tamat_t"]
    intro1 = tl["intro"]["t1"]
    z, ox, oy = 1.0, 0.0, 0.0
    fx, fy = 360.0, 655.0
    if t < intro1:
        k = seg(t, 0, intro1)
        z = lerp(1.075, 1.0, smooth(k))
        oy = lerp(-8, 0, smooth(k))
    else:
        # dorongan lembut terus-menerus (breathing) + drift
        z = 1.012 + 0.006 * math.sin(TWO_PI * 0.11 * t)
        ox = 7.0 * math.sin(TWO_PI * 0.052 * t + 0.7)
        oy = 3.5 * math.sin(TWO_PI * 0.085 * t + 1.3)
        # pan mengikuti pembicara
        pan = 0.0
        for who, ch in figure.CHARS.items():
            pan += (ch["x"] - 360) / 206.0 * wts.get(who, 0.0)
        ox += -20.0 * clamp(pan, -1, 1)
        # punch-in di awal tiap baris
        for b in tl["beats"]:
            dt = t - b["t0"] + 0.04
            if 0 <= dt < 1.2:
                z += 0.030 * math.exp(-dt * 5.0) * (1 - math.exp(-dt * 30))
        # punch saat tengah malam & adegan baru
        for tm, amt in ((mt, 0.075), (tamat, 0.055), (tl["scenes"][1]["t0"], 0.03), (tl["scenes"][2]["t0"], 0.03)):
            dt = t - tm
            if 0 <= dt < 1.5:
                z += amt * math.exp(-dt * 4.5)
        # shake singkat saat punch
        sh = 0.0
        for tm, amt in ((mt, 1.0), (tamat, 0.8)):
            dt = t - tm
            if 0 <= dt < 0.6:
                sh += amt * math.exp(-dt * 10)
        if sh > 0:
            ox += math.sin(t * 97) * 6 * sh
            oy += math.cos(t * 83) * 5 * sh
        if t > tamat:
            z += 0.03 * seg(t, tamat, tl["total"])
    z = clamp(z, 0.98, 1.10)
    return z, fx, fy, ox, oy


def apply_cam(ctx, cam, f):
    z, fx, fy, ox, oy = cam
    s = 1.0 + (z - 1.0) * f
    ctx.translate(fx + ox * f, fy + oy * f)
    ctx.scale(s, s)
    ctx.translate(-fx, -fy)


# ------------------------------------------------------------------ renderer
class Renderer:
    def __init__(self, tl_path, audio_path=None):
        self.tl = json.load(open(tl_path))
        self.audio = audio_path
        self.mt = self.tl["midnight_t"]
        self.tamat = self.tl["tamat_t"]
        self.blevel = {}
        for b in self.tl["beats"]:
            self.blevel[b["id"]] = (b["t0"], b["t1"])
        t0 = time.time()
        self.far = world.build_far()
        self.wall = world.build_wall()
        self.floor = world.build_floor()
        self.fg = world.build_fg()
        self.vignette = overlays.build_vignette()
        self.grain = overlays.build_grain()
        self.bursts = world.make_bursts(self.tl)
        self.cues = figure.build_cues(self.tl)
        self.confetti = overlays.make_confetti(95, 11, -40, W + 40, -120, 560)
        self.confetti2 = overlays.make_confetti(48, 23, -40, W + 40, -40, 430)
        self.build_s = time.time() - t0

    def env_at(self, who, t):
        e = 0.0
        for b in self.tl["beats"]:
            if b["who"] != who:
                continue
            if b["t0"] - 0.10 <= t <= b["t1"] + 0.13:
                k = seg(t, b["t0"] - 0.10, b["t0"] + 0.03) * (1 - seg(t, b["t1"] - 0.02, b["t1"] + 0.13))
                e = max(e, k)
        for lg in self.tl["laughs"]:
            if lg["who"] == who and lg["t0"] - 0.06 <= t <= lg["t0"] + lg["dur"] + 0.08:
                k = seg(t, lg["t0"] - 0.06, lg["t0"] + 0.02) * (1 - seg(t, lg["t0"] + lg["dur"] - 0.08, lg["t0"] + lg["dur"] + 0.08))
                e = max(e, k)
        return e

    def draw_frame(self, ctx, t):
        tl, mt, tamat = self.tl, self.mt, self.tamat
        wts = speaker_weights(t, tl)
        envs = {w: self.env_at(w, t) for w in figure.CHARS}
        cam = camera_at(t, tl, wts)

        # latar
        ctx.save()
        ctx.set_source_rgb(*BG)
        ctx.paint()
        ctx.restore()

        # --- far (0.30) ---
        ctx.save(); apply_cam(ctx, cam, 0.30)
        ctx.set_source_surface(self.far, -PAD, -PAD); ctx.paint()
        world.draw_fireworks(ctx, self.bursts, t)
        ctx.restore()

        # --- wall (0.62) ---
        ctx.save(); apply_cam(ctx, cam, 0.62)
        ctx.set_source_surface(self.wall, -PAD, -PAD); ctx.paint()
        # glow neon papan nama (denyut halus)
        gp = 0.5 + 0.5 * math.sin(TWO_PI * 0.23 * t)
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        radial(ctx, 536, 131, 10, 250, [(0, (1.0, 0.78, 0.35, 0.10 + 0.06 * gp)), (1, (1.0, 0.78, 0.35, 0.0))])
        ctx.rectangle(286, -119, 500, 500); ctx.fill()
        # flash warna dari jendela mengikuti kembang api
        ctx.restore()
        world.draw_clock_live(ctx, t, tl)
        overlays_w = overlays  # alias
        # bunting (2 untaian)
        world.draw_bunting(ctx, t, 22, 176, 520, 214, 26, 12, phase=0.0, flag_w=30, flag_h=36)
        world.draw_bunting(ctx, t, 520, 214, 742, 176, 20, 7, phase=1.3, flag_w=28, flag_h=34)
        world.draw_bunting(ctx, t, 52, 214, 320, 222, 14, 7, phase=2.1, flag_w=24, flag_h=28)
        ctx.restore()

        # --- world plane (1.0): lantai + karakter ---
        ctx.save(); apply_cam(ctx, cam, 1.0)
        ctx.set_source_surface(self.floor, -PAD, -PAD); ctx.paint()
        anchors = {}
        order = sorted(figure.CHARS.keys(), key=lambda w: figure.CHARS[w]["x"])
        # gambar y-sort: semua sama; urut kiri->kanan
        for who in order:
            pose = figure.pose_at(self.cues[who], t)
            env = envs[who]
            b0 = None
            for b in tl["beats"]:
                if b["who"] == who and b["t0"] - 0.08 <= t <= b["t1"] + 0.12:
                    b0 = b
            if b0 is not None:
                flap = abs(math.sin(TWO_PI * 5.1 * (t - b0["t0"]) + figure.CHARS[who]["phase"]))
                mouth = env * (0.22 + 0.78 * flap) if pose["expr"] not in ("laugh", "pray", "smile", "grin", "smirk", "deadpan") else 0.0
                if pose["expr"] in ("laugh",):
                    mouth = 0.0
            else:
                mouth = 0.0
            if t >= tamat and pose["expr"] == "laugh":
                mouth = 0.0
            sweat = 0.0
            if who == "Acil" and pose["expr"] in ("complain", "shock"):
                sweat = 0.9
            anchors[who] = figure.draw_char(ctx, who, t, pose, env, {"mouth_open": mouth, "sweat": sweat})

        # gelombang suara dari mulut pembicara
        for who, env in envs.items():
            if env > 0.08 and t < tamat:
                mx, my = anchors[who]["mouth"]
                d = 1 if figure.pose_at(self.cues[who], t)["dir"] > 0 else -1
                figure.draw_speech_waves(ctx, mx + 20 * d * figure.CHARS[who]["s"], my, t, rgb("#FFFFFF"), strength=env * 0.9)

        overlays.draw_phone_popup(ctx, t, tl)
        overlays.draw_world_extras(ctx, t, tl, anchors, envs, self.cues)
        overlays.draw_name_pills(ctx, t, tl, anchors, envs)
        ctx.restore()

        # --- foreground blur (1.40) ---
        ctx.save(); apply_cam(ctx, cam, 1.40)
        ctx.set_source_surface(self.fg, -PAD, -PAD); ctx.paint()
        ctx.restore()

        # --- layar penuh: vignette, grain ---
        ctx.save()
        ctx.set_source_surface(self.vignette, 0, 0); ctx.paint()
        ctx.restore()
        ctx.save()
        gy = int((t * 7919) % 1280)
        gx = int((t * 104729) % 720)
        ctx.set_source_surface(self.grain, -gx - 360, -gy - 640)
        pat = ctx.get_source()
        pat.set_extend(cairo.EXTEND_REPEAT)
        ctx.paint()
        ctx.restore()

        # --- efek layar: tengah malam, flash, judul, label adegan, caption, TAMAT ---
        overlays.draw_flashes(ctx, t, tl)
        overlays.draw_midnight(ctx, t, tl, self.confetti)
        overlays.draw_confetti(ctx, self.confetti2, t, mt + 0.5, 2.6)
        overlays.draw_confetti(ctx, self.confetti2, t, tamat + 0.02, 2.6, alpha=0.9)
        overlays.draw_title(ctx, t, tl)
        overlays.draw_scene_label(ctx, t, tl)
        overlays.draw_caption(ctx, t, tl)
        overlays.draw_tamat(ctx, t, tl)


# ------------------------------------------------------------------ main
def new_surface():
    buf = bytearray(W * H * 4)
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, W, H, W * 4)
    surf._buf = buf
    return surf


def frame_at(R, t, surf):
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    ctx.save()
    R.draw_frame(ctx, t)
    ctx.restore()
    surf.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", default=os.path.join(HERE, "timeline.json"))
    ap.add_argument("--audio", default=os.path.join(HERE, "out", "audio.wav"))
    ap.add_argument("--out", default=os.path.join(HERE, "out", "malam-tahun-baru-stickman-60s.mp4"))
    ap.add_argument("--stills", default="")
    ap.add_argument("--stills-dir", default="/tmp/stills")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=-1.0)
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--sheet", default="")
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()

    ensure_fonts()
    t_init = time.time()
    R = Renderer(args.timeline)
    print(f"[render] layers built in {R.build_s:.2f}s (init {time.time()-t_init:.2f}s)", flush=True)
    tl = R.tl
    fps = tl["fps"]
    total = tl["total"]

    if args.stills:
        args.stills_dir = args.stills_dir
        os.makedirs(args.stills_dir, exist_ok=True)
        for s in [x for x in os.listdir(args.stills_dir) if x.endswith(".png")]:
            os.remove(os.path.join(args.stills_dir, s))
        surf = new_surface()
        times = [float(x) for x in args.stills.split(",") if x.strip()]
        for t in times:
            frame_at(R, t, surf)
            p = os.path.join(args.stills_dir, f"still_{t:06.2f}.png")
            surf.write_to_png(p)
            print("[still]", p, flush=True)
        # contact sheet 5 kolom
        try:
            from PIL import Image
            imgs = [Image.open(os.path.join(args.stills_dir, f"still_{t:06.2f}.png")).convert("RGB") for t in times]
            cols = 5
            rows = (len(imgs) + cols - 1) // cols
            tw, th = 288, 512
            sheet = Image.new("RGB", (cols * tw, rows * th), (10, 12, 20))
            from PIL import ImageDraw
            dr = ImageDraw.Draw(sheet)
            for i, (im, t) in enumerate(zip(imgs, times)):
                im2 = im.resize((tw, th))
                x, y = (i % cols) * tw, (i // cols) * th
                sheet.paste(im2, (x, y))
                dr.text((x + 6, y + 4), f"t={t:.2f}s", fill=(255, 220, 80))
            outp = os.path.join(args.stills_dir, "contact-sheet.jpg")
            sheet.save(outp, quality=88)
            print("[sheet]", outp, flush=True)
        except Exception as e:
            print("[sheet] skip:", e)
        return

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    f0 = int(round(args.start * fps))
    f1 = int(round((args.end if args.end > 0 else total) * fps))
    n = f1 - f0
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-stats",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    has_audio = (not args.no_audio) and os.path.exists(args.audio)
    if has_audio:
        cmd += ["-ss", f"{args.start:.3f}", "-i", args.audio]
    cmd += ["-c:v", "libx264", "-preset", args.preset, "-crf", str(args.crf), "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.1", "-g", str(fps * 2), "-movflags", "+faststart",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
    if has_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest"]
    cmd += [args.out]
    print("[ffmpeg]", " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = new_surface()
    t0 = time.time()
    for i in range(n):
        fi = f0 + i
        frame_at(R, fi / fps, surf)
        proc.stdin.write(surf._buf)
        if i % 150 == 0:
            el = time.time() - t0
            print(f"[frame] {fi}/{f1} ({100.0*fi/tl['frames']:.0f}%) {el:.1f}s ({el/max(1,i):.3f}s/f)", flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print(f"[done] rc={rc} frames={n} elapsed={time.time()-t0:.1f}s -> {args.out}", flush=True)
    if rc != 0:
        sys.exit(rc)


if __name__ == "__main__":
    main()
