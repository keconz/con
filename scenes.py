# -*- coding: utf-8 -*-
"""scenes.py — scene layer for render.py  (Phase 2 recovery, dibuat ulang 2026-01-01).

Interface yang dipakai render.py:
    SHAKES : list[(t_global, amplitude_px, duration_s)]   -> camera shake events
    WIPES  : list[(t_global, (r,g,b))]                    -> wipe transition di boundary beat
    scene(seg, ctx, tb, gt)                               -> gambar 1 segmen penuh
        seg : dict dari timeline.json (kind: intro|beat|outro, id, speaker, words, chunks, ...)
        tb  : waktu lokal segmen (detik, gt - seg["start"])
        gt  : waktu global (detik)

Semua koordinat world 1080x1920. HUD (header, caption, wipe, fade) digambar oleh render.py,
scenes.py hanya: background stadion + karakter stickman + props + kartu overlay + ticker.
"""
import math
import cairocffi as cairo
from sticklib import *
import ui

HOR = ui.HORIZON          # 1105 horizon rumput
GY = 1350.0               # garis tanah tempat karakter berdiri
GXB, GXS, CS = 300.0, 780.0, 1.15   # posisi x Bagus, Samsul, skala karakter

# ---------------------------------------------------------------- transitions
WIPES = [
    (4.000,  BLUE),      # intro -> b1
    (12.467, ORANGE),    # b1 -> s1
    (21.367, BLUE),      # s1 -> b2
    (29.567, ORANGE),    # b2 -> s2
    (39.733, BLUE),      # s2 -> b3
    (47.133, ORANGE),    # b3 -> s3
    (56.567, GOLD),      # s3 -> outro
]

SHAKES = [
    (1.86, 13.0, 0.30),   # intro: judul "0-0 LAGI?" nge-stamp
    (31.62, 9.0, 0.22),   # s2: tendangan bola
    (43.63, 20.0, 0.34),  # b3: maung NYAP NYAP (digigit)
    (54.02, 10.0, 0.26),  # s3: maung buka mulut (lapar)
    (57.02, 12.0, 0.26),  # outro: stamp "14 JANUARI"
]

# ---------------------------------------------------------------- time helpers
def wt(sg, i):
    """(start, end) dalam tb untuk kata ke-i dari seg['words'] (VO mulai 0.35s setelah beat)."""
    w = sg["words"][i]
    return (w["t"] + 0.35, w["t"] + w["d"] + 0.35)

def wob(tb, freq=2.0, amp=10.0, ph=0.0):
    return amp * math.sin(tb * freq * 2 * math.pi + ph)

def talk(sg, tb):
    """buka-tutup mulut (0..1) sinkron batas kata dari TTS."""
    for w in sg["words"]:
        t0 = w["t"] + 0.35; t1 = t0 + w["d"]
        if t0 <= tb < t1:
            u = (tb - t0) / max(w["d"], 1e-3)
            env = 0.5 + 0.5 * math.sin(math.pi * min(1.0, u))
            return clamp((0.28 + 0.60 * abs(math.sin((tb - t0) * 2 * math.pi * 5.0))) * env)
    return 0.0

def popw(tb, a, b):
    """window 0->1->0 selama [a,b] (untuk aksen gerakan)."""
    return pulse(tb, a, b)

def cam_begin(ctx, z, cx, cy):
    ctx.save()
    ctx.translate(540.0, 960.0); ctx.scale(z, z); ctx.translate(-cx, -cy)

def cam_end(ctx):
    ctx.restore()

def pop_in(ctx, tb, t0, t1, at, fn, din=0.30, dout=0.22, k=1.70158):
    """Gambar overlay fn(ctx, alpha, tb) dengan pop-in/fade-out di sekitar titik `at`."""
    if tb <= t0 or tb >= t1:
        return
    a_in = ease_out(clamp((tb - t0) / din))
    a_out = clamp((t1 - tb) / dout)
    a = min(a_in, a_out)
    if a <= 0.012:
        return
    sc = back_out(clamp((tb - t0) / din), k)
    ctx.save()
    ctx.translate(at[0], at[1]); ctx.scale(0.80 + 0.20 * sc, 0.80 + 0.20 * sc); ctx.translate(-at[0], -at[1])
    fn(ctx, a, tb)
    ctx.restore()

# ---------------------------------------------------------------- small icons
def icon_replay(ctx, x, y, r, rot, color, a=1.0, lw=None):
    lw = lw or max(3.0, r * 0.26)
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(lw); set_col(ctx, color, a)
    a0 = rot - math.radians(230); a1 = rot + math.radians(20)
    ctx.new_sub_path(); ctx.arc(x, y, r, a0, a1); ctx.stroke()
    # arrow head at a1 pointing clockwise (arah gambar cairo: sudut bertambah = searah jarum jam di layar)
    hx, hy = x + r * math.cos(a1), y + r * math.sin(a1)
    tx, ty = -math.sin(a1), math.cos(a1)       # tangent searah jarum jam
    nx, ny = math.cos(a1), math.sin(a1)
    hs = r * 0.52
    ctx.new_sub_path(); ctx.move_to(hx + tx * hs * 0.95, hy + ty * hs * 0.95)
    ctx.line_to(hx - tx * hs * 0.35 + nx * hs * 0.72, hy - ty * hs * 0.35 + ny * hs * 0.72)
    ctx.line_to(hx - tx * hs * 0.35 - nx * hs * 0.72, hy - ty * hs * 0.35 - ny * hs * 0.72)
    ctx.close_path(); set_col(ctx, color, a); ctx.fill()
    # play triangle
    ctx.new_sub_path(); ctx.move_to(x - r * 0.22, y - r * 0.30); ctx.line_to(x + r * 0.34, y); ctx.line_to(x - r * 0.22, y + r * 0.30)
    ctx.close_path(); ctx.fill(); ctx.restore()

def icon_tv(ctx, x, y, w, h, color, a=1.0, lw=5.0):
    fill_rrect(ctx, x - w/2, y - h/2, w, h, h*0.16, OUTLINE, a)
    stroke_rrect(ctx, x - w/2, y - h/2, w, h, h*0.16, color, a, lw)
    line(ctx, x - w*0.16, y + h/2 + 2, x - w*0.24, y + h/2 + 16, color, lw, a)
    line(ctx, x + w*0.16, y + h/2 + 2, x + w*0.24, y + h/2 + 16, color, lw, a)
    ctx.save(); ctx.new_sub_path(); ctx.move_to(x - w*0.12, y - h*0.20); ctx.line_to(x + w*0.20, y); ctx.line_to(x - w*0.12, y + h*0.20)
    ctx.close_path(); set_col(ctx, color, a); ctx.fill(); ctx.restore()

def icon_house(ctx, x, y, w, color, a=1.0, body=(0.08, 0.11, 0.26), lw=5.0):
    """rumah kecil; x,y = tengah alas."""
    h = w * 0.62
    fill_rrect(ctx, x - w/2, y - h, w, h, 6, body, a*0.95)
    stroke_rrect(ctx, x - w/2, y - h, w, h, 6, color, a, lw)
    ctx.new_sub_path(); ctx.move_to(x - w*0.60, y - h + 4); ctx.line_to(x, y - h - w*0.46); ctx.line_to(x + w*0.60, y - h + 4); ctx.close_path()
    set_col(ctx, color, a); ctx.fill_preserve(); ctx.set_line_width(lw); set_col(ctx, OUTLINE, a); ctx.line_join = cairo.LINE_JOIN_ROUND; ctx.stroke()
    fill_rrect(ctx, x - w*0.11, y - h*0.52, w*0.22, h*0.52, 3, color, a*0.9)

def icon_popcorn_mini(ctx, x, y, s, a=1.0):
    draw_popcorn_bucket(ctx, x, y, s, a)

# ---------------------------------------------------------------- overlay cards
def ov_replay(ctx, a, tb):
    x, y, w, h = 250, 196, 580, 190
    ui.card(ctx, x, y, w, h, 32, (0.042, 0.066, 0.160), alpha=a, border=BLUE_L, border_a=0.9, accent=BLUE, accent_h=10)
    icon_replay(ctx, x + 92, y + h/2 + 4, 38, tb * 2.6, BLUE_L, a)
    draw_text(ctx, "NONTON ULANGAN", x + 330, y + h/2 + 4, 82, FONT_TITLE, True, INK, a, max_w=380)

def ov_qmark(ctx, a, tb):
    draw_text(ctx, "?", 452, 792 + 10 * math.sin(tb * 4), 150, FONT_NUM, True, YELLOW, a, stroke=OUTLINE, stroke_w=14)

