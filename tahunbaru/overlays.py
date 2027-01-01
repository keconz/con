# -*- coding: utf-8 -*-
"""overlays.py — judul, lower-third adegan, caption karaoke, notifikasi HP, momen tengah malam,
TAMAT, emoji vektor, vignette & grain."""
import math
import random

import cairocffi as cairo
import numpy as np

from gfx import (W, H, clamp, lerp, smooth, ease_out, ease_in, seg, back_out, elastic_out, rgb, shade, set_col,
                 circle, ring, line, fill_rrect, stroke_rrect, rrect_path, radial, linear, draw_text, text_w, set_font,
                 FONT_BODY, FONT_DISPLAY, FONT_COND)
from figure import CHARS, GROUND_Y

WHITE = rgb("#FFFFFF")
YELLOW = rgb("#FFD23F")
DARK = rgb("#0A1020")
PANEL = rgb("#0A0F1F")


# ---------------------------------------------------------------- emoji ketawa (vektor)
def draw_laugh_emoji(ctx, cx, cy, r, rot=0.0, alpha=1.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(math.radians(rot))
    s = r / 100.0
    ctx.scale(s, s)
    # badan emoji
    radial(ctx, -28, -34, 10, 150, [(0, rgb("#FFF07A")), (0.55, rgb("#FFD93D")), (1, rgb("#F2A800"))])
    ctx.new_sub_path(); ctx.arc(0, 0, 92, 0, 2 * math.pi); ctx.fill()
    ring(ctx, 0, 0, 92, rgb("#5A3A00"), 1, 10)
    # mata: lengkung tertutup ^ ^
    ctx.save()
    ctx.set_line_width(11); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, rgb("#4A2E00"))
    for ex in (-36, 36):
        ctx.move_to(ex - 20, -10); ctx.curve_to(ex - 10, -34, ex + 10, -34, ex + 20, -10); ctx.stroke()
    # alis
    ctx.set_line_width(9)
    ctx.move_to(-56, -46); ctx.curve_to(-44, -58, -26, -58, -16, -52); ctx.stroke()
    ctx.move_to(56, -46); ctx.curve_to(44, -58, 26, -58, 16, -52); ctx.stroke()
    ctx.restore()
    # mulut terbuka lebar
    ctx.save()
    ctx.move_to(-58, 6); ctx.line_to(58, 6)
    ctx.curve_to(56, 74, -56, 74, -58, 6); ctx.close_path()
    set_col(ctx, rgb("#3B1B0A")); ctx.fill_preserve()
    ctx.save(); ctx.clip()
    # lidah
    ctx.new_sub_path(); ctx.arc(0, 70, 34, 0, 2 * math.pi); set_col(ctx, rgb("#FF5C7A")); ctx.fill()
    ctx.new_sub_path(); ctx.arc(0, 70, 34, 0, 2 * math.pi); set_col(ctx, rgb("#FF8FA5"), 0.6); ctx.fill()
    # gigi atas
    fill_rrect(ctx, -54, 2, 108, 20, 6, rgb("#FFFDF5"))
    ctx.restore()
    ring(ctx, 0, 0, 92, rgb("#5A3A00"), 0, 0)
    ctx.restore()
    ctx.move_to(-58, 6); ctx.line_to(58, 6); ctx.curve_to(56, 74, -56, 74, -58, 6); ctx.close_path()
    set_col(ctx, rgb("#5A3A00")); ctx.set_line_width(9); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    # air mata bahagia (kiri & kanan)
    for sgn in (-1, 1):
        ctx.save()
        tx, ty = sgn * 66, 6
        if sgn < 0:
            ctx.translate(tx, ty); ctx.rotate(math.radians(-24))
        else:
            ctx.translate(tx, ty); ctx.rotate(math.radians(24))
        ctx.move_to(0, -34); ctx.curve_to(26, 4, 22, 28, 0, 28); ctx.curve_to(-22, 28, -26, 4, 0, -34); ctx.close_path()
        radial(ctx, -6, 8, 2, 34, [(0, rgb("#BFF2FF")), (0.6, rgb("#4FC3F7")), (1, rgb("#1E88E5"))])
        ctx.fill_preserve()
        set_col(ctx, rgb("#0D47A1")); ctx.set_line_width(7); ctx.stroke()
        circle(ctx, -7, 8, 5, rgb("#FFFFFF"), 0.8)
        ctx.restore()
    ctx.restore()


