# -*- coding: utf-8 -*-
"""hook.py - prototipe hook "Pikap bak terbuka ini" (segmen 1, +/- 3.6 dtk).

Komposisi per frame:
  1) fill navy
  2) plate diorama low-poly (lowpoly.py + diorama.py): ruko, jalan basah, pikap
  3) glow lampu jendela + pantulan, bayangan cermin pikap, pikap, glow lampu rem
  4) hujan (2D, deterministik dari waktu)
  5) overlay: caption putih tebal + kata aktif kuning, badge kuning "DARI KODE?",
     maskot pixel oranye, vignette
CLI:
  python3 hook.py stills 0.5,1.5,3.0 outdir
  python3 hook.py sheet  0.4,1.2,2.0,3.0 out.jpg
  python3 hook.py video  out/hook.mp4 out/audio.wav
"""
import json
import math
import os
import random
import subprocess
import sys
import time

import numpy as np
import cairocffi as cairo

import lowpoly as lp
import diorama as dz

W, H = 720, 1280
FPS = 30
HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "hook_timeline.json")))
TOTAL = float(TL["total"])
NFRAMES = int(TL["total_frames"])

# kalau VO sudah digenerate (vo_meta.json), pakai waktunya: sinkron caption & panjang total
_META = os.path.join(HERE, "vo_meta.json")
if os.path.exists(_META):
    try:
        _m = json.load(open(_META))
        if _m.get("line1_words"):
            TL["line1"]["words"] = _m["line1_words"]
        if _m.get("line2_words"):
            TL["line2"]["words"] = _m["line2_words"]
        if _m.get("badge_t") is not None:
            TL["badge"]["t"] = _m["badge_t"]
        if _m.get("total"):
            TOTAL = float(_m["total"])
            NFRAMES = int(round(TOTAL * FPS))
    except Exception as e:  # metadata rusak -> tetap pakai timeline statis
        print("vo_meta diabaikan:", e)

FONT = "Montserrat ExtraBold"
YELLOW = (0.955, 0.800, 0.270)
WHITE = (1.0, 1.0, 1.0)
INK = (0.075, 0.070, 0.050)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def back_out(t, k=1.70158):
    t = clamp(t) - 1.0
    return t * t * ((k + 1) * t + k) + 1.0


def set_font(ctx, size, family=FONT):
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_w(ctx, s, size, family=FONT):
    set_font(ctx, size, family)
    return ctx.text_extents(s)[4]


def draw_text(ctx, s, x, y, size, color, alpha=1.0, align="center", shadow=None,
              sh_off=(0, 5), sh_a=0.55, family=FONT):
    """y = tengah kotak tinta glyph."""
    set_font(ctx, size, family)
    e = ctx.text_extents(s)
    w = e[4]
    if align == "center":
        x0 = x - w / 2.0
    elif align == "right":
        x0 = x - w
    else:
        x0 = x
    by = y - e[1] - e[3] / 2.0
    if shadow is not None:
        ctx.move_to(x0 + sh_off[0], by + sh_off[1])
        ctx.set_source_rgba(shadow[0], shadow[1], shadow[2], sh_a * alpha)
        ctx.show_text(s)
    ctx.move_to(x0, by)
    ctx.set_source_rgba(color[0], color[1], color[2], alpha)
    ctx.show_text(s)
    return w


def fit_size(ctx, s, max_w, max_size, family=FONT):
    size = max_size
    while size > 8 and text_w(ctx, s, size, family) > max_w:
        size -= 1
    return size


# ------------------------------------------------------------------ captions
def draw_line1(ctx, t):
    """'Pikap bak terbuka ini' - putih tebal, muncul per kata mengikuti VO."""
    L = TL["line1"]
    size = fit_size(ctx, L["text"], 560, L["size"])
    words = L["words"]
    set_font(ctx, size)
    sp = ctx.text_extents(" ")[4]
    ws = [ctx.text_extents(w["w"])[4] for w in words]
    total = sum(ws) + sp * (len(words) - 1)
    x = 360 - total / 2.0
    cy = L["y"]
    for i, w in enumerate(words):
        p = clamp((t - w["t"]) / 0.10)
        if p > 0:
            a = ease_out(p)
            dy = (1 - a) * 10
            draw_text(ctx, w["w"], x, cy + dy, size, WHITE, alpha=a, align="left",
                      shadow=(0.01, 0.02, 0.06), sh_off=(0, 4), sh_a=0.65)
        x += ws[i] + sp