def ov_score_s1(ctx, a, tb):
    x, y, w, h = 150, 196, 780, 290
    ui.card(ctx, x, y, w, h, 36, (0.042, 0.066, 0.160), alpha=a, border=ORANGE_L, border_a=0.85, accent=ORANGE, accent_h=10)
    # top pill
    pw = 360
    ui.pill(ctx, 540 - pw/2, y + 30, pw, 52, "PEKAN 17 • 27 DES 2026", 28, fg=YELLOW, bg=(0.02, 0.03, 0.08, 1), border=(0.35, 0.42, 0.62), alpha=a)
    cy = y + 175
    draw_text(ctx, "PERSIB", 312, cy, 76, FONT_TITLE, True, BLUE_L, a, max_w=220)
    draw_text(ctx, "PSIM", 772, cy, 76, FONT_TITLE, True, (0.85, 0.88, 0.98), a, max_w=200)
    draw_text(ctx, "0 – 0", 540, cy - 2, 108, FONT_NUM, True, YELLOW, a)
    draw_text(ctx, "YOGYAKARTA", 772, cy + 50, 26, FONT_BODY, True, MUTED, a, max_w=210)

def ov_gbla(ctx, a, tb):
    x, y, w, h = 210, 500, 660, 78
    fill_rrect(ctx, x, y, w, h, 39, (0.03, 0.05, 0.13), 0.94 * a)
    stroke_rrect(ctx, x, y, w, h, 39, YELLOW, 0.95 * a, 4)
    draw_text(ctx, "DI GBLA", x + 120, y + h/2, 44, FONT_TITLE, True, YELLOW, a, max_w=190)
    line(ctx, x + 222, y + 16, x + 222, y + h - 16, YELLOW, 3, a * 0.6)
    draw_text(ctx, "GELORA BANDUNG LAUTAN API", x + 236, y + h/2, 30, FONT_BODY, True, INK, a, align="left", max_w=400)

def ov_b2_row(ctx, a, tb, y, pekan, line1, extra=""):
    x, w, h = 80, 920, 106
    ui.card(ctx, x, y, w, h, 30, (0.045, 0.070, 0.165), alpha=a, border=(0.35, 0.42, 0.66), border_a=0.8)
    ui.pill(ctx, x + 26, y + 24, 190, 58, pekan, 30, fg=INK, bg=(0.10, 0.16, 0.36, 1), border=BLUE_L, alpha=a)
    draw_text(ctx, line1, x + 240, y + h/2 + 1, 56, FONT_TITLE, True, INK, a, align="left", max_w=505)
    draw_text(ctx, extra, x + w - 28, y + h/2 + 1, 28, FONT_BODY, True, MUTED, a, align="right")

def ov_b2_stat(ctx, a, tb, tb_gol, gol_on):
    x, y, w, h = 80, 452, 920, 232
    ui.card(ctx, x, y, w, h, 36, (0.045, 0.070, 0.165), alpha=a, border=YELLOW, border_a=0.85, accent=YELLOW, accent_h=10)
    # kiri: 2 LAGA
    draw_text(ctx, "2", 250, y + 112, 170, FONT_NUM, True, INK, a)
    draw_text(ctx, "LAGA", 250, y + 208, 40, FONT_BODY, True, MUTED, a)
    line(ctx, 516, y + 44, 516, y + h - 44, (0.35, 0.42, 0.66), 3, a * 0.8)
    # kanan: 0 GOL (muncul saat kata "gol")
    if gol_on > 0.01:
        ga = a * gol_on
        sc = 0.7 + 0.3 * back_out(gol_on)
        ctx.save(); ctx.translate(700, y + 112); ctx.scale(sc, sc); ctx.translate(-700, -(y + 112))
        draw_text(ctx, "0", 700, y + 112, 170, FONT_NUM, True, YELLOW, ga)
        ctx.restore()
        draw_text(ctx, "GOL", 700, y + 208, 40, FONT_BODY, True, YELLOW, ga)
    else:
        draw_text(ctx, "GOL", 700, y + 208, 40, FONT_BODY, True, MUTED, a * 0.45)

def ov_goal_card(ctx, a, tb, age):
    """Kartu 'tembakan meleset': bola nendang, mentok tiang, bablas keluar."""
    x, y, w, h = 150, 196, 780, 380
    ui.card(ctx, x, y, w, h, 36, (0.042, 0.066, 0.160), alpha=a, border=(0.55, 0.62, 0.85), border_a=0.85, accent=(0.35, 0.42, 0.66), accent_h=10)
    # gawang
    gx0, gx1, gtop, gbot = x + 150, x + w - 150, y + 70, y + h - 46
    ctx.save(); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, (0.86, 0.90, 0.98), a * 0.95)
    ctx.move_to(gx0, gbot); ctx.line_to(gx0, gtop); ctx.line_to(gx1, gtop); ctx.line_to(gx1, gbot); ctx.stroke()
    # jaring
    ctx.set_line_width(2.2); set_col(ctx, (0.55, 0.62, 0.82), a * 0.55)
    for i in range(1, 12):
        fx = gx0 + (gx1 - gx0) * i / 12
        ctx.move_to(fx, gtop); ctx.line_to(fx - 16, gbot); ctx.stroke()
    for j in range(1, 6):
        fy = gtop + (gbot - gtop) * j / 6
        ctx.move_to(gx0, fy); ctx.line_to(gx1, fy); ctx.stroke()
    ctx.restore()
    # lintasan bola: dari kiri-bawah, memantul di tiang kanan (gx1, gtop+...), lalu keluar kanan-atas
    px_s, py_s = gx0 - 70, gbot - 26
    hit = (gx1 - 4, gtop + (gbot - gtop) * 0.58)
    # fase 1 (0..0.62): menuju tiang; fase 2 (0.62..1.0): memantul ke kanan atas
    if age <= 0.62:
        u = ease_in(clamp(age / 0.62)) if age < 0.5 else clamp(age / 0.62)
        u = smooth(clamp(age / 0.62))
        bx = lerp(px_s, hit[0], u); by = lerp(py_s, hit[1], u)
    else:
        u = ease_out(clamp((age - 0.62) / 0.38))
        bx = lerp(hit[0], gx1 + 130, u); by = lerp(hit[1], y + 30, u)
    # ekor kecepatan
    for k in range(1, 4):
        tbk = max(0.0, age - 0.035 * k)
        if tbk <= age:
            pass
    r = 26
    if age > 0.55:
        if age < 0.66:
            flash = 1 - (age - 0.55) / 0.11
            ring(ctx, hit[0], hit[1], 34 + 26 * (1 - flash), YELLOW, a * clamp(flash) * 0.9, 5)
            for i in range(6):
                ang = i * math.pi / 3 + 0.3
                line(ctx, hit[0] + 28 * math.cos(ang), hit[1] + 28 * math.sin(ang),
                     hit[0] + (46 + 18 * (1 - flash)) * math.cos(ang), hit[1] + (46 + 18 * (1 - flash)) * math.sin(ang), INK, 5, a * clamp(flash))
    draw_ball(ctx, bx, by, r, age * 9.0, a)
    # stempel MELESET
    st = clamp((age - 0.70) / 0.18)
    if st > 0:
        ctx.save(); ctx.translate(x + w - 250, y + h - 96); ctx.rotate(-0.16)
        sc = 1.5 - 0.5 * ease_out(st)
        ctx.scale(sc, sc)
        set_font(ctx, FONT_TITLE, 84, True)
        ww = ctx.text_extents("MELESET!")[4]
        stroke_rrect(ctx, -ww / 2 - 22, -44, ww + 44, 88, 16, (1.0, 0.42, 0.36), a * st, 7)
        draw_text(ctx, "MELESET!", 0, 0, 84, FONT_TITLE, True, (1.0, 0.50, 0.42), a * st)
        ctx.restore()

def ov_coach(ctx, a, tb, hilite):
    x, y, w, h = 110, 192, 860, 372
    ui.card(ctx, x, y, w, h, 36, (0.042, 0.066, 0.160), alpha=a, border=ORANGE_L, border_a=0.85, accent=ORANGE, accent_h=10)
    # badge coach
    ui.pill(ctx, x + 46, y + 36, 330, 62, "COACH TOLIC", 38, fg=(0.05, 0.06, 0.12), bg=(ORANGE[0], ORANGE[1], ORANGE[2], 1.0), alpha=a)
    # kutipan
    draw_text(ctx, "\u201C", x + 70, y + 178, 150, FONT_NUM, True, ORANGE_L, a * 0.9)
    draw_text(ctx, "\u201D", x + w - 74, y + 236, 150, FONT_NUM, True, ORANGE_L, a * 0.9)
    col = mixc(INK, YELLOW, hilite)
    draw_text(ctx, "penyelesaian akhir", 540, y + 190, 104, FONT_TITLE, True, col, a, max_w=650)
    draw_text(ctx, "SOROTAN PELATIH PERSIB", 540, y + 300, 30, FONT_BODY, True, MUTED, a, max_w=600)