# ---------------------------------------------------------------- judul (intro)
def draw_title(ctx, t, tl):
    t1 = tl["intro"]["t1"]
    if t >= t1:
        return
    fade_in = seg(t, 0.0, 0.22)
    fade_out = 1 - seg(t, t1 - 0.28, t1)
    a = fade_in * fade_out
    # lapisan gelap
    ctx.save()
    ctx.set_source_rgba(0.02, 0.03, 0.09, 0.74 * a)
    ctx.rectangle(0, 0, W, H); ctx.fill()
    # starburst / garis komik di belakang judul
    cx, cy = W / 2, 500
    radial(ctx, cx, cy, 60, 480, [(0, (0.15, 0.2, 0.5, 0.55 * a)), (1, (0.02, 0.03, 0.1, 0.0))])
    ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.save()
    ctx.translate(cx, cy)
    rnd = random.Random(5)
    for i in range(28):
        ang = i * (2 * math.pi / 28) + 0.06 * math.sin(t * 2 + i)
        r0, r1 = 200 + rnd.uniform(-20, 30), 600 + rnd.uniform(-40, 80)
        wdt = 0.018 + rnd.uniform(0, 0.014)
        ctx.move_to(math.cos(ang - wdt) * r0, math.sin(ang - wdt) * r0)
        ctx.line_to(math.cos(ang) * r1, math.sin(ang) * r1)
        ctx.line_to(math.cos(ang + wdt) * r0, math.sin(ang + wdt) * r0)
        ctx.close_path()
        set_col(ctx, YELLOW, 0.09 * a); ctx.fill()
    ctx.restore()

    y_off = -70 * ease_in(seg(t, t1 - 0.28, t1))   # exit: naik

    def slam(t0, dur=0.26, overshoot=1.55):
        k = clamp((t - t0) / dur)
        if k <= 0:
            return None
        sc = lerp(overshoot, 1.0, back_out(k, 2.2))
        al = clamp(k * 3.0)
        return sc, al

    # baris 1
    r = slam(0.12)
    if r:
        sc, al = r
        ctx.save(); ctx.translate(cx, 372 + y_off); ctx.rotate(math.radians(-3.0)); ctx.scale(sc, sc)
        draw_text(ctx, "MALAM TAHUN BARU,", 0, 0, 76, FONT_DISPLAY, "bold", color=WHITE, alpha=al * fade_out,
                  stroke=DARK, stroke_w=12, shadow=rgb("#000000"), shadow_off=(0, 7))
        ctx.restore()
    # baris 2
    r = slam(0.42)
    if r:
        sc, al = r
        ctx.save(); ctx.translate(cx, 470 + y_off); ctx.rotate(math.radians(-3.0)); ctx.scale(sc, sc)
        draw_text(ctx, "MALAH DISURUH", 0, 0, 82, FONT_DISPLAY, "bold", color=YELLOW, alpha=al * fade_out,
                  stroke=DARK, stroke_w=12, shadow=rgb("#000000"), shadow_off=(0, 7))
        ctx.restore()
    # baris 3: LEMBUR!
    r = slam(0.70, 0.3, 1.9)
    if r:
        sc, al = r
        shake = math.exp(-max(0, t - 0.96) * 9) * 9
        sx = math.sin(t * 90) * shake
        sy = math.cos(t * 77) * shake
        set_font(ctx, FONT_DISPLAY, 112, "bold")
        lw = ctx.text_extents("LEMBUR!")[4]
        ctx.save(); ctx.translate(cx - 62 + sx, 602 + y_off + sy); ctx.rotate(math.radians(2.0)); ctx.scale(sc, sc)
        # kotak merah di belakang
        fill_rrect(ctx, -lw / 2 - 28, -66, lw + 56, 132, 20, rgb("#E63946"), al * 0.97)
        stroke_rrect(ctx, -lw / 2 - 28, -66, lw + 56, 132, 20, DARK, al, 9)
        draw_text(ctx, "LEMBUR!", 0, -2, 112, FONT_DISPLAY, "bold", color=WHITE, alpha=al,
                  stroke=DARK, stroke_w=11, shadow=rgb("#7A0E1A"), shadow_off=(0, 7))
        ctx.restore()
    # emoji ketawa
    r = slam(0.98, 0.3, 0.3)
    if r:
        sc, al = r
        ex, ey = cx + 238, 548 + y_off
        wob = math.sin(t * 9) * 5
        draw_laugh_emoji(ctx, ex, ey, 82 * sc, rot=-8 + wob, alpha=al * fade_out)
    # pill info
    r = slam(1.18, 0.24, 0.85)
    if r:
        sc, al = r
        ctx.save(); ctx.translate(cx, 752 + y_off); ctx.scale(sc, sc)
        fill_rrect(ctx, -250, -25, 500, 50, 25, rgb("#0A0F1F"), 0.88 * al * fade_out)
        stroke_rrect(ctx, -250, -25, 500, 50, 25, YELLOW, 0.8 * al * fade_out, 3)
        draw_text(ctx, "3 KARYAWAN  •  1 MALAM  •  60 DETIK", 0, 0, 23, FONT_BODY, "bold", color=WHITE, alpha=al * fade_out, letter_space=1.0)
        ctx.restore()
    ctx.restore()


