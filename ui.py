# -*- coding: utf-8 -*-
"""Backgrounds, HUD, captions, cards, wipe transitions."""
import math, random, cairocffi as cairo
from sticklib import *

HORIZON = 1105

def draw_stadium_bg(ctx, t, horizon=HORIZON, flood=1.0, dim=0.0):
    # --- sky ---
    g = cairo.LinearGradient(0, 0, 0, horizon + 40)
    g.add_color_stop_rgb(0.0, 0.024, 0.039, 0.106)
    g.add_color_stop_rgb(0.55, 0.063, 0.098, 0.243)
    g.add_color_stop_rgb(1.0, 0.141, 0.204, 0.412)
    ctx.rectangle(0, 0, W, horizon + 40); ctx.set_source(g); ctx.fill()
    # --- stars ---
    rnd = random.Random(7)
    for i in range(46):
        sx = rnd.uniform(20, W - 20); sy = rnd.uniform(30, 640)
        base = rnd.uniform(0.25, 0.8); ph = rnd.uniform(0, 6.28)
        a = base * (0.55 + 0.45 * math.sin(t * 1.8 + ph))
        circle(ctx, sx, sy, rnd.uniform(1.4, 2.8), (0.85, 0.92, 1.0), a * 0.8)
    # --- floodlight glow ---
    for (fx, fy, r, inten) in [(118, 402, 330, 0.55), (962, 402, 330, 0.55), (420, 350, 250, 0.30), (660, 350, 250, 0.30)]:
        fl = inten * flood * (0.92 + 0.08 * math.sin(t * 2.2 + fx))
        rg = cairo.RadialGradient(fx, fy, 10, fx, fy, r)
        rg.add_color_stop_rgba(0.0, 0.80, 0.88, 1.0, fl * 0.75)
        rg.add_color_stop_rgba(0.35, 0.45, 0.62, 1.0, fl * 0.28)
        rg.add_color_stop_rgba(1.0, 0.20, 0.30, 0.7, 0.0)
        ctx.rectangle(fx - r, fy - r, 2 * r, 2 * r); ctx.set_source(rg); ctx.fill()
    # --- light beams ---
    ctx.save()
    for (fx, fy) in [(118, 410), (962, 410)]:
        bg = cairo.LinearGradient(0, fy, 0, horizon + 60)
        bg.add_color_stop_rgba(0.0, 0.75, 0.85, 1.0, 0.16 * flood)
        bg.add_color_stop_rgba(1.0, 0.55, 0.75, 1.0, 0.0)
        ctx.new_sub_path(); ctx.move_to(fx - 50, fy); ctx.line_to(fx + 50, fy)
        ctx.line_to(fx + 470, horizon + 60); ctx.line_to(fx - 470 + (fx - 540) * 0.35, horizon + 60)
        ctx.close_path(); ctx.set_source(bg); ctx.fill()
    ctx.restore()
    # --- floodlight masts ---
    for fx in (118, 962):
        # mast
        line(ctx, fx, 410, fx, horizon - 20, (0.10, 0.13, 0.25), 14)
        line(ctx, fx - 1, 410, fx - 1, horizon - 20, (0.22, 0.28, 0.48), 4)
        # truss diagonals
        for yy in range(440, horizon - 40, 46):
            line(ctx, fx - 8, yy, fx + 8, yy + 23, (0.16, 0.20, 0.36), 3, 0.7)
            line(ctx, fx + 8, yy, fx - 8, yy + 23, (0.16, 0.20, 0.36), 3, 0.7)
        # lamp bank
        fill_rrect(ctx, fx - 98, 372, 196, 86, 14, (0.06, 0.08, 0.17))
        stroke_rrect(ctx, fx - 98, 372, 196, 86, 14, (0.28, 0.35, 0.58), 1, 4)
        for r_ in range(2):
            for c_ in range(5):
                lx = fx - 78 + c_ * 39; ly = 391 + r_ * 34
                circle(ctx, lx, ly, 13, (1.0, 0.98, 0.88), 0.95)
                circle(ctx, lx, ly, 22, (0.85, 0.92, 1.0), 0.20 * flood)
    # --- stands silhouette ---
    # roof line
    ctx.new_sub_path(); ctx.move_to(0, 910); ctx.curve_to(240, 846, 840, 846, W, 910)
    ctx.line_to(W, horizon); ctx.line_to(0, horizon); ctx.close_path()
    set_col(ctx, (0.045, 0.062, 0.145)); ctx.fill()
    # roof rim highlight
    ctx.save(); ctx.set_line_width(7); set_col(ctx, (0.20, 0.27, 0.50), 0.8)
    ctx.move_to(0, 912); ctx.curve_to(240, 848, 840, 848, W, 912); ctx.stroke(); ctx.restore()
    # crowd dots in tiers
    rnd = random.Random(21)
    crowd_cols = [(0.35, 0.62, 1.0), (1.0, 0.55, 0.35), (0.92, 0.95, 1.0), (0.55, 0.62, 0.85), (0.30, 0.75, 0.95)]
    for row, yy in enumerate([942, 968, 994, 1020, 1046, 1068]):
        n = 64
        for i in range(n):
            cx = 8 + i * (W - 16) / (n - 1) + rnd.uniform(-5, 5) + (row % 2) * 8
            cy = yy + rnd.uniform(-4, 4) + 10 * math.sin((cx / W - 0.5) * 0.9) * -1
            c = crowd_cols[rnd.randrange(len(crowd_cols))]
            tw = 0.45 + 0.35 * math.sin(t * rnd.uniform(1.5, 4.0) + rnd.uniform(0, 6.28))
            circle(ctx, cx, cy, rnd.uniform(4.2, 6.4), c, clamp(tw, 0.18, 0.85))
    # barrier
    fill_rrect(ctx, 0, horizon - 14, W, 18, 0, (0.032, 0.047, 0.106))
    line(ctx, 0, horizon - 14, W, horizon - 14, (0.30, 0.38, 0.64), 3, 0.7)
    # --- pitch ---
    pg = cairo.LinearGradient(0, horizon, 0, H)
    pg.add_color_stop_rgb(0.0, 0.129, 0.412, 0.286)
    pg.add_color_stop_rgb(0.45, 0.094, 0.306, 0.204)
    pg.add_color_stop_rgb(1.0, 0.035, 0.125, 0.086)
    ctx.rectangle(0, horizon, W, H - horizon); ctx.set_source(pg); ctx.fill()
    # mow stripes (subtle perspective)
    for i, yy in enumerate(range(horizon + 8, H, 96)):
        if i % 2 == 0:
            fill_rrect(ctx, 0, yy, W, 48, 0, (0.35, 0.72, 0.48), 0.055)
    # glow centre on pitch
    rg = cairo.RadialGradient(540, horizon + 120, 30, 540, horizon + 120, 620)
    rg.add_color_stop_rgba(0.0, 0.55, 0.85, 0.95, 0.16 * flood)
    rg.add_color_stop_rgba(1.0, 0.1, 0.3, 0.3, 0.0)
    ctx.rectangle(0, horizon, W, H - horizon); ctx.set_source(rg); ctx.fill()
    # white touchline
    line(ctx, 0, horizon + 2, W, horizon + 2, (1, 1, 1), 5, 0.55)
    # vertical darken for caption contrast
    vg = cairo.LinearGradient(0, 1380, 0, H)
    vg.add_color_stop_rgba(0.0, 0.01, 0.02, 0.06, 0.0)
    vg.add_color_stop_rgba(0.45, 0.01, 0.02, 0.06, 0.42)
    vg.add_color_stop_rgba(1.0, 0.01, 0.02, 0.06, 0.72)
    ctx.rectangle(0, 1380, W, H - 1380); ctx.set_source(vg); ctx.fill()
    if dim > 0:
        ctx.rectangle(0, 0, W, H); set_col(ctx, (0.01, 0.02, 0.06), dim); ctx.fill()