def ov_calendar(ctx, a, tb, t_borneo):
    x, y, w, h = 250, 188, 580, 486
    # bayangan + kertas
    fill_rrect(ctx, x + 8, y + 14, w, h, 34, (0, 0, 0), 0.35 * a)
    fill_rrect(ctx, x, y, w, h, 34, (0.96, 0.95, 0.90), 0.97 * a)
    # header merah
    ctx.save(); rrect(ctx, x, y, w, h, 34); ctx.clip()
    fill_rrect(ctx, x, y, w, 112, 0, (0.86, 0.17, 0.22), a)
    fill_rrect(ctx, x, y + 108, w, 6, 0, (0.62, 0.10, 0.16), a)
    ctx.restore()
    draw_text(ctx, "JANUARI", 540, y + 60, 70, FONT_TITLE, True, (1.0, 0.97, 0.93), a)
    # lubang ring kalender
    for rx in (x + 44, x + w - 44):
        circle(ctx, rx, y + 34, 13, (0.10, 0.12, 0.20), a); circle(ctx, rx, y + 34, 7, (0.55, 0.58, 0.68), a)
    draw_text(ctx, "14", 540, y + 250, 236, FONT_NUM, True, (0.08, 0.10, 0.20), a)
    # baris "lawan BORNEO" muncul saat kata Borneo
    if t_borneo > 0.01:
        ba = a * t_borneo
        sc = 0.72 + 0.28 * back_out(t_borneo)
        ctx.save(); ctx.translate(540, y + 404); ctx.scale(sc, sc); ctx.translate(-540, -(y + 404))
        fill_rrect(ctx, 330, y + 368, 420, 74, 37, (0.09, 0.12, 0.24), 0.97 * ba)
        stroke_rrect(ctx, 330, y + 368, 420, 74, 37, YELLOW, 0.95 * ba, 4)
        draw_text(ctx, "LAWAN BORNEO", 540, y + 405, 50, FONT_TITLE, True, YELLOW, ba)
        ctx.restore()

def ov_three_poin(ctx, a, tb):
    cx, cy = 540, 352
    # glow
    rg = cairo.RadialGradient(cx, cy, 40, cx, cy, 330)
    rg.add_color_stop_rgba(0.0, 1.0, 0.80, 0.30, 0.30 * a); rg.add_color_stop_rgba(1.0, 1.0, 0.80, 0.30, 0.0)
    ctx.new_sub_path(); ctx.arc(cx, cy, 330, 0, 2 * math.pi); ctx.set_source(rg); ctx.fill()
    # tiga titik emas
    for i, dx in enumerate((-250, -186, -122)):
        ph = 0.5 + 0.5 * math.sin(tb * 6 - i * 0.9)
        circle(ctx, cx + dx, cy + 96, 18 + 4 * ph, YELLOW, a)
    draw_text(ctx, "3", cx - 88, cy - 6, 280, FONT_NUM, True, YELLOW, a, stroke=OUTLINE, stroke_w=22)
    draw_text(ctx, "POIN", cx + 150, cy + 40, 122, FONT_TITLE, True, INK, a, stroke=OUTLINE, stroke_w=16)
    draw_text(ctx, "WAJIB", cx - 88, cy - 152, 70, FONT_TITLE, True, (0.85, 0.90, 1.0), a, stroke=OUTLINE, stroke_w=12)

def ov_house(ctx, a, tb, t_arrow, t_tv):
    x, y, w, h = 120, 188, 840, 420
    ui.card(ctx, x, y, w, h, 36, (0.042, 0.066, 0.160), alpha=a, border=YELLOW, border_a=0.8, accent=YELLOW, accent_h=10)
    hy = y + 236
    # rumah Samsul (orange) kiri
    icon_house(ctx, x + 160, hy, 132, ORANGE_L, a)
    draw_text(ctx, "AKU", x + 160, hy + 40, 32, FONT_BODY, True, ORANGE_L, a)
    # rumah Bagus (biru) kanan
    icon_house(ctx, x + w - 160, hy, 132, BLUE_L, a)
    draw_text(ctx, "RUMAH LU", x + w - 160, hy + 40, 32, FONT_BODY, True, BLUE_L, a)
    # panah 1 -> 2
    if t_arrow > 0.01:
        aa = a * t_arrow
        ax0, ax1 = x + 268, x + 404
        ax1 = lerp(ax0 + 6, ax1, ease_io(clamp((tb - 2.84) / 0.4)))
        ctx.save(); ctx.set_line_width(12); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, INK, aa)
        ctx.move_to(ax0, hy - 40); ctx.line_to(ax1, hy - 40); ctx.stroke()
        ctx.new_sub_path(); ctx.move_to(ax1 + 26, hy - 40); ctx.line_to(ax1 - 4, hy - 64); ctx.line_to(ax1 - 4, hy - 16); ctx.close_path()
        ctx.fill(); ctx.restore()
        # jejak langkah kecil
        for k in range(2):
            u = (tb * 1.6 + k * 0.5) % 1.0
            circle(ctx, lerp(x + 290, x + 390, u), hy - 86 - 8 * math.sin(u * math.pi), 8, YELLOW, aa * math.sin(u * math.pi))
    # pill NONTON BARENG + TV
    if t_tv > 0.01:
        ta = a * t_tv
        sc = 0.75 + 0.25 * back_out(t_tv)
        ctx.save(); ctx.translate(540, y + h - 84); ctx.scale(sc, sc); ctx.translate(-540, -(y + h - 84))
        fill_rrect(ctx, 300, y + h - 128, 480, 88, 44, (0.03, 0.05, 0.13), 0.97 * ta)
        stroke_rrect(ctx, 300, y + h - 128, 480, 88, 44, YELLOW, 0.95 * ta, 4)
        icon_tv(ctx, 352, y + h - 84, 56, 42, YELLOW, ta)
        draw_text(ctx, "NONTON BARENG", 562, y + h - 84, 48, FONT_TITLE, True, YELLOW, ta, max_w=330)
        ctx.restore()

def ov_maung_big(ctx, a, tb, open_amt, x=540, y=430, s=1.0, rot=0.0, t=0.0):
    draw_maung(ctx, x, y, s, open_amt=open_amt, t=t, alpha=a, rot=rot)

# ================================================================ world helpers
def steam_puffs(ctx, x, y, tb, t0, t1, color=(1.0, 0.62, 0.45)):
    for i in range(4):
        u = ((tb - t0) / 0.85) - i * 0.23
        if 0.0 < u < 1.0:
            r = 11 + 20 * u
            px = x + (i - 1.5) * 26 + 22 * math.sin(u * 6.5 + i)
            py = y - 64 * u
            circle(ctx, px, py, r, color, 0.60 * (1 - u))

def aim_lines(ctx, x, y, r0, r1, n, a, color=INK, lw=6):
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        ang = -math.pi / 2 + (i - (n - 1) / 2) * (math.pi * 0.9 / max(1, n - 1))
        line(ctx, x + r0 * math.cos(ang), y + r0 * math.sin(ang), x + r1 * math.cos(ang), y + r1 * math.sin(ang), color, lw, a)
    ctx.restore()

def draw_pair(ctx, gt, bpose, spose, bx=GXB, sx=GXS, by=0.0, sy=0.0, ba=1.0, sa=1.0):
    draw_stickman(ctx, "bagus", bx, GY + by, CS, bpose, dirn=1, t=gt, alpha=ba)
    draw_stickman(ctx, "samsul", sx, GY + sy, CS, spose, dirn=-1, t=gt, alpha=sa)