# ---------------------------------------------------------------- lower third adegan
def draw_scene_label(ctx, t, tl):
    for s in tl["scenes"]:
        t0 = s["t0"] + 0.05
        dur = 2.7 if s["id"] == 1 else 2.5
        if t < t0 or t > t0 + dur:
            continue
        k_in = back_out(clamp((t - t0) / 0.34), 1.6)
        k_out = ease_in(clamp((t - (t0 + dur - 0.26)) / 0.26))
        x = -520 * (1 - k_in) - 0 * k_out
        y = 74 - 90 * k_out
        a = clamp((t - t0) / 0.14) * (1 - k_out)
        ctx.save()
        ctx.translate(360 + x, y)
        # tag ADEGAN
        tag = s["tag"]
        set_font(ctx, FONT_BODY, 26, "bold")
        tw = ctx.text_extents(tag)[4]
        w_tag = tw + 44
        fill_rrect(ctx, -332, -27, w_tag, 54, 12, YELLOW, a)
        stroke_rrect(ctx, -332, -27, w_tag, 54, 12, DARK, a, 4)
        draw_text(ctx, tag, -332 + w_tag / 2, 0, 26, FONT_BODY, "bold", color=rgb("#1A1206"), alpha=a, letter_space=1.0)
        # label
        lab = s["label"]
        set_font(ctx, FONT_BODY, 22, "bold")
        while ctx.text_extents(lab)[4] > 500 and ctx.get_font_matrix().xx > 12:
            pass
        fill_rrect(ctx, -332 + w_tag + 8, -27, 656 - w_tag - 8, 54, 12, rgb("#0A0F1F"), 0.86 * a)
        stroke_rrect(ctx, -332 + w_tag + 8, -27, 656 - w_tag - 8, 54, 12, rgb("#FFFFFF"), 0.28 * a, 2)
        draw_text(ctx, lab, -332 + w_tag + 22, 0, 21, FONT_BODY, "bold", color=WHITE, alpha=a, align="left")
        ctx.restore()


# ---------------------------------------------------------------- caption karaoke
def _wrap_words(ctx, words, size, maxw):
    set_font(ctx, FONT_BODY, size, "bold")
    sp = ctx.text_extents(" ")[4] * 1.05 + 4.0
    lines, cur, cur_w = [], [], 0.0
    for w in words:
        ww = ctx.text_extents(w["w"])[4]
        add = ww if not cur else sp + ww
        if cur and cur_w + add > maxw:
            lines.append((cur, cur_w))
            cur, cur_w = [w], ww
        else:
            cur.append(w); cur_w += add
    if cur:
        lines.append((cur, cur_w))
    return lines, sp