def draw_header(ctx, beat_idx, n_beats=6, alpha=1.0, t=0.0):
    y = 58
    # left pill
    fill_rrect(ctx, 52, y, 318, 76, 38, (0.02, 0.035, 0.09), 0.62 * alpha)
    stroke_rrect(ctx, 52, y, 318, 76, 38, (0.35, 0.60, 1.0), 0.65 * alpha, 3)
    # mini ball icon
    draw_ball(ctx, 100, y + 38, 19, t * 0.8 + 0.3, alpha)
    set_font(ctx, FONT_BODY, 36, True)
    ctx.move_to(134, y + 38 + 13); set_col(ctx, INK, alpha); ctx.show_text("PERSIB TALK")
    # right progress pills
    bx = 806; bw = 29; gap = 9
    for i in range(n_beats):
        x = bx + i * (bw + gap); h = 13
        if i < beat_idx: c, a = INK, 0.85 * alpha
        elif i == beat_idx: c, a = YELLOW, 1.0 * alpha
        else: c, a = INK, 0.22 * alpha
        fill_rrect(ctx, x, y + 32, bw, h, 6, c, a)
    set_font(ctx, FONT_BODY, 26, True)
    label = f"{beat_idx+1}/{n_beats}" if beat_idx >= 0 else ""
    if label:
        ctx.move_to(bx, y + 16); set_col(ctx, MUTED, alpha * 0.95); ctx.show_text("BEAT " + label)