def draw_badge(ctx, t):
    """Pill kuning 'DARI KODE?' dengan pop-in back-out."""
    B = TL["badge"]
    p = (t - B["t"]) / 0.32
    if p <= 0:
        return
    s = back_out(clamp(p))
    scale = 0.70 + 0.30 * s
    a = clamp(p * 3.0)
    w, h, r = 548.0, 112.0, 28.0
    ctx.save()
    ctx.translate(360, B["y"])
    ctx.rotate(math.radians(-1.2 * (1.0 - s)))
    ctx.scale(scale, scale)
    # bayangan lembut
    ctx.new_sub_path()
    for (dx, dy, aa) in ((0, 9, 0.28 * a),):
        rr(ctx, -w / 2 + dx, -h / 2 + dy, w, h, r)
        ctx.set_source_rgba(0.0, 0.01, 0.04, aa)
        ctx.fill()
    rr(ctx, -w / 2, -h / 2, w, h, r)
    ctx.set_source_rgba(B["fill"][0], B["fill"][1], B["fill"][2], a)
    ctx.fill()
    size = fit_size(ctx, B["text"], 492, 104)
    draw_text(ctx, B["text"], 0, 2, size, INK, alpha=a)
    ctx.restore()


def draw_line2(ctx, t):
    """'bukan difoto, bukan direkam.' - karaoke: kata aktif kuning, yang lain putih."""
    L = TL["line2"]
    words = L["words"]
    size = fit_size(ctx, " ".join(w["w"] for w in words), 566, L["size"])
    set_font(ctx, size)
    sp = ctx.text_extents(" ")[4]
    ws = [ctx.text_extents(w["w"])[4] for w in words]
    total = sum(ws) + sp * (len(words) - 1)
    x = 360 - total / 2.0
    cy = L["y"]
    active = -1
    for i, w in enumerate(words):
        if t >= w["t"]:
            active = i
    for i, w in enumerate(words):
        p = clamp((t - w["t"]) / 0.08)
        if p > 0:
            col = YELLOW if i == active else WHITE
            draw_text(ctx, w["w"], x, cy + (1 - ease_out(p)) * 6, size, col,
                      alpha=ease_out(p), align="left",
                      shadow=(0.01, 0.02, 0.06), sh_off=(0, 3), sh_a=0.65)
        x += ws[i] + sp


def rr(ctx, x, y, w, h, r):
    import cairocffi
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


# ------------------------------------------------------------------ mascot
def draw_mascot(ctx, x0, y0, cell, t=0.0):
    """Maskot pixel 'Mang Kecon': kepala oranye, headphone gelap, outline putih,
    plus kuning di kanan-atas. Animasi: bob halus (2 px)."""
    bob = math.sin(t * 6.2) * 1.5
    ctx.save()
    ctx.translate(x0, y0 + bob)

    def px(c, r, w=1, h=1, col=(1, 1, 1), a=1.0):
        ctx.rectangle(c * cell, r * cell, w * cell, h * cell)
        ctx.set_source_rgba(col[0], col[1], col[2], a)
        ctx.fill()

    OR = (0.800, 0.412, 0.290)
    OR_L = (0.880, 0.520, 0.370)
    OR_D = (0.640, 0.310, 0.215)
    DR = (0.115, 0.130, 0.175)
    WHT = (0.965, 0.955, 0.935)
    MTH = (0.180, 0.090, 0.070)
    YEL = (0.975, 0.800, 0.240)

    # outline putih (digambar dulu)
    px(1, 4, 1, 7, WHT)            # kiri
    px(2, 11, 1, 3, WHT)
    px(3, 14, 1, 2, WHT)
    px(4, 16, 2, 2, WHT)
    px(5, 18, 13, 1, WHT)          # bawah
    px(6, 19, 11, 1, WHT)
    px(22, 4, 1, 2, WHT)           # kanan
    px(22, 11, 1, 6, WHT)
    px(20, 17, 2, 1, WHT)
    # headphone
    px(4, 1, 17, 2, DR)            # band atas
    px(2, 3, 3, 8, DR)             # cup kiri
    px(20, 3, 3, 8, DR)            # cup kanan
    px(2, 3, 2, 1, (0.20, 0.22, 0.29))
    px(21, 3, 2, 1, (0.20, 0.22, 0.29))
    # wajah
    px(5, 3, 15, 1, OR_L)
    px(4, 4, 17, 12, OR)
    px(5, 16, 15, 1, OR)
    px(7, 17, 11, 1, OR_D)
    # mata
    px(7, 7, 2, 2, WHT)
    px(14, 7, 2, 2, WHT)
    # mulut + mic
    px(11, 11, 3, 1, MTH)
    px(16, 13, 3, 1, DR)
    # plus kuning di kanan atas
    px(19, 0, 5, 1, YEL)
    px(21, -1, 1, 3, YEL)
    ctx.restore()