def draw_caption(ctx, t, tl):
    beat = None
    for b in tl["beats"]:
        if b["t0"] - 0.08 <= t <= b["t1"] + 0.16:
            beat = b
            break
    if beat is None:
        return
    ch = CHARS[beat["who"]]
    k_in = back_out(clamp((t - (beat["t0"] - 0.08)) / 0.18), 1.2)
    k_out = ease_in(clamp((t - (beat["t1"] + 0.02)) / 0.14))
    dy = 46 * (1 - k_in) + 18 * k_out
    a = clamp((t - (beat["t0"] - 0.08)) / 0.1) * (1 - k_out)
    px, py, pw, ph = 26, 1052, 668, 190
    ctx.save()
    ctx.translate(0, dy)
    # panel
    fill_rrect(ctx, px, py, pw, ph, 24, PANEL, 0.86 * a)
    stroke_rrect(ctx, px, py, pw, ph, 24, rgb("#FFFFFF"), 0.16 * a, 2.5)
    # bar aksen kiri
    ctx.save(); rrect_path(ctx, px, py, pw, ph, 24); ctx.clip()
    ctx.rectangle(px, py, 10, ph); set_col(ctx, ch["main"], a); ctx.fill()
    ctx.restore()
    # tab nama pembicara
    set_font(ctx, FONT_BODY, 24, "bold")
    tw = ctx.text_extents(ch["label"])[4]
    tabw = tw + 46
    fill_rrect(ctx, px + 26, py - 24, tabw, 44, 22, ch["main"], a)
    stroke_rrect(ctx, px + 26, py - 24, tabw, 44, 22, DARK, a, 3.5)
    draw_text(ctx, ch["label"], px + 26 + tabw / 2, py - 2, 24, FONT_BODY, "bold", color=rgb("#FFFFFF"), alpha=a, letter_space=0.8)
    # judgement: 2 atau 3 baris
    maxw = pw - 72
    size = 33
    lines, sp = _wrap_words(ctx, beat["words"], size, maxw)
    if len(lines) > 3:
        size = 29
        lines, sp = _wrap_words(ctx, beat["words"], size, maxw)
    lh = 44 if len(lines) <= 2 else 41
    total_h = lh * len(lines)
    y0 = py + ph / 2 + 8 - total_h / 2 + lh / 2
    set_font(ctx, FONT_BODY, size, "bold")
    for li, (ln, lw) in enumerate(lines):
        x = px + 46 + (maxw - lw) / 2
        y = y0 + li * lh
        for w in ln:
            ww = ctx.text_extents(w["w"])[4]
            active = w["t"] - 0.02 <= t <= w["t"] + w["d"] + 0.06
            spoken = t > w["t"]
            if active:
                col, alpha = YELLOW, 1.0
            elif spoken:
                col, alpha = WHITE, 0.96
            else:
                col, alpha = rgb("#8FA3C4"), 0.80
            if active:
                k_a = clamp((t - (w["t"] - 0.02)) / 0.07)
                fill_rrect(ctx, x - 5, y - size * 0.66, ww + 10, size * 1.32, 9, YELLOW, 0.16 * a * k_a)
            draw_text(ctx, w["w"], x + ww / 2, y, size, FONT_BODY, "bold", color=col, alpha=alpha * a, align="center",
                      shadow=rgb("#000000") if active else None, shadow_off=(0, 3))
            x += ww + sp
    ctx.restore()


# ---------------------------------------------------------------- notifikasi HP (dunia, ikut kamera)
def _wa_icon(ctx, x, y, r, a=1.0):
    circle(ctx, x, y, r, rgb("#25D366"), a)
    ctx.save(); ctx.translate(x, y); ctx.scale(r / 10, r / 10)
    ctx.move_to(-5.5, -1); ctx.curve_to(-5.5, -4.5, -2.8, -6.5, 0.6, -6.5); ctx.curve_to(4.2, -6.5, 6.5, -4, 6.5, -1); ctx.curve_to(6.5, 2.4, 3.6, 4.8, 0, 4.8); ctx.curve_to(-1.3, 4.8, -2.4, 4.5, -3.4, 4); ctx.line_to(-6, 5.4); ctx.line_to(-5.2, 2.6); ctx.close_path()
    set_col(ctx, rgb("#FFFFFF"), a); ctx.fill()
    ctx.restore()