# ================================================================ BEAT b1
def scene_b1(sg, ctx, tb, gt):
    tP = wt(sg, 2); tK = wt(sg, 3); tA = wt(sg, 4)[0]
    tU = wt(sg, 7); tQ = wt(sg, 8)
    D = sg["end"] - sg["start"]

    cam_begin(ctx, 1.06 + 0.008 * math.sin(gt * 0.8), 540 + 9 * math.sin(gt * 0.5), 948 + 5 * math.sin(gt * 0.37))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- Bagus (bicara)
    hR = KV(tb, [(0.00, (50, -158)), (0.45, (104, -262)), (1.15, (112, -250)), (tP[0] - 0.1, (92, -232)), (tP[0] + 0.14, (62, -336)),
                 (tK[1] + 0.15, (100, -246)), (3.15, (72, -196)), (tA + 0.05, (38, -245)), (tU[0] - 0.08, (55, -286)),
                 (tU[1] + 0.2, (104, -290)), (tQ[0] - 0.12, (92, -238)), (tQ[0] + 0.2, (118, -206)), (D - 0.6, (52, -158))], ease_io)
    w1 = popw(tb, 0.40, 1.55)
    hR = (hR[0] + 12 * w1 * math.sin(tb * 2 * math.pi * 4.5), hR[1] - 6 * w1 * math.sin(tb * 2 * math.pi * 9))
    w2 = popw(tb, tU[0] - 0.05, tU[1] + 0.14)
    if w2 > 0.01:
        ang = (tb - tU[0]) * 2 * math.pi * 2.2
        hR = (hR[0] + 44 * w2 * math.cos(ang), hR[1] + 34 * w2 * math.sin(ang))
    hL = KV(tb, [(0.0, (-48, -156)), (tP[0] + 0.1, (-70, -300)), (tK[1] + 0.3, (-52, -170)), (tQ[0], (-74, -196)), (tQ[0] + 0.4, (-70, -210)), (6.6, (-48, -156))], ease_io)
    pose_b = P(handR=hR, handL=hL, elbowR="down", elbowL="down",
               lean=K(tb, [(0.0, 0.0), (0.45, 5.0), (tP[0], 7.0), (tK[1], 5.0), (3.2, 2.0), (tA, 3.0), (tU[1], 6.0), (tQ[1], 3.0), (D, 1.0)]),
               head=K(tb, [(0.0, 0.0), (tP[0], -4.0), (tK[1], 5.0), (3.2, 2.0), (tU[1] + 0.2, 8.0), (tQ[0], 10.0), (tQ[1], 4.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tQ[1] + 0.25, "sad")]),
               mouth=talk(sg, tb), dy=3 * math.sin(tb * 1.7))

    # ---- Samsul (dengerin)
    hRs = KV(tb, [(0.0, (36, -172)), (1.2, (28, -238)), (2.4, (28, -236)), (tU[0], (74, -206)), (tU[1] + 0.3, (50, -200)),
                  (tQ[0], (70, -226)), (6.3, (44, -170)), (D, (40, -160))], ease_io)
    pose_s = P(handR=hRs, handL=(-50, -160), elbowR="down",
               lean=K(tb, [(0.0, -2.0), (tP[0], 1.0), (tK[1], 4.0), (tU[0], 7.0), (tQ[1], 5.0), (D, 2.0)]),
               head=K(tb, [(0.0, 0.0), (tK[0], 3.0), (tK[1], -2.0), (tU[0], 4.0), (tQ[1], 2.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "deadpan"), (tU[0], "neutral")]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2))

    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    pop_in(ctx, tb, tU[0] - 0.08, 6.75, (540, 291), ov_replay)
    pop_in(ctx, tb, tQ[0] - 0.05, 7.0, (452, 792), ov_qmark)
    ui.draw_ticker(ctx, "PEKAN 17 • PERSIB 0-0 PSIM • 27 DES 2026", YELLOW, 1.0)

# ================================================================ BEAT s1
def scene_s1(sg, ctx, tb, gt):
    tL = wt(sg, 0)[0]; tD = wt(sg, 1)
    tN0 = wt(sg, 2)[0]; tN1 = wt(sg, 3)[1]
    tP = wt(sg, 4)[0]; tM = wt(sg, 5)[0]; tG = wt(sg, 7)[0]; tGl = wt(sg, 10)[1]
    tC = wt(sg, 11)[0]; tPu = wt(sg, 12)[0]; tKe = wt(sg, 15)[0]; tKe1 = wt(sg, 15)[1]
    D = sg["end"] - sg["start"]

    cam_begin(ctx, 1.16 + 0.008 * math.sin(gt * 0.8), 585 + 8 * math.sin(gt * 0.5), 930 + 5 * math.sin(gt * 0.41))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- Samsul (bicara)
    hR = KV(tb, [(0.0, (46, -158)), (tL, (96, -230)), (tD[1] + 0.1, (108, -240)), (tN0, (112, -256)), (tN0 + 0.35, (84, -290)),
                 (tN1, (100, -250)), (tP, (112, -262)), (tM, (118, -230)), (tG + 0.05, (108, -248)), (tGl + 0.05, (108, -246)),
                 (tC, (56, -150)), (tPu, (36, -128)), (tKe - 0.05, (58, -192)), (tKe + 0.15, (92, -262)), (tKe1 + 0.2, (70, -210)),
                 (6.9, (64, -180)), (D, (58, -150))], ease_io)
    wv = popw(tb, tL, tD[1] + 0.15)
    hR = (hR[0] + 10 * wv * math.sin(tb * 2 * math.pi * 4.0), hR[1])
    if tN0 <= tb <= tN1:
        hR = (hR[0] + 16 * math.sin((tb - tN0) * 9), hR[1])
    hL = KV(tb, [(0.0, (-48, -156)), (tP, (-66, -190)), (tG, (-96, -202)), (tGl, (-92, -198)), (tC, (-40, -130)),
                 (tKe, (-72, -184)), (tKe1 + 0.2, (-58, -160)), (6.9, (-52, -150)), (D, (-46, -150))], ease_io)
    pose_s = P(handR=hR, handL=hL, elbowR="down", elbowL="down",
               lean=K(tb, [(0.0, -3.0), (tL, 3.0), (tN0, 4.0), (tN1, 4.0), (tG, 4.0), (tGl, 2.0), (tC, -8.0), (tPu, -11.0), (tKe, 4.0), (tKe1, 2.0), (6.8, -6.0), (D, -4.0)]),
               crouch=K(tb, [(0.0, 0.0), (tC, 0.0), (tPu, 22.0), (tKe, 16.0), (tKe1 + 0.2, 20.0), (D, 16.0)]),
               head=K(tb, [(0.0, 0.0), (tN0, -5.0), (tN0 + 0.25, 5.0), (tN0 + 0.5, -4.0), (tN1, 0.0), (tG, -3.0), (tC, 4.0), (tPu, 10.0), (tKe, -6.0), (tKe1, 2.0), (6.8, -10.0), (D, -8.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tC, "sad"), (tKe, "angry"), (7.6, "sad")]),
               sweat=K(tb, [(0.0, 0.0), (tC, 0.0), (tPu, 0.35), (tKe, 0.6), (tKe1, 0.75), (D, 0.55)]),
               mouth=talk(sg, tb), dy=3 * math.sin(tb * 1.7))

    # ---- Bagus (dengerin, ikut geregetan)
    hRb = KV(tb, [(0.0, (48, -158)), (tL + 0.1, (54, -172)), (tN0 + 0.3, (86, -208)), (tN1 + 0.2, (60, -180)), (tC, (52, -170)),
                  (tPu, (44, -166)), (tKe, (86, -236)), (tKe1 + 0.2, (88, -230)), (7.0, (60, -190)), (D, (48, -156))], ease_io)
    pose_b = P(handR=hRb, handL=(-48, -156), elbowR="down",
               lean=K(tb, [(0.0, 0.0), (tN0, 2.0), (tC, -2.0), (tKe + 0.2, -4.0), (D, 0.0)]),
               head=K(tb, [(0.0, 0.0), (tN0, 1.0), (tN1, 3.0), (tC, -2.0), (tPu, 2.0), (tKe, -4.0), (D, -2.0)]),
               expr=pick(tb, [(0.0, "deadpan"), (tC + 0.1, "sad"), (tKe, "shock"), (7.2, "sad")]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2))

    draw_pair(ctx, gt, pose_b, pose_s)
    # uap kesel dari kepala Samsul
    if tKe <= tb <= tKe1 + 1.2:
        steam_puffs(ctx, 812, 918, tb, tKe, tKe1 + 1.2, color=(1.0, 0.60, 0.42))
    # bola melintas pelan di ekor adegan (komedi: sampai rumah, bola masih jalan)
    a_ball = clamp((tb - 6.75) / 0.35) * clamp((tb - 8.15) / 0.45)
    if a_ball > 0.02:
        u = clamp((tb - 6.75) / 1.85)
        bx = lerp(80, 1000, u)
        draw_ball(ctx, bx, 1326, 26, tb * 5.0, a_ball)
    cam_end(ctx)

    pop_in(ctx, tb, tN0 - 0.04, 4.85, (540, 341), ov_score_s1)
    pop_in(ctx, tb, 4.02, 5.25, (540, 539), ov_gbla)
    ui.draw_ticker(ctx, "GBLA • PERSIB 0-0 PSIM • PEKAN 17", YELLOW, 1.0)