# ------------------------------------------------------------------ rain / fx
def draw_rain(ctx, t, n=180, seed=7, alpha_mul=1.0, t_max=1e9):
    rnd = random.Random(seed)
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        x0 = rnd.uniform(-60, 780)
        sp = rnd.uniform(1000, 2100)
        ln = rnd.uniform(18, 58)
        a = rnd.uniform(0.07, 0.30) * alpha_mul
        lw = rnd.uniform(1.0, 1.9)
        ph = rnd.uniform(0, H + 260)
        y = (ph + sp * t) % (H + 260) - 130
        x = x0 - 0.190 * (y - 600)
        ctx.move_to(x, y)
        ctx.line_to(x + 0.190 * ln, y - ln)
        ctx.set_source_rgba(0.86, 0.90, 1.0, a)
        ctx.set_line_width(lw)
        ctx.stroke()
    ctx.restore()


def draw_vignette(ctx):
    g = cairo.RadialGradient(360, 640, 380, 360, 640, 880)
    g.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
    g.add_color_stop_rgba(1.0, 0.010, 0.015, 0.050, 0.50)
    ctx.set_source(g)
    ctx.paint()


# ------------------------------------------------------------------ frame
_ENV = None
_TEXT = None
_TRUCK = None


def _assets():
    global _ENV, _TEXT, _TRUCK
    if _ENV is None:
        _ENV = dz.build_env()
        _TRUCK = dz.build_truck()
        for pp in _TRUCK.polys:          # taruh pikap di dunianya
            pp["pts"][:, 0] += dz.TRUCK_X
            pp["pts"][:, 2] += dz.TRUCK_Z0
    return _ENV, _TRUCK