def draw_phone_popup(ctx, t, tl):
    """Kartu notifikasi grup kerja di dekat kepala Acil (koordinat dunia, sudah dalam transform kamera)."""
    t0 = tl["phone_pop_t"]
    t_end = tl["tamat_t"] - 0.15
    if t < t0 or t > t_end:
        return
    B = {b["id"]: b for b in tl["beats"]}
    a = clamp((t - t0) / 0.14) * (1 - seg(t, t_end - 0.22, t_end))
    sc = lerp(0.55, 1.0, back_out(clamp((t - t0) / 0.28), 2.0))
    t_exp = B["l12"]["t0"] - 0.05
    exp = smooth(clamp((t - t_exp) / 0.3))
    bump = math.exp(-max(0, t - t0) * 12) * 0.07
    sc *= 1 + bump + 0.04 * math.exp(-max(0, t - t_exp) * 10)
    cx = 380
    cy = lerp(470, 452, exp)        # pusat kartu (di atas kepala Acil)
    w = 424
    h0, h1 = 108, 204
    h = lerp(h0, h1, exp)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sc, sc)
    ctx.rotate(math.radians(-2.0 + 0.8 * math.sin(t * 1.3)))
    # ekor gelembung ke arah kepala Acil
    ctx.move_to(-46, h / 2 - 4); ctx.line_to(-16, h / 2 + 34); ctx.line_to(4, h / 2 - 4); ctx.close_path()
    set_col(ctx, DARK, a); ctx.fill()
    fill_rrect(ctx, -w / 2, -h / 2, w, h, 22, rgb("#0A1020"), a)
    fill_rrect(ctx, -w / 2 + 5, -h / 2 + 5, w - 10, h - 10, 18, rgb("#F7FAFF"), a)
    # header hijau
    ctx.save(); rrect_path(ctx, -w / 2 + 5, -h / 2 + 5, w - 10, h - 10, 18); ctx.clip()
    ctx.rectangle(-w / 2, -h / 2, w, 52); set_col(ctx, rgb("#1FA855"), a); ctx.fill()
    ctx.restore()
    hy = -h / 2 + 31
    _wa_icon(ctx, -w / 2 + 44, hy, 15, a)
    draw_text(ctx, "GRUP KERJA", -w / 2 + 68, hy, 21, FONT_BODY, "bold", color=rgb("#FFFFFF"), alpha=a, align="left", letter_space=0.5)
    draw_text(ctx, "23:59", w / 2 - 30, hy, 19, FONT_BODY, "bold", color=rgb("#DFFFE9"), alpha=a, align="right")
    # lonceng bergoyang
    wg = math.exp(-max(0, t - t0) * 5) * 0.5
    ctx.save(); ctx.translate(w / 2 - 104, hy); ctx.rotate(math.sin(t * 30) * wg)
    ctx.move_to(0, -4); ctx.curve_to(9, -3, 9, 8, 12, 10); ctx.line_to(-12, 10); ctx.curve_to(-9, 8, -9, -3, 0, -4); ctx.close_path()
    set_col(ctx, YELLOW, a); ctx.fill()
    circle(ctx, 0, 13, 3.2, YELLOW, a)
    ctx.restore()
    # isi ringkas (sebelum dibaca)
    if exp < 1:
        aa = a * (1 - exp)
        draw_text(ctx, "1 pesan baru dari Grup Kerja", -w / 2 + 26, -h / 2 + 76, 23, FONT_BODY, "bold", color=rgb("#12233D"), alpha=aa, align="left")
        draw_text(ctx, "ketuk untuk membaca...", -w / 2 + 26, -h / 2 + 94, 15, FONT_BODY, "normal", color=rgb("#5A6B85"), alpha=aa, align="left")
    # isi lengkap saat dibaca Acil (l12)
    if exp > 0.02:
        aa = a * exp
        ctx.save()
        ctx.translate(0, lerp(-8, 0, exp))
        y1 = -h / 2 + 84
        s1, s2 = "Besok tanggal satu, semua", "karyawan masuk jam enam pagi!"
        set_font(ctx, FONT_BODY, 25, "bold")
        mw = max(ctx.text_extents(s1)[4], ctx.text_extents(s2)[4])
        fs = min(25.0, 25.0 * (w - 62) / mw)
        draw_text(ctx, s1, -w / 2 + 28, y1, fs, FONT_BODY, "bold", color=rgb("#10203A"), alpha=aa, align="left")
        draw_text(ctx, s2, -w / 2 + 28, y1 + 34, fs, FONT_BODY, "bold", color=rgb("#10203A"), alpha=aa, align="left")
        # sorotan "JAM 06.00 PAGI"
        hl = smooth(clamp((t - (B["l12"]["t1"] - 2.2)) / 0.12)) * exp
        fill_rrect(ctx, -w / 2 + 24, y1 + 58, 250, 36, 10, rgb("#FFE9A8"), 0.92 * aa)
        draw_text(ctx, "JAM 06.00 PAGI", -w / 2 + 149, y1 + 76, 22, FONT_DISPLAY, "bold", color=rgb("#B3261E"), alpha=aa, letter_space=1.0)
        ctx.restore()
    ctx.restore()