# ================================================================ BEAT b2
def scene_b2(sg, ctx, tb, gt):
    tPk = wt(sg, 0)[0]; tBh = wt(sg, 3); tJg = wt(sg, 4)[0]; tN = wt(sg, 5); tKn = wt(sg, 6)
    tDu = wt(sg, 7)[0]; tLa = wt(sg, 8)[0]; tGo = wt(sg, 10); D = sg["end"] - sg["start"]

    cam_begin(ctx, 1.05 + 0.008 * math.sin(gt * 0.8), 540 + 9 * math.sin(gt * 0.5), 940 + 5 * math.sin(gt * 0.37))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- Bagus (bicara)
    hR = KV(tb, [(0.0, (50, -158)), (tPk, (92, -244)), (tBh[0], (100, -262)), (tJg, (96, -266)), (tN[0], (86, -290)), (tKn[0], (118, -226)),
                 (tKn[1] + 0.1, (98, -240)), (3.6, (58, -186)), (tDu, (66, -342)), (tLa, (74, -350)), (tGo[0], (98, -300)),
                 (tGo[1] + 0.1, (104, -286)), (6.3, (50, -166)), (D, (46, -158))], ease_io)
    if tN[0] <= tb <= tN[1]:
        ang = (tb - tN[0]) * 2 * math.pi * 1.7
        hR = (hR[0] + 26 * math.sin(ang), hR[1] + 26 * math.cos(ang) - 26)
    if tKn[0] <= tb <= tKn[1]:
        hR = (hR[0] + 10 * math.sin(tb * 2 * math.pi * 4.5), hR[1])
    hL = KV(tb, [(0.0, (-48, -156)), (tDu - 0.05, (-48, -156)), (tDu + 0.12, (-70, -220)), (tGo[0], (-78, -292)),
                 (tGo[1] + 0.12, (-70, -240)), (6.3, (-48, -156)), (D, (-48, -156))], ease_io)
    if tGo[0] <= tb <= tGo[1]:
        ang = (tb - tGo[0]) * 2 * math.pi * 1.7
        hL = (hL[0] + 24 * math.sin(ang), hL[1] + 24 * math.cos(ang) - 24)
    pose_b = P(handR=hR, handL=hL, elbowR="down", elbowL="down",
               lean=K(tb, [(0.0, 0.0), (tPk, 4.0), (tKn[0], 8.0), (tKn[1] + 0.1, 4.0), (tDu, 0.0), (tGo[0], 3.0), (tGo[1], 0.0), (D, -2.0)]),
               head=K(tb, [(0.0, 0.0), (tN[0], -4.0), (tKn[0], 7.0), (tKn[1], 2.0), (tDu, 0.0), (tGo[0], -5.0), (tGo[1], 2.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tGo[1] + 0.25, "sad")]),
               sweat=K(tb, [(0.0, 0.0), (tGo[1], 0.0), (tGo[1] + 0.3, 0.35), (D, 0.25)]),
               mouth=talk(sg, tb), dy=3 * math.sin(tb * 1.7))

    # ---- Samsul (dengerin -> facepalm)
    hRs = KV(tb, [(0.0, (44, -160)), (tBh[0], (32, -232)), (tJg, (32, -226)), (tKn[0], (30, -238)), (tKn[1] + 0.2, (60, -200)),
                  (tDu - 0.1, (58, -220)), (tDu + 0.22, (22, -296)), (tDu + 0.6, (22, -292)), (tGo[0], (24, -294)), (6.3, (40, -212)), (D, (42, -170))], ease_io)
    pose_s = P(handR=hRs, handL=(-48, -156), elbowR="down",
               lean=K(tb, [(0.0, -2.0), (tKn[0], 3.0), (tDu, 0.0), (tDu + 0.3, -6.0), (D, -4.0)]),
               crouch=K(tb, [(0.0, 0.0), (tDu, 0.0), (tDu + 0.3, 10.0), (D, 10.0)]),
               head=K(tb, [(0.0, 0.0), (tKn[0], 6.0), (tKn[1], -2.0), (tDu, -8.0), (D, -6.0)]),
               expr=pick(tb, [(0.0, "deadpan"), (tKn[0], "neutral"), (tDu + 0.25, "sad"), (D, "sad")]),
               sweat=K(tb, [(0.0, 0.0), (tDu + 0.2, 0.5), (D, 0.7)]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2))

    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    pop_in(ctx, tb, tBh[0] - 0.06, 8.15, (540, 249), lambda c, a, t: ov_b2_row(c, a, t, 196, "PEKAN 16", "BHAYANGKARA 0 – 0 PERSIB", "23 DES"))
    pop_in(ctx, tb, tN[0] - 0.06, 8.15, (540, 363), lambda c, a, t: ov_b2_row(c, a, t, 310, "PEKAN 17", "PERSIB 0 – 0 PSIM", "27 DES"))
    pop_in(ctx, tb, tDu - 0.05, 8.15, (540, 568), lambda c, a, t: ov_b2_stat(c, a, t, tGo[0], clamp((tb - tGo[0]) / 0.22)))
    ui.draw_ticker(ctx, "PEKAN 16 & 17 • PERSIB DUA KALI 0-0", YELLOW, 1.0)