def draw_ticker(ctx, text, color=YELLOW, alpha=1.0, y=1812):
    set_font(ctx, FONT_BODY, 30, True)
    tw = ctx.text_w if False else ctx.text_extents(text)[4]
    x0 = 540 - tw / 2
    # pill backdrop
    fill_rrect(ctx, x0 - 34, y - 30, tw + 68, 60, 30, (0.02, 0.03, 0.08), 0.55 * alpha)
    circle(ctx, x0 - 10, y, 8, color, alpha)
    ctx.move_to(x0 + 10, y + 11); set_col(ctx, (0.88, 0.92, 1.0), alpha); ctx.show_text(text)

def draw_caption(ctx, seg, tb, lt):
    """Captions for a beat. tb: time since beat start; lt: global time (for shimmer)."""
    cs, ce = seg["cap_start"], seg["cap_end"]
    if tb < cs - 0.05 or tb > ce + 0.25:
        return
    ch = CHARS[seg["speaker"]]
    main = ch["main"]
    # active chunk
    chunk = None
    for c in seg["chunks"]:
        if c["start"] <= tb < c["end"]:
            chunk = c; break
    if chunk is None:
        return
    t_in = tb - chunk["start"]
    pop = ease_out(clamp(t_in / 0.16))
    out_a = 1.0
    # small fade near chunk end if next chunk exists
    rem = chunk["end"] - tb
    if rem < 0.07: out_a = clamp(rem / 0.07)
    a = pop * out_a
    lines = wrap_rich(ctx, chunk["text"], 896, 58, FONT_BODY, True)
    n = len(lines)
    line_h = 74
    box_h = 52 + n * line_h
    bottom = 1706
    top = bottom - box_h
    slide = (1 - pop) * 22
    ctx.save()
    ctx.translate(0, slide)
    # box
    fill_rrect(ctx, 46, top, W - 92, box_h, 30, (0.016, 0.027, 0.075), 0.86 * a)
    stroke_rrect(ctx, 46, top, W - 92, box_h, 30, main, 0.60 * a, 3.5)
    # accent left bar
    fill_rrect(ctx, 46, top + 22, 10, box_h - 44, 5, main, a)
    # text
    draw_wrapped_center(ctx, lines, 540 + 6, top + 26 + n * line_h / 2, 58, line_h, FONT_BODY, True, INK, YELLOW, a)
    # name chip
    set_font(ctx, FONT_BODY, 36, True)
    name = ch["name"]
    nw = ctx.text_extents(name)[4] + 62
    cy = top - 28
    fill_rrect(ctx, 78, cy, nw, 58, 29, main, a)
    stroke_rrect(ctx, 78, cy, nw, 58, 29, OUTLINE, a, 4)
    draw_text(ctx, name, 78 + nw / 2, cy + 29, 36, FONT_BODY, True, (0.03, 0.05, 0.12), a)
    ctx.restore()