# ---------------------------------------------------------------- ikon komik di dunia (ikut kamera)
def draw_world_extras(ctx, t, tl, anchors, envs, cues):
    """Pil nama, gelombang suara, tanda seru, titik-titik Bagus, lampu ide, HAHAHA."""
    B = {b["id"]: b for b in tl["beats"]}
    mt = tl["midnight_t"]
    tamat = tl["tamat_t"]

    # --- titik-titik "..." di atas Bagus saat terdiam ---
    p0, p1 = B["l12"]["t1"] + 0.08, B["l13"]["t0"] - 0.05
    if p0 <= t <= p1 and "Bagus" in anchors:
        ax = CHARS["Bagus"]["x"]
        top = anchors["Bagus"]["top"]
        for i in range(3):
            k = clamp((t - p0 - i * 0.22) / 0.18)
            if k <= 0:
                continue
            bob = 6 * math.sin(t * 6 + i)
            circle(ctx, ax - 22 + i * 24, top - 34 - bob * k, 7.5 * back_out(k), rgb("#FFFFFF"), 0.95 * k)
            circle(ctx, ax - 22 + i * 24, top - 34 - bob * k, 7.5 * back_out(k), DARK, 0.0)
            ring(ctx, ax - 22 + i * 24, top - 34 - bob * k, 7.5 * back_out(k), DARK, 0.9 * k, 3)

    # --- tanda seru komik ---
    marks = [
        (B["l06"]["t0"] + 0.32, "Neng", "!!", 0.85, YELLOW),
        (B["l06"]["t0"] + 0.50, "Acil", "!", 0.7, YELLOW),
        (mt - 0.15, "Neng", "!!", 0.9, YELLOW),
        (mt - 0.15, "Acil", "!", 0.8, YELLOW),
        (mt - 0.15, "Bagus", "!", 0.8, YELLOW),
        (B["l10"]["t0"] + 0.15, "Acil", "?!", 0.8, rgb("#7CE0FF")),
        (B["l10"]["t0"] + 0.30, "Bagus", "?", 0.7, WHITE),
        (B["l12"]["t0"] + 1.45, "Neng", "!!", 0.8, YELLOW),
        (B["l12"]["t0"] + 1.55, "Acil", "…", 0.9, WHITE),
        (B["l14"]["t0"] + 0.45, "Neng", "?!", 0.8, YELLOW),
    ]
    for (tm, who, txt, dur, col) in marks:
        k = (t - tm) / dur
        if k < 0 or k > 1 or who not in anchors:
            continue
        sc = back_out(clamp(k / 0.22), 2.4)
        al = 1 - clamp((k - 0.7) / 0.3)
        x = CHARS[who]["x"] + (34 if who == "Neng" else (-46 if who == "Acil" else 44))
        y = anchors[who]["top"] - 46 - 12 * k
        ctx.save(); ctx.translate(x, y); ctx.rotate(0.12 + 0.1 * math.sin(t * 14)); ctx.scale(sc, sc)
        draw_text(ctx, txt, 0, 0, 54, FONT_DISPLAY, "bold", color=col, alpha=al, stroke=DARK, stroke_w=10)
        ctx.restore()

    # --- lampu ide Bagus ---
    ti = B["l13"]["t0"] - 0.32
    k = (t - ti) / 0.95
    if 0 <= k <= 1:
        sc = back_out(clamp(k / 0.25), 2.2)
        al = 1 - clamp((k - 0.72) / 0.28)
        x, y = CHARS["Bagus"]["x"] + 54, anchors["Bagus"]["top"] - 82
        ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
        radial(ctx, 0, -6, 2, 56, [(0, (1.0, 0.92, 0.4, 0.65 * al)), (1, (1.0, 0.92, 0.4, 0.0))])
        ctx.arc(0, -6, 56, 0, 2 * math.pi); ctx.fill()
        circle(ctx, 0, -8, 20, rgb("#FFE45C"), al)
        ring(ctx, 0, -8, 20, DARK, al, 5)
        fill_rrect(ctx, -10, 10, 20, 13, 4, rgb("#B8C2D6"), al)
        stroke_rrect(ctx, -10, 10, 20, 13, 4, DARK, al, 4)
        line(ctx, -8, 27, 8, 27, DARK, 4, al)
        for i in range(5):
            ang = -math.pi / 2 + (i - 2) * 0.52
            line(ctx, math.cos(ang) * 28, -8 + math.sin(ang) * 28, math.cos(ang) * 38, -8 + math.sin(ang) * 38, YELLOW, 4.5, al)
        ctx.restore()

    # --- HAHAHA saat TAMAT ---
    if t >= tamat:
        for i, who in enumerate(("Neng", "Acil", "Bagus")):
            tt = tamat + 0.12 + i * 0.09
            if t < tt:
                continue
            k = (t - tt) / 0.24
            sc = back_out(clamp(k), 2.0)
            b = abs(math.sin(t * 9 + i * 1.3))
            x = CHARS[who]["x"] + (-6 if who == "Neng" else (4 if who == "Acil" else 6))
            y = anchors[who]["top"] - 62 - 8 * b
            ctx.save(); ctx.translate(x, y); ctx.rotate((-6 + 4 * i) * math.pi / 180 + 0.08 * math.sin(t * 11 + i)); ctx.scale(sc, sc)
            draw_text(ctx, "HAHAHA", 0, 0, 40, FONT_DISPLAY, "bold", color=YELLOW, alpha=1.0, stroke=DARK, stroke_w=9,
                      shadow=rgb("#000000"), shadow_off=(0, 4), letter_space=1.0)
            ctx.restore()