# ================================================================ BEAT s2
def scene_s2(sg, ctx, tb, gt):
    tBo = wt(sg, 0)[0]; tTe = wt(sg, 2)[1]; tTa = wt(sg, 3)[0]; tMa = wt(sg, 7)[0]; tMa1 = wt(sg, 7)[1]
    tTo = wt(sg, 8)[0]; tSo = wt(sg, 10)[0]; tPe = wt(sg, 11)[0]; tAk = wt(sg, 12); tYa = wt(sg, 13)[0]
    tIy = wt(sg, 14)[0]; tCo = wt(sg, 15)[0]; tCo1 = wt(sg, 15)[1]
    D = sg["end"] - sg["start"]
    TKICK = 2.06

    cam_begin(ctx, 1.12 + 0.008 * math.sin(gt * 0.8), 520 + 8 * math.sin(gt * 0.5), 950 + 5 * math.sin(gt * 0.41))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- passing bola (sampai tendangan keras di TKICK)
    pT, T = 0.25, 0.46
    b_kick = 0.0; s_kick = 0.0
    if pT <= tb < TKICK:
        u = (tb - pT) / T; k = int(u); fr = u - k
        bx = lerp(372, 708, fr) if k % 2 == 0 else lerp(708, 372, fr)
        by = GY - 26 - 62 * math.sin(math.pi * fr)
        draw_ball(ctx, bx, by, 27, tb * 7.0)
        if k % 2 == 0: b_kick = popw(fr, 0.0, 0.32)
        else: s_kick = popw(fr, 0.0, 0.32)
    elif TKICK <= tb < TKICK + 0.9:
        # bola melambung liar ke kanan atas lalu hilang (diwakili kartu gawang)
        u = clamp((tb - TKICK) / 0.9)
        draw_ball(ctx, lerp(712, 1080, u), lerp(1310, 1150, u) - 120 * math.sin(u * math.pi), 27 * (1 - 0.4 * u), tb * 9.0, clamp(1 - u * 1.15))

    # ---- Samsul (bicara; tendang; shrug)
    hR = KV(tb, [(0.0, (46, -158)), (tBo, (100, -220)), (tTe, (96, -236)), (tTa, (78, -190)), (TKICK - 0.12, (64, -160)),
                 (TKICK + 0.25, (96, -230)), (tMa1, (92, -240)), (tTo, (106, -262)), (tSo, (100, -252)), (tPe, (108, -266)),
                 (tAk[0], (104, -260)), (tAk[1] + 0.12, (102, -250)), (tYa - 0.35, (60, -186)), (tYa + 0.08, (112, -246)),
                 (tIy + 0.2, (118, -244)), (tCo - 0.2, (86, -206)), (tCo + 0.25, (72, -256)), (tCo1 + 0.1, (70, -246)),
                 (8.4, (80, -240)), (9.35, (52, -170)), (D, (48, -158))], ease_io)
    if tBo - 0.1 <= tb <= tTe + 0.1:
        hR = (hR[0] + 12 * math.sin((tb - tBo) * 2 * math.pi * 2.6), hR[1] + 14 * math.cos((tb - tBo) * 2 * math.pi * 2.6) - 14)
    # gestur "petik / tanda kutip" saat penyelesaian akhir
    qg = popw(tb, tPe - 0.08, tAk[1] + 0.05)
    hR = (hR[0] + 8 * qg * math.sin(tb * 2 * math.pi * 2.4), hR[1])
    hL = KV(tb, [(0.0, (-48, -156)), (tBo, (-60, -190)), (tTa, (-52, -170)), (TKICK, (-70, -180)), (TKICK + 0.3, (-80, -210)),
                 (tTo, (-56, -180)), (tPe - 0.12, (-88, -236)), (tAk[1], (-90, -238)), (tYa - 0.3, (-60, -184)),
                 (tYa + 0.08, (-112, -244)), (tCo + 0.25, (-76, -252)), (8.4, (-80, -238)), (9.35, (-50, -166)), (D, (-48, -156))], ease_io)
    hL = (hL[0] + 8 * qg * math.sin(tb * 2 * math.pi * 2.4 + 1.0), hL[1])
    shruggy = clamp((tb - (tYa - 0.1)) / 0.3) * clamp((9.3 - tb) / 0.4)
    footR_s = (30 + 56 * s_kick, -26 * s_kick)
    if TKICK - 0.04 <= tb <= TKICK + 0.34:
        kk = popw(tb, TKICK - 0.04, TKICK + 0.34)
        footR_s = (30 + 92 * kk, -46 * kk)
    pose_s = P(handR=hR, handL=hL, elbowR="out" if shruggy > 0.3 else "down", elbowL="out" if shruggy > 0.3 else "down",
               footR=footR_s, footL=(-30, 0),
               lean=K(tb, [(0.0, 2.0), (tBo, 4.0), (tTa, 0.0), (TKICK - 0.12, -6.0), (TKICK + 0.15, 6.0), (tMa1, 2.0), (tPe, 4.0),
                           (tAk[0], 3.0), (tYa, 0.0), (tIy, -4.0), (tCo + 0.2, -2.0), (8.6, 1.0), (D, 2.0)]),
               crouch=K(tb, [(0.0, 0.0), (TKICK, 0.0), (TKICK + 0.14, 8.0), (TKICK + 0.5, 0.0), (tYa, 4.0), (D, 3.0)]) + 6 * shruggy,
               head=K(tb, [(0.0, 0.0), (tTa, 0.0), (TKICK, 6.0), (TKICK + 0.4, 1.0), (tPe, -4.0), (tAk[0], 3.0), (tYa, 0.0), (tIy, 8.0), (tCo1, 6.0), (D, 4.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tYa - 0.05, "deadpan"), (D, "deadpan")]),
               mouth=talk(sg, tb), dy=3 * math.sin(tb * 1.7))

    # ---- Bagus (pasangan passing; dengerin; nahan ketawa)
    hRb = KV(tb, [(0.0, (48, -158)), (tTa + 0.1, (56, -176)), (TKICK, (72, -206)), (TKICK + 0.4, (56, -176)), (tTo, (52, -170)),
                  (tTo + 0.2, (40, -210)), (tPe, (52, -176)), (tYa, (56, -180)), (tIy, (42, -262)), (tCo1 + 0.2, (42, -260)),
                  (8.6, (46, -210)), (9.4, (48, -160)), (D, (48, -158))], ease_io)
    if shruggy > 0.2:
        hRb = (hRb[0] + 4 * math.sin(tb * 2 * math.pi * 3.0), hRb[1])
    footR_b = (30 + 56 * b_kick, -26 * b_kick)
    pose_b = P(handR=hRb, handL=(-48, -156), elbowR="out" if tb >= tIy else "down", footR=footR_b,
               lean=K(tb, [(0.0, 2.0), (1.0, 0.0), (2.0, 2.0), (tTo, 0.0), (tYa, 1.0), (tIy, 3.0), (D, 2.0)]),
               head=K(tb, [(0.0, 0.0), (tTo, 4.0), (tPe, -2.0), (tIy, 3.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tTo, "neutral"), (tIy, "happy"), (D, "happy")]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2))

    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    pop_in(ctx, tb, 2.00, 3.52, (540, 386), lambda c, a, t: ov_goal_card(c, a, t, clamp((tb - TKICK) / 1.35)))
    pop_in(ctx, tb, 3.60, 6.32, (540, 378), lambda c, a, t: ov_coach(c, a, t,
            min(clamp((tb - tPe) / 0.30), clamp((tAk[1] + 0.15 - tb) / 0.30), clamp((tb - 3.6) / 0.15), clamp((6.32 - tb) / 0.2))))
    ui.draw_ticker(ctx, "COACH TOLIC • PENYELESAIAN AKHIR", YELLOW, 1.0)

# ================================================================ BEAT b3
def scene_b3(sg, ctx, tb, gt):
    tTg = wt(sg, 0)[0]; tEm = wt(sg, 1)[0]; tBe = wt(sg, 1)[1]; t1E = wt(sg, 2)[1]; tLw = wt(sg, 3)[0]
    tBo = wt(sg, 4); tKl = wt(sg, 5)[0]; tNg = wt(sg, 6)[0]; tMn = wt(sg, 7); tKt = wt(sg, 8)[0]
    tDg = wt(sg, 9); tLn = wt(sg, 11); D = sg["end"] - sg["start"]

    cam_begin(ctx, 1.10 + 0.008 * math.sin(gt * 0.8), 560 + 8 * math.sin(gt * 0.5), 920 + 5 * math.sin(gt * 0.37))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- Bagus (bicara; kaget waktu "digigit")
    hR = KV(tb, [(0.0, (50, -158)), (tTg, (98, -310)), (tTg + 0.5, (104, -322)), (t1E, (60, -280)), (tBo[0], (96, -262)), (tLw, (110, -250)),
                 (tKl, (68, -190)), (tMn[0], (96, -214)), (tMn[1], (70, -180)), (tDg[0] - 0.08, (112, -304)), (tDg[0] + 0.5, (96, -290)),
                 (4.6, (58, -200)), (5.6, (40, -205)), (6.4, (52, -175)), (D, (46, -160))], ease_io)
    hL = KV(tb, [(0.0, (-48, -156)), (tBo[0], (-86, -210)), (tKl, (-52, -168)), (tDg[0] - 0.08, (-98, -304)), (4.6, (-52, -180)), (D, (-48, -156))], ease_io)
    hop = K(tb, [(0.0, 0.0), (tDg[0] - 0.14, 0.0), (tDg[0] + 0.03, -18.0), (tDg[0] + 0.3, 0.0), (D, 0.0)])
    pose_b = P(handR=hR, handL=hL, elbowR="down", elbowL="down", dy=hop + 3 * math.sin(tb * 1.7),
               lean=K(tb, [(0.0, 0.0), (tTg, 4.0), (tBo[0], 3.0), (tKl, 2.0), (tMn[0], 5.0), (tDg[0] - 0.08, -12.0), (tDg[0] + 0.5, -6.0), (4.8, 1.0), (D, 2.0)]),
               crouch=K(tb, [(0.0, 0.0), (tDg[0] - 0.05, 0.0), (tDg[0] + 0.1, 6.0), (tDg[0] + 0.5, 0.0), (D, 0.0)]),
               head=K(tb, [(0.0, 0.0), (tTg, -4.0), (tBo[0], 3.0), (tDg[0], -10.0), (tDg[0] + 0.5, -4.0), (4.8, 2.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tDg[0] - 0.05, "shock"), (4.6, "neutral"), (5.6, "happy")]),
               sweat=K(tb, [(0.0, 0.0), (tDg[0], 0.0), (tDg[0] + 0.15, 0.8), (4.6, 0.5), (5.4, 0.0), (D, 0.0)]),
               mouth=talk(sg, tb))

    # ---- Samsul (nunjuk + ketawa pas "digigit")
    hRs = KV(tb, [(0.0, (44, -160)), (tTg, (36, -190)), (tBo[0], (34, -196)), (tDg[0], (110, -244)), (tDg[0] + 0.6, (100, -244)),
                  (5.2, (70, -200)), (D, (50, -160))], ease_io)
    if tDg[0] <= tb <= tDg[1] + 0.3:
        hRs = (hRs[0] + 8 * math.sin(tb * 2 * math.pi * 4.5), hRs[1])
    pose_s = P(handR=hRs, handL=(-48, -156),
               lean=K(tb, [(0.0, -2.0), (tBo[0], 0.0), (tDg[0], 4.0), (tDg[0] + 0.4, 6.0), (D, 2.0)]),
               head=K(tb, [(0.0, 0.0), (tBo[0], 3.0), (tDg[0], 6.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "deadpan"), (tBo[0], "neutral"), (tDg[0] + 0.15, "happy"), (D, "happy")]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2) + (4.0 * math.sin(tb * 9.0) * popw(tb, tDg[0] + 0.1, 5.3)))

    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    pop_in(ctx, tb, tTg - 0.08, 2.52, (540, 431), lambda c, a, t: ov_calendar(c, a, t, clamp((tb - tBo[0]) / 0.25)))

    def maung_b3(c, a, t):
        op = K(tb, [(2.55, 0.05), (2.75, 0.15), (tDg[0] - 0.04, 0.90), (tDg[0] + 0.16, 0.02), (tDg[0] + 0.32, 0.10),
                    (tDg[0] + 0.62, 0.62), (4.6, 0.22), (5.2, 0.38), (5.85, 0.05)])
        wobble = 0.06 * math.sin(tb * 5.0)
        ui.draw_maung(c, 540, 430, 1.0, open_amt=op, t=gt, alpha=a, rot=wobble)
        if tDg[0] + 0.12 <= tb <= tDg[0] + 0.45:
            aa = (1 - (tb - (tDg[0] + 0.12)) / 0.33) * a
            aim_lines(c, 540, 560, 130, 190, 5, aa, YELLOW, 8)
            aim_lines(c, 540, 300, 150, 190, 4, aa, YELLOW, 8)
    pop_in(ctx, tb, 2.55, 5.9, (540, 430), maung_b3)
    ui.draw_ticker(ctx, "14 JANUARI • PERSIB vs BORNEO", YELLOW, 1.0)