def draw_wipe(ctx, p, color):
    """Transition progress p in [0,1]; covers screen at p=0.5."""
    if p <= 0 or p >= 1:
        return
    slant = 190
    panel_w = W + 260
    if p < 0.5:
        k = ease_io(p / 0.5)
        x = lerp(-(panel_w + slant + 20), -slant + 6, k)   # panel left edge at its top
        # panel polygon
        ctx.new_sub_path(); ctx.move_to(x + slant, -30); ctx.line_to(x + panel_w + slant, -30)
        ctx.line_to(x + panel_w, H + 30); ctx.line_to(x, H + 30); ctx.close_path()
        set_col(ctx, (0.027, 0.040, 0.106), 1); ctx.fill()
        # accent stripe ahead of panel (right edge)
        xx = x + panel_w
        ctx.new_sub_path(); ctx.move_to(xx + slant, -30); ctx.line_to(xx + slant + 86, -30)
        ctx.line_to(xx + 86, H + 30); ctx.line_to(xx, H + 30); ctx.close_path()
        set_col(ctx, color, 1); ctx.fill()
    else:
        k = ease_io((p - 0.5) / 0.5)
        x = lerp(0, W + 30, k)
        ctx.new_sub_path(); ctx.move_to(x, -30); ctx.line_to(x + panel_w, -30)
        ctx.line_to(x + panel_w - slant, H + 30); ctx.line_to(x - slant, H + 30); ctx.close_path()
        set_col(ctx, (0.027, 0.040, 0.106), 1); ctx.fill()
        xx = x
        ctx.new_sub_path(); ctx.move_to(xx + 86 - slant, -30); ctx.line_to(xx - slant, -30)
        ctx.line_to(xx - slant - 86, H + 30); ctx.line_to(xx - 86, H + 30); ctx.close_path()
        set_col(ctx, color, 1); ctx.fill()

# ---------- reusable graphic widgets ----------
def card(ctx, x, y, w, h, r=34, fill=(0.055, 0.082, 0.185), alpha=1.0, border=None, border_a=0.9, lw=4, shadow=True, accent=None, accent_h=12):
    if alpha <= 0.01: return
    ctx.save()
    if shadow:
        fill_rrect(ctx, x + 8, y + 14, w, h, r, (0, 0, 0), 0.35 * alpha)
    fill_rrect(ctx, x, y, w, h, r, fill, 0.94 * alpha)
    if accent is not None:
        ctx.save(); rrect(ctx, x, y, w, h, r); ctx.clip()
        fill_rrect(ctx, x, y, w, accent_h, 0, accent, alpha); ctx.restore()
    if border is not None:
        stroke_rrect(ctx, x, y, w, h, r, border, border_a * alpha, lw)
    ctx.restore()

def pill(ctx, x, y, w, h, text, size=34, fg=INK, bg=(0.02, 0.03, 0.08, 1.0), border=None, alpha=1.0, bold=True, family=FONT_BODY):
    fill_rrect(ctx, x, y, w, h, h / 2, bg[:3], bg[3] * alpha if len(bg) == 4 else alpha)
    if border:
        stroke_rrect(ctx, x, y, w, h, h / 2, border, 0.9 * alpha, 3.5)
    draw_text(ctx, text, x + w / 2, y + h / 2, size, family, bold, fg, alpha)

def pop_scale(t, t0, dur=0.32, k=1.70158):
    return back_out(rng(t, t0, t0 + dur), k)