def draw_name_pills(ctx, t, tl, anchors, envs):
    """Pil nama kecil di atas tiap karakter (menyala saat dia bicara)."""
    tamat = tl["tamat_t"]
    g_a = 1 - seg(t, tamat - 0.1, tamat + 0.12)
    if g_a <= 0.01:
        return
    for who, ch in CHARS.items():
        if who not in anchors:
            continue
        env = envs.get(who, 0.0)
        top = anchors[who]["top"] - 38
        x = ch["x"]
        sp = 1.0 + (0.16 * env if env > 0.02 else 0.0) + 0.02 * math.sin(t * (2.2 + 3 * env) + ch["phase"])
        al = 0.62 + 0.36 * (env > 0.02)
        ctx.save()
        ctx.translate(x, top)
        ctx.scale(sp, sp)
        set_font(ctx, FONT_BODY, 19, "bold")
        tw = ctx.text_extents(ch["label"])[4]
        w = tw + 30
        fill_rrect(ctx, -w / 2, -16, w, 32, 16, rgb("#0A0F1F"), 0.82 * al * g_a)
        stroke_rrect(ctx, -w / 2, -16, w, 32, 16, ch["main"], al * g_a, 3)
        draw_text(ctx, ch["label"], 0, 0, 19, FONT_BODY, "bold", color=rgb("#FFFFFF"), alpha=(0.95 * al + 0.05) * g_a, letter_space=0.8)
        ctx.restore()


# ---------------------------------------------------------------- tengah malam (layar)
def make_confetti(n, seed, x0, x1, y0, y1):
    rnd = random.Random(seed)
    cols = [rgb("#FF4757"), rgb("#FFD23F"), rgb("#2ED573"), rgb("#3B82F6"), rgb("#FF6BCB"), rgb("#FF9F1A"), rgb("#FFFFFF")]
    out = []
    for i in range(n):
        out.append(dict(x=rnd.uniform(x0, x1), y=rnd.uniform(y0, y1), w=rnd.uniform(7, 14), h=rnd.uniform(12, 22),
                        vy=rnd.uniform(160, 330), vx=rnd.uniform(-40, 40), rot=rnd.uniform(0, 6.28), vr=rnd.uniform(-6, 6),
                        col=rnd.choice(cols), ph=rnd.uniform(0, 6.28)))
    return out


def draw_confetti(ctx, conf, t, t0, dur, alpha=1.0):
    dt = t - t0
    if dt < 0 or dt > dur + 0.8:
        return
    a_all = alpha * (1 - clamp((dt - dur) / 0.8))
    for c in conf:
        y = c["y"] + c["vy"] * dt
        x = c["x"] + c["vx"] * dt + 26 * math.sin(dt * 3 + c["ph"])
        if y > H + 30 or y < -30:
            continue
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(c["rot"] + c["vr"] * dt)
        ctx.scale(1.0, 0.55 + 0.45 * math.sin(dt * 6 + c["ph"]))
        ctx.rectangle(-c["w"] / 2, -c["h"] / 2, c["w"], c["h"])
        set_col(ctx, c["col"], a_all)
        ctx.fill()
        ctx.restore()


def draw_midnight(ctx, t, tl, confetti):
    mt = tl["midnight_t"]
    if t < mt or t > mt + 3.2:
        return
    dt = t - mt
    # kilat putih
    fl = math.exp(-dt * 10)
    ctx.save()
    ctx.set_source_rgba(1.0, 0.96, 0.86, 0.62 * fl)
    ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()
    # confetti
    draw_confetti(ctx, confetti, t, mt, 2.2)
    # teks 2027
    dur = 2.3
    if dt < dur:
        k_in = back_out(clamp(dt / 0.32), 2.4)
        al = clamp(dt / 0.12) * (1 - clamp((dt - (dur - 0.35)) / 0.35))
        cx, cy = 360, 392
        ctx.save()
        ctx.translate(cx, cy - 26 * (1 - clamp(dt / dur)) * 0.0)
        ctx.scale(lerp(0.6, 1.0, k_in), lerp(0.6, 1.0, k_in))
        wob = math.sin(dt * 9) * 0.03 * math.exp(-dt * 3)
        ctx.rotate(wob)
        radial(ctx, 0, 0, 30, 330, [(0, (1.0, 0.82, 0.3, 0.42 * al)), (1, (1.0, 0.82, 0.3, 0.0))])
        ctx.rectangle(-340, -220, 680, 440); ctx.fill()
        draw_text(ctx, "TAHUN BARU!", 0, -132, 62, FONT_DISPLAY, "bold", color=YELLOW, alpha=al, stroke=DARK, stroke_w=11,
                  shadow=rgb("#000000"), shadow_off=(0, 6), letter_space=2.0)
        # 2027 dengan efek neon berlapis
        for dx, dy, col in ((6, 8, rgb("#B3261E")), (0, 0, WHITE)):
            draw_text(ctx, "2027", dx, 8 + dy, 158, FONT_DISPLAY, "bold", color=col, alpha=al, stroke=DARK, stroke_w=14)
        # garis bawah
        fill_rrect(ctx, -150, 104, 300, 12, 6, YELLOW, al)
        ctx.restore()