# ================================================================ BEAT s3
def scene_s3(sg, ctx, tb, gt):
    tWj = wt(sg, 0)[0]; tTg = wt(sg, 1)[0]; tPn = wt(sg, 2); tAk = wt(sg, 3); tKe = wt(sg, 4)[0]; tRm = wt(sg, 5)[0]; tLu = wt(sg, 6)[1]
    tKt = wt(sg, 7)[0]; tNt = wt(sg, 8)[0]; tBr = wt(sg, 9); tSm = wt(sg, 10)[0]; tMg = wt(sg, 11)[0]; tLp = wt(sg, 12); D = sg["end"] - sg["start"]

    cam_begin(ctx, 1.08 + 0.008 * math.sin(gt * 0.8), 545 + 8 * math.sin(gt * 0.5), 940 + 5 * math.sin(gt * 0.41))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    # ---- Samsul (bicara; tos semangat; shrug; berharap)
    hR = KV(tb, [(0.0, (48, -158)), (tWj - 0.05, (84, -322)), (tTg, (78, -338)), (tPn[0] + 0.1, (80, -330)), (1.55, (72, -260)),
                 (tAk[0], (34, -248)), (tKe, (40, -248)), (tRm, (96, -236)), (tKt, (104, -226)), (tNt, (98, -214)), (tBr[0], (96, -206)),
                 (tBr[1], (92, -236)), (tSm - 0.1, (50, -252)), (tLp[0], (44, -246)), (7.3, (46, -244)), (7.9, (86, -320)),
                 (8.4, (96, -300)), (D, (80, -250))], ease_io)
    pump = popw(tb, tWj - 0.05, tPn[1] + 0.25)
    hR = (hR[0], hR[1] - 10 * pump * abs(math.sin((tb - tWj) * 2 * math.pi * 2.2)))
    hL = KV(tb, [(0.0, (-48, -156)), (tWj, (-52, -190)), (tAk[0], (-56, -200)), (tKt, (-70, -200)), (tBr[0], (-92, -210)), (tBr[1], (-88, -224)),
                 (tSm, (-42, -250)), (7.3, (-44, -244)), (7.9, (-40, -190)), (D, (-46, -170))], ease_io)
    pose_s = P(handR=hR, handL=hL, elbowR="down", elbowL="down",
               lean=K(tb, [(0.0, 0.0), (tWj, 5.0), (tPn[0], 4.0), (tAk[0], 2.0), (tBr[0], 6.0), (tLp[0], 4.0), (7.3, 4.0), (7.9, 0.0), (D, 2.0)]),
               crouch=K(tb, [(0.0, 0.0), (tBr[0], 0.0), (tBr[0] + 0.2, 6.0), (tSm, 0.0), (D, 0.0)]),
               head=K(tb, [(0.0, 0.0), (tWj, -3.0), (tAk[0], 0.0), (tLu, 4.0), (tSm, 4.0), (tLp[0], -2.0), (7.9, 2.0), (D, 0.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tLp[1] + 0.2, "happy"), (D, "happy")]),
               mouth=talk(sg, tb), dy=3 * math.sin(tb * 1.7))

    # ---- Bagus (dengerin; angkat popcorn saat "nonton bareng"; berharap)
    pop_on = tb >= 3.55
    hRb = KV(tb, [(0.0, (50, -158)), (tWj, (52, -180)), (tTg, (58, -236)), (tPn[0] + 0.2, (52, -190)), (tBr[0] - 0.05, (50, -200)),
                  (tBr[0] + 0.2, (56, -216)), (tSm, (56, -200)), (tLp[0], (56, -204)), (7.8, (56, -206)), (7.95, (60, -300)), (8.5, (64, -288)), (D, (56, -220))], ease_io)
    if tBr[0] <= tb <= tBr[1] + 0.3:
        hRb = (hRb[0] + 6 * math.sin(tb * 2 * math.pi * 4.0), hRb[1] - 6 * abs(math.sin(tb * 2 * math.pi * 2.0)))
    hLb = KV(tb, [(0.0, (-48, -156)), (tWj, (-52, -186)), (tBr[0], (-70, -196)), (tSm, (-44, -250)), (7.3, (-44, -246)),
                  (7.9, (-40, -190)), (D, (-46, -170))], ease_io)
    pose_b = P(handR=hRb, handL=hLb, elbowR="down" if pop_on else "down", holdR="popcorn" if pop_on else None,
               lean=K(tb, [(0.0, 0.0), (tWj, 2.0), (tBr[0], 5.0), (tLp[0], 2.0), (D, 2.0)]),
               head=K(tb, [(0.0, 0.0), (tTg, 4.0), (tAk[0], -3.0), (tBr[0], 3.0), (tLp[0], 0.0), (D, 2.0)]),
               expr=pick(tb, [(0.0, "neutral"), (tBr[0] + 0.2, "happy"), (D, "happy")]),
               mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2) - 5 * popw(tb, tBr[0], tBr[1] + 0.3) * abs(math.sin(tb * 6.0)))

    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    pop_in(ctx, tb, tWj - 0.10, 2.50, (540, 330), ov_three_poin)
    pop_in(ctx, tb, tAk[0] - 0.08, 5.62, (540, 398), lambda c, a, t: ov_house(c, a, t, clamp((tb - 2.84) / 0.4), clamp((tb - tKt) / 0.28)))

    def maung_s3(c, a, t):
        op = K(tb, [(5.5, 0.0), (5.75, 0.35), (tMg, 0.62), (tLp[0], 0.86), (tLp[1] - 0.1, 0.80), (7.25, 0.35), (7.65, 0.06), (8.3, 0.10)])
        ui.draw_maung(c, 540, 430, 1.02, open_amt=op, t=gt, alpha=a, rot=0.04 * math.sin(tb * 3.0))
        # iler (drool) pas lapar
        if tLp[0] <= tb <= 7.6:
            u = clamp((tb - tLp[0]) / 0.9)
            dy_ = 60 + 70 * u
            circle(c, 548, 430 + 70 + dy_, 9 + 4 * u, (0.72, 0.86, 1.0), a * (1 - u) * 0.9)
    pop_in(ctx, tb, 5.5, 8.6, (540, 430), maung_s3)
    ui.draw_ticker(ctx, "WAJIB TIGA POIN • NONTON BARENG", YELLOW, 1.0)