def draw_maung(ctx, x, y, s, open_amt=0.0, t=0.0, alpha=1.0, rot=0.0):
    """Mascot tiger head (maung). open_amt 0..1 opens jaws."""
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot + 0.04 * math.sin(t * 3)); ctx.scale(s, s)
    if alpha < 1: ctx.push_group()
    OR = (1.0, 0.55, 0.16); ORD = (0.85, 0.38, 0.08); ORL = (1.0, 0.78, 0.45); CREAM = (1.0, 0.96, 0.88); BLK = (0.13, 0.09, 0.08)
    # ears
    for sx in (-1, 1):
        ctx.new_sub_path(); ctx.move_to(sx * 58, -78); ctx.curve_to(sx * 86, -148, sx * 130, -128, sx * 122, -58); ctx.close_path()
        set_col(ctx, ORD, 1); ctx.fill_preserve(); set_col(ctx, OUTLINE, 1); ctx.set_line_width(9); ctx.stroke()
        ctx.new_sub_path(); ctx.move_to(sx * 76, -82); ctx.curve_to(sx * 90, -118, sx * 108, -108, sx * 104, -72); ctx.close_path()
        set_col(ctx, (0.30, 0.12, 0.12), 1); ctx.fill()
    # head
    circle(ctx, 0, 0, 128, ORD); circle(ctx, 0, 0, 122, OR)
    # top stripes
    for i, (ox, wdt, hh) in enumerate([(-44, 12, 34), (0, 14, 42), (44, 12, 34)]):
        ctx.new_sub_path(); ctx.move_to(ox - wdt / 2, -118); ctx.curve_to(ox - wdt / 2, -100, ox - wdt / 3, -96, ox, -92)
        ctx.curve_to(ox + wdt / 3, -96, ox + wdt / 2, -100, ox + wdt / 2, -118); ctx.close_path(); set_col(ctx, BLK, 1); ctx.fill()
    # side stripes
    for sx in (-1, 1):
        for j in range(3):
            yy = -32 + j * 30
            ctx.new_sub_path(); ctx.move_to(sx * 120, yy); ctx.curve_to(sx * 100, yy + 2, sx * 96, yy + 10, sx * 92, yy + 14)
            ctx.curve_to(sx * 100, yy + 18, sx * 110, yy + 16, sx * 122, yy + 14); ctx.close_path(); set_col(ctx, BLK, 1); ctx.fill()
    # muzzle
    ctx.save(); ctx.translate(0, 40); ctx.scale(1.0, 0.82); circle(ctx, 0, 0, 62, CREAM); ctx.restore()
    # eyes
    for sx in (-1, 1):
        ctx.save(); ctx.translate(sx * 48, -22)
        circle(ctx, 0, 0, 21, INK)
        circle(ctx, sx * -4, -2, 9, BLK)
        circle(ctx, sx * -7, -6, 3.2, INK)
        ctx.restore()
    # angry brows
    for sx in (-1, 1):
        ctx.save(); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, BLK, 1)
        ctx.move_to(sx * 78, -54); ctx.line_to(sx * 26, -38); ctx.stroke(); ctx.restore()
    # nose
    ctx.new_sub_path(); ctx.move_to(-20, 26); ctx.curve_to(-12, 12, 12, 12, 20, 26); ctx.curve_to(12, 44, -12, 44, -20, 26); ctx.close_path()
    set_col(ctx, (0.30, 0.10, 0.12), 1); ctx.fill()
    # mouth / jaw
    mo = open_amt
    if mo > 0.05:
        # open mouth
        ctx.save(); ctx.translate(0, 60 + 26 * mo); ctx.scale(1.0, 0.52 + 0.48 * mo)
        circle(ctx, 0, 0, 46, (0.30, 0.06, 0.10)); ctx.restore()
        # tongue
        ctx.save(); ctx.translate(0, 62 + 38 * mo); ctx.scale(1, 0.6); circle(ctx, 0, 8, 24, (0.93, 0.40, 0.46)); ctx.restore()
        # fangs
        for sx in (-1, 1):
            ctx.new_sub_path(); ctx.move_to(sx * 26, 46); ctx.line_to(sx * 14, 46); ctx.line_to(sx * 20, 46 + 34); ctx.close_path()
            set_col(ctx, INK, 1); ctx.fill()
        for sx in (-1, 1):
            ctx.new_sub_path(); ctx.move_to(sx * 30, 76 + 16*mo); ctx.line_to(sx * 18, 70 + 16*mo); ctx.line_to(sx * 24, 56 + 14*mo); ctx.close_path()
            set_col(ctx, INK, 1); ctx.fill()
    else:
        # closed grin
        ctx.save(); ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, BLK, 1)
        ctx.move_to(-34, 58); ctx.curve_to(-16, 74, 16, 74, 34, 58); ctx.stroke(); ctx.restore()
        for sx in (-1, 1):
            ctx.new_sub_path(); ctx.move_to(sx * 24, 60); ctx.line_to(sx * 16, 62); ctx.line_to(sx * 20, 74); ctx.close_path(); set_col(ctx, INK, 1); ctx.fill()
    # whisker dots
    for sx in (-1, 1):
        for (dx, dy) in [(22, 24), (30, 32), (39, 24)]:
            circle(ctx, sx * dx, dy + 30, 3.3, BLK)
    if alpha < 1:
        ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()

def draw_halftone(ctx, t, alpha=0.10, y0=200, y1=1400):
    """subtle moving dot texture for stage depth"""
    ctx.save(); set_col(ctx, (1, 1, 1), alpha)
    for r in range(14):
        for c in range(10):
            x = 40 + c * 112 + (r % 2) * 56; y = y0 + r * 86 + 20 * math.sin(t * 0.6 + r * 0.4)
            ctx.new_sub_path(); ctx.arc(x, y, 3.0, 0, 2 * math.pi); ctx.fill()
    ctx.restore()