def render_frame(ctx, t):
    env, texts, glows = _assets()[0]
    truck = _assets()[1]
    ctx.save()
    ctx.set_source_rgb(0.035, 0.045, 0.105)
    ctx.paint()
    cam = dz.camera_at(t, TOTAL)

    # ---------- plate: lingkungan ----------
    lp.draw_scene(ctx, env, cam, fog_near=22.0, fog_far=78.0, fog_max=0.92)

    def _vis(pts):
        xy, zz = cam.project(pts)
        if zz.min() < 1.2 or not np.isfinite(xy).all():
            return False
        return (xy[:, 0].max() > -300 and xy[:, 0].min() < W + 300 and
                xy[:, 1].max() > -400 and xy[:, 1].min() < H + 300 and
                abs(xy[:, 0]).max() < 5000 and abs(xy[:, 1]).max() < 5000)

    # teks papan nama & banner (affine di atas quad 3D)
    for kind, a in texts:
        if kind == "sign":
            x, y0, y1, z0, z1, txt, col = a
            if not _vis([(x, y1, z0), (x, y1, z1), (x, y0, z0), (x, y0, z1)]):
                continue
            tl, tr, bl, br = lp.quad_x(cam, x, y0, y1, z0, z1)
            # depth fog sederhana: pudarkan dengan z
            zc = float(np.mean(cam.cam([(x, (y0 + y1) / 2, (z0 + z1) / 2)])[:, 2]))
            f = clamp((zc - 21.0) / 55.0)
            c = tuple(np.array(col) * (1 - f) + np.array(lp.FOG_COL) * f)
            if tr[0] - tl[0] > 3.0:
                lp.text_on_quad(ctx, txt, tl, tr, bl, c, alpha=1.0, fill=0.80)
        else:
            x, y0, y1, z, txt, col = a
            if not _vis([(x, y1, z - 0.2), (x, y1, z + 0.2), (x, y0, z - 0.2), (x, y0, z + 0.2)]):
                continue
            tl, tr, bl, br = lp.quad_x(cam, x, y0, y1, z - 0.20, z + 0.20)
            zc = float(cam.cam([(x, (y0 + y1) / 2, z)])[0, 2])
            f = clamp((zc - 21.0) / 55.0)
            c = tuple(np.array(col) * (1 - f) + np.array(lp.FOG_COL) * f)
            if bl[1] - tl[1] > 6.0:
                # teks vertikal: maju ke bawah (tl->bl), arah turun glyph ke kanan (tl->tr)
                lp.text_on_quad(ctx, txt, tl, bl, tr, c, alpha=1.0, fill=0.78)

    # glow jendela & pantulan hangat
    for pos, col, r, a, sx, sy in glows:
        lp.glow(ctx, cam, pos, col, r, alpha=a, sx=sx, sy=sy)

    # ---------- bayangan cermin + pikap ----------
    dz.draw_reflection(ctx, truck, cam)
    lp.draw_scene(ctx, truck, cam, fog_near=12.0, fog_far=40.0, fog_max=0.5)

    # teks pelat di badan pikap
    # tailgate: "TB. Kecon Makmur" merah di panel putih
    zt = dz.TRUCK_Z0 - 0.055
    tx, x0, x1 = dz.TRUCK_X - 0.585, 0.0, 1.0
    # kotak putih panel + garis merah
    tl, tr, bl, br = lp.quad_x(cam, 0, 0, 0, 0, 0) if False else (None, None, None, None)
    xy, _ = cam.project([
        (dz.TRUCK_X - 0.60, 1.40, zt), (dz.TRUCK_X + 0.60, 1.40, zt),
        (dz.TRUCK_X + 0.60, 1.13, zt), (dz.TRUCK_X - 0.60, 1.13, zt)])
    p0, p1, p2, p3 = xy[0], xy[1], xy[2], xy[3]
    ctx.new_path()
    ctx.move_to(*p0); ctx.line_to(*p1); ctx.line_to(*p2); ctx.line_to(*p3); ctx.close_path()
    ctx.set_source_rgba(0.90, 0.88, 0.84, 0.96)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.80, 0.22, 0.20, 1.0)
    ctx.set_line_width(3.0)
    ctx.stroke()
    # inset putih lagi agar border terlihat
    cxm = (p0 + p1 + p2 + p3) / 4.0
    q = [cxm + (p - cxm) * 0.90 for p in (p0, p1, p2, p3)]
    ctx.new_path()
    ctx.move_to(*q[0]); ctx.line_to(*q[1]); ctx.line_to(*q[2]); ctx.line_to(*q[3]); ctx.close_path()
    ctx.set_source_rgba(0.92, 0.90, 0.86, 1.0)
    ctx.fill()
    lp.text_on_quad(ctx, "TB. Kecon Makmur", q[0], q[1], q[3], (0.80, 0.17, 0.15), alpha=0.97, fill=0.86)

    # pelat nomor "B 2027 KD" putih di atas hitam
    zp = dz.TRUCK_Z0 - 0.202
    xy, _ = cam.project([
        (dz.TRUCK_X - 0.262, 0.800, zp), (dz.TRUCK_X + 0.262, 0.800, zp),
        (dz.TRUCK_X + 0.262, 0.615, zp), (dz.TRUCK_X - 0.262, 0.615, zp)])
    p0, p1, p2, p3 = xy[0], xy[1], xy[2], xy[3]
    ctx.new_path()
    ctx.move_to(*p0); ctx.line_to(*p1); ctx.line_to(*p2); ctx.line_to(*p3); ctx.close_path()
    ctx.set_source_rgba(0.055, 0.060, 0.075, 1.0)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.90, 0.90, 0.88, 0.95)
    ctx.set_line_width(1.6)
    ctx.stroke()
    ctx.new_path()
    q = [(p0 + p1 + p2 + p3) / 4.0 + (p - (p0 + p1 + p2 + p3) / 4.0) * 0.86 for p in (p0, p1, p2, p3)]
    ctx.move_to(*q[0]); ctx.line_to(*q[1]); ctx.line_to(*q[2]); ctx.line_to(*q[3]); ctx.close_path()
    ctx.set_source_rgba(0.055, 0.060, 0.075, 1.0)
    ctx.fill()
    lp.text_on_quad(ctx, "B 2027 KD", q[0], q[1], q[3], (0.95, 0.95, 0.93), alpha=0.98, fill=0.86)

    # glow lampu rem
    for pos, col, r, a in dz.TAIL_GLOWS:
        lp.glow(ctx, cam, pos, col, r, alpha=a, sx=1.0, sy=0.9, core=0.3)

    # ---------- hujan ----------
    draw_rain(ctx, t, n=170, seed=7, alpha_mul=0.95)
    draw_rain(ctx, t, n=22, seed=21, alpha_mul=0.55)   # tetes besar dekat lensa

    # ---------- overlay ----------
    draw_line1(ctx, t)
    draw_badge(ctx, t)
    draw_line2(ctx, t)
    draw_mascot(ctx, 556, 1074, 5.0, t)

    draw_vignette(ctx)
    ctx.restore()