# ================================================================ INTRO
def scene_intro(sg, ctx, tb, gt):
    cam_begin(ctx, 1.06 + 0.006 * math.sin(gt * 0.7), 540 + 8 * math.sin(gt * 0.5), 960)
    ui.draw_stadium_bg(ctx, gt, flood=0.55 + 0.45 * clamp(tb / 0.7))

    rise_b = back_out(clamp((tb - 1.05) / 0.52))
    rise_s = back_out(clamp((tb - 1.22) / 0.52))
    dyb = (1 - rise_b) * 430.0
    dys = (1 - rise_s) * 430.0
    ba = clamp((tb - 1.02) / 0.18); sa = clamp((tb - 1.19) / 0.18)

    hRw = (98 + 14 * math.sin(tb * 2 * math.pi * 3.2), -300 + 6 * math.sin(tb * 2 * math.pi * 6.4))
    pose_b = P(handR=hRw, handL=(-56, -170), elbowR="up",
               expr="happy", mouth=0.0, dy=3 * math.sin(tb * 1.7))
    pose_s = P(handR=(hRw[0] - 6, hRw[1]), handL=(-54, -168), elbowR="up", head=4.0,
               expr="happy", mouth=0.0, dy=3 * math.sin(tb * 1.7 + 1.2))
    draw_pair(ctx, gt, pose_b, pose_s, by=dyb, sy=dys, ba=ba, sa=sa)

    # bola pelan melintas di rumput
    a_ball = clamp((tb - 2.3) / 0.35) * clamp((3.95 - tb) / 0.25)
    if a_ball > 0.02:
        u = clamp((tb - 2.3) / 1.65)
        bx = lerp(90, 990, u)
        by2 = GY - 26 - 90 * abs(math.sin(u * math.pi * 2.0))
        draw_ball(ctx, bx, by2, 28, tb * 6.0, a_ball)
    cam_end(ctx)

    # ---- judul & teks
    def pops(s, x, y, size, fam, col, t0, align="center", stroke=None, sw=0, max_w=None, shadow=None):
        if tb <= t0:
            return
        sc = back_out(clamp((tb - t0) / 0.34))
        al = clamp((tb - t0) / 0.16)
        ctx.save(); ctx.translate(x, y); ctx.scale(0.72 + 0.28 * sc, 0.72 + 0.28 * sc); ctx.translate(-x, -y)
        draw_text(ctx, s, x, y, size, fam, True, col, al, align=align, stroke=stroke, stroke_w=sw, max_w=max_w, shadow=shadow)
        ctx.restore()

    if tb > 0.18:
        a = ease_out(clamp((tb - 0.18) / 0.22))
        ui.pill(ctx, 540 - 250, 178, 500, 58, "EPISODE 01 • BINCANG BOLA", 26, fg=YELLOW, bg=(0.02, 0.03, 0.08, 0.9), border=YELLOW, alpha=a)

    pops("PERSIB TALK", 540, 340, 196, FONT_TITLE, INK, 0.34, stroke=OUTLINE, sw=18, max_w=980, shadow=(0.0, 0.01, 0.05, 1.0))
    # garis emas di bawah judul
    if tb > 0.62:
        gw = 760 * ease_out(clamp((tb - 0.62) / 0.4))
        fill_rrect(ctx, 540 - gw/2, 446, gw, 10, 5, YELLOW, 0.95)

    if tb > 0.78:
        a = ease_out(clamp((tb - 0.78) / 0.3))
        draw_text(ctx, "Bagus & Samsul bahas Maung Bandung", 540, 500, 40, FONT_BODY, True, (0.86, 0.90, 1.0), a, max_w=900)

    # headline "0–0 LAGI?" — stamp
    if tb > 1.60:
        u = clamp((tb - 1.60) / 0.28)
        sc = 2.3 - 1.3 * ease_out(u)
        al = clamp((tb - 1.60) / 0.10)
        ctx.save(); ctx.translate(540, 648); ctx.scale(sc, sc); ctx.rotate(-0.035); ctx.translate(-540, -648)
        draw_text(ctx, "0–0 LAGI?", 540, 648, 172, FONT_NUM, True, YELLOW, al, stroke=OUTLINE, stroke_w=26, max_w=1000, shadow=(0.0, 0.01, 0.05, 1.0))
        ctx.restore()

    if tb > 2.08:
        a = ease_out(clamp((tb - 2.08) / 0.28))
        sc = 0.8 + 0.2 * back_out(clamp((tb - 2.08) / 0.28))
        ctx.save(); ctx.translate(540, 812); ctx.scale(sc, sc); ctx.translate(-540, -812)
        ui.pill(ctx, 540 - 290, 776, 580, 72, "DUA LAGA TANPA GOL", 40, fg=INK, bg=(0.03, 0.05, 0.13, 0.94), border=BLUE_L, alpha=a)
        ctx.restore()

    ui.draw_ticker(ctx, "EPISODE 1 • BAGUS & SAMSUL • PERSIB TALK", YELLOW, clamp((tb - 2.2) / 0.3))

# ================================================================ OUTRO
def scene_outro(sg, ctx, tb, gt):
    cam_begin(ctx, 1.06 + 0.008 * math.sin(gt * 0.8), 540 + 8 * math.sin(gt * 0.5), 948 + 5 * math.sin(gt * 0.37))
    ui.draw_stadium_bg(ctx, gt, flood=1.0)

    wv_b = (-92 + 12 * math.sin(tb * 2 * math.pi * 3.0), -298 + 5 * math.sin(tb * 2 * math.pi * 6.0))
    pose_b = P(handL=wv_b, handR=(52, -206), holdR="popcorn", elbowL="up", elbowR="down",
               expr="happy", mouth=0.0, lean=2.0, dy=3 * math.sin(tb * 1.7))
    pose_s = P(handR=(96 + 12 * math.sin(tb * 2 * math.pi * 3.0 + 1.0), -296 + 5 * math.sin(tb * 2 * math.pi * 6.0 + 1.0)),
               handL=(-48, -170), elbowR="up", expr="happy", mouth=0.0, head=3.0, dy=3 * math.sin(tb * 1.7 + 1.2))
    draw_pair(ctx, gt, pose_b, pose_s)
    cam_end(ctx)

    # pill tanggal
    def stamp(t0, fn):
        if tb <= t0: return
        sc = back_out(clamp((tb - t0) / 0.3))
        al = clamp((tb - t0) / 0.14)
        ctx.save(); ctx.translate(540, 0); ctx.scale(0.8 + 0.2 * sc, 0.8 + 0.2 * sc); ctx.restore()
        fn(al)

    if tb > 0.16:
        a = ease_out(clamp((tb - 0.16) / 0.24)); sc = 0.8 + 0.2 * back_out(clamp((tb - 0.16) / 0.30))
        ctx.save(); ctx.translate(540, 258); ctx.scale(sc, sc); ctx.translate(-540, -258)
        fill_rrect(ctx, 540 - 190, 212, 380, 92, 46, YELLOW, a); stroke_rrect(ctx, 540 - 190, 212, 380, 92, 46, OUTLINE, a, 6)
        draw_text(ctx, "14 JANUARI", 540, 258, 58, FONT_TITLE, True, (0.06, 0.08, 0.16), a)
        ctx.restore()

    if tb > 0.40:
        u = clamp((tb - 0.40) / 0.3); sc = 1.14 - 0.14 * ease_out(u); al = clamp((tb - 0.40) / 0.12)
        ctx.save(); ctx.translate(540, 372); ctx.scale(sc, sc); ctx.translate(-540, -372)
        draw_text(ctx, "PERSIB vs BORNEO", 540, 368, 140, FONT_TITLE, True, INK, al, stroke=OUTLINE, stroke_w=16, max_w=910, shadow=(0.0, 0.01, 0.05, 1.0))
        ctx.restore()

    if tb > 0.78:
        a = ease_out(clamp((tb - 0.78) / 0.3))
        draw_text(ctx, "\u201CSemoga maungnya lapar.\u201D", 540, 496, 44, FONT_BODY, True, YELLOW, a, max_w=940)

    if tb > 1.02:
        a = ease_out(clamp((tb - 1.02) / 0.28))
        ui.pill(ctx, 540 - 220, 562, 440, 66, "NONTON BARENG", 38, fg=INK, bg=(0.03, 0.05, 0.13, 0.94), border=ORANGE_L, alpha=a)

    # maung kecil nyapa
    if tb > 0.95:
        a = ease_out(clamp((tb - 0.95) / 0.3)); sc = 0.5 + 0.5 * back_out(clamp((tb - 0.95) / 0.4))
        ui.draw_maung(ctx, 890, 736, 0.60 * sc, open_amt=0.55 + 0.1 * math.sin(tb * 4.0), t=gt, alpha=a, rot=0.08 * math.sin(tb * 2.5))

    ui.draw_ticker(ctx, "PERSIB TALK • EPISODE 1 • SELESAI", YELLOW, clamp((tb - 0.6) / 0.3))

# ================================================================ dispatcher
BEATS = {"b1": scene_b1, "s1": scene_s1, "b2": scene_b2, "s2": scene_s2, "b3": scene_b3, "s3": scene_s3}

def scene(seg, ctx, tb, gt):
    k = seg.get("kind")
    if k == "intro":
        return scene_intro(seg, ctx, tb, gt)
    if k == "outro":
        return scene_outro(seg, ctx, tb, gt)
    return BEATS[seg["id"]](seg, ctx, tb, gt)