# ---------------------------------------------------------------- TAMAT
def draw_tamat(ctx, t, tl):
    tamat = tl["tamat_t"]
    if t < tamat - 0.02:
        return
    dt = t - tamat
    # lapisan gelap lembut
    a_ov = 0.46 * seg(t, tamat - 0.02, tamat + 0.25)
    ctx.save()
    ctx.set_source_rgba(0.02, 0.03, 0.08, a_ov)
    ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()
    # badge kecil atas
    al = seg(t, tamat + 0.05, tamat + 0.25)
    ctx.save()
    ctx.translate(360, 118)
    fill_rrect(ctx, -320, -34, 640, 68, 34, rgb("#0A0F1F"), 0.80 * al)
    stroke_rrect(ctx, -320, -34, 640, 68, 34, YELLOW, 0.75 * al, 3)
    draw_text(ctx, "MALAM TAHUN BARU, MALAH DISURUH LEMBUR!", 0, 0, 21, FONT_BODY, "bold", color=WHITE, alpha=al, letter_space=0.6)
    ctx.restore()
    # TAMAT
    k = clamp(dt / 0.22)
    sc = lerp(1.75, 1.0, back_out(k, 2.4))
    shake = math.exp(-dt * 11) * 10
    ctx.save()
    ctx.translate(360 + math.sin(t * 88) * shake, 248 + math.cos(t * 70) * shake)
    ctx.rotate(math.radians(-4.0))
    ctx.scale(sc, sc)
    al2 = clamp(dt / 0.08)
    # coretan kuas kuning
    ctx.save()
    ctx.rotate(math.radians(-1.5))
    fill_rrect(ctx, -262, -34, 524, 104, 26, YELLOW, al2 * 0.95)
    stroke_rrect(ctx, -262, -34, 524, 104, 26, DARK, al2, 9)
    ctx.restore()
    for dx, dy, col in ((7, 9, rgb("#B3261E")), (0, 0, WHITE)):
        draw_text(ctx, "TAMAT", dx, 16 + dy, 132, FONT_DISPLAY, "bold", color=col, alpha=al2, stroke=DARK, stroke_w=13)
    ctx.restore()
    # kredit kecil
    al3 = seg(t, tamat + 0.55, tamat + 0.95)
    if al3 > 0:
        ctx.save()
        ctx.translate(360, 408)
        fill_rrect(ctx, -210, -22, 420, 44, 22, rgb("#0A0F1F"), 0.72 * al3)
        draw_text(ctx, "ANIMASI STICKMAN 2.5D  •  KARYA CON", 0, 0, 20, FONT_BODY, "bold", color=rgb("#CFE0FF"), alpha=al3, letter_space=1.4)
        ctx.restore()
    # fade to black di ujung
    kf = seg(t, tl["total"] - 0.42, tl["total"] - 0.02)
    if kf > 0:
        ctx.save()
        ctx.set_source_rgba(0, 0, 0, kf)
        ctx.rectangle(0, 0, W, H); ctx.fill()
        ctx.restore()


# ---------------------------------------------------------------- flash transisi
def draw_flashes(ctx, t, tl):
    for s in tl["scenes"]:
        dt = t - s["t0"]
        if 0 <= dt < 0.3:
            ctx.save()
            ctx.set_source_rgba(1, 1, 1, 0.30 * math.exp(-dt * 14))
            ctx.rectangle(0, 0, W, H); ctx.fill()
            ctx.restore()


# ---------------------------------------------------------------- vignette + grain
def build_vignette():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    g = cairo.RadialGradient(W / 2, H * 0.46, 240, W / 2, H * 0.5, 860)
    g.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
    g.add_color_stop_rgba(0.6, 0.01, 0.02, 0.08, 0.16)
    g.add_color_stop_rgba(1.0, 0.01, 0.01, 0.05, 0.55)
    ctx.set_source(g)
    ctx.paint()
    return surf


def build_grain(seed=3):
    rnd = np.random.default_rng(seed)
    n = rnd.integers(0, 30, size=(H, W)).astype(np.uint8)
    buf = np.zeros((H, W, 4), dtype=np.uint8)
    buf[..., 0] = n      # B
    buf[..., 1] = n      # G
    buf[..., 2] = n      # R
    buf[..., 3] = n      # A (premultiplied: putih dengan alpha n)
    data = bytearray(buf.tobytes())
    surf = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, W, H, W * 4)
    surf._keep = data
    return surf