# ------------------------------------------------------------------ CLI
def _surface(w=W, h=H):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    return surf, cairo.Context(surf)


def cmd_stills(times, outdir):
    os.makedirs(outdir, exist_ok=True)
    for t in times:
        surf, ctx = _surface()
        render_frame(ctx, t)
        surf.flush()
        p = os.path.join(outdir, f"frame_{t:05.2f}s.png")
        surf.write_to_png(p)
        print("wrote", p, os.path.getsize(p))


def cmd_sheet(times, out):
    cols = min(4, len(times))
    rows = (len(times) + cols - 1) // cols
    sw, sh = 288, 512
    pad, lab = 10, 34
    sheet_w = cols * sw + (cols + 1) * pad
    sheet_h = rows * (sh + lab) + (rows + 1) * pad
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, sheet_w, sheet_h)
    c = cairo.Context(s)
    c.set_source_rgb(0.04, 0.05, 0.09)
    c.paint()
    for i, t in enumerate(times):
        surf, ctx = _surface()
        render_frame(ctx, t)
        surf.flush()
        cx = pad + (i % cols) * (sw + pad)
        cy = pad + (i // cols) * (sh + lab + pad)
        c.save()
        c.translate(cx, cy + lab)
        k = sw / W
        c.scale(k, k)
        c.set_source_surface(surf, 0, 0)
        c.paint()
        c.restore()
        c.set_source_rgb(0.95, 0.93, 0.85)
        c.select_font_face("Montserrat ExtraBold", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(20)
        c.move_to(cx + 4, cy + 26)
        c.show_text(f"#{i+1:02d}  t={t:.2f}s  f{int(round(t*FPS))}")
    s.write_to_png(out)
    print("sheet:", out)


def cmd_video(out_path, audio_path):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio_path and os.path.exists(audio_path):
        cmd += ["-i", audio_path, "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "1"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.0", "-tune", "animation",
            "-movflags", "+faststart", "-t", f"{NFRAMES / FPS:.3f}",
            "-metadata", "title=Pikap TB Kecon Makmur - Hook Prototype (720x1280)",
            out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    t0 = time.time()
    for f in range(NFRAMES):
        render_frame(ctx, f / FPS)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
        if f % 30 == 0:
            print(f"frame {f}/{NFRAMES} ({time.time()-t0:.1f}s)", flush=True)
    p.stdin.close()
    rc = p.wait()
    print("ffmpeg rc", rc, "frames", NFRAMES, "elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        cmd_stills([float(x) for x in sys.argv[2].split(",")], sys.argv[3] if len(sys.argv) > 3 else "out/stills")
    elif mode == "sheet":
        cmd_sheet([float(x) for x in sys.argv[2].split(",")], sys.argv[3])
    elif mode == "video":
        cmd_video(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
