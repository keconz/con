# -*- coding: utf-8 -*-
"""gfx.py — helper gambar cairo: warna, easing, bentuk, teks, IK."""
import math

import cairocffi as cairo

W, H = 720, 1280
PAD = 48
LW, LH = W + 2 * PAD, H + 2 * PAD
FONT_DISPLAY = "Anton"
FONT_COND = "Bebas Neue"
FONT_BODY = "Poppins"


def clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def back_out(t, k=1.70158):
    t = clamp(t)
    return 1 + (k + 1) * (t - 1) ** 3 + k * (t - 1) ** 2


def elastic_out(t):
    t = clamp(t)
    if t in (0.0, 1.0):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi) / 3) + 1


def seg(t, a, b, ease=smooth):
    if b == a:
        return 1.0 if t >= b else 0.0
    return ease(clamp((t - a) / (b - a)))


def hsl(h, s, l):
    import colorsys
    return colorsys.hls_to_rgb(h, l, s)


def rgb(hx, a=1.0):
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0, a)


def mixc(c1, c2, t):
    return tuple(lerp(c1[i], c2[i], t) for i in range(4)) if len(c1) == 4 and len(c2) == 4 else \
        (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t), 1.0)


def shade(c, f, a=1.0):
    return (clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f), a if len(c) < 4 else c[3] * a)


def set_col(ctx, c, a=1.0):
    if len(c) == 3:
        ctx.set_source_rgba(c[0], c[1], c[2], a)
    else:
        ctx.set_source_rgba(c[0], c[1], c[2], c[3] * a)


def rrect_path(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def fill_rrect(ctx, x, y, w, h, r, c, a=1.0):
    rrect_path(ctx, x, y, w, h, r)
    set_col(ctx, c, a)
    ctx.fill()


def stroke_rrect(ctx, x, y, w, h, r, c, a=1.0, lw=4):
    rrect_path(ctx, x, y, w, h, r)
    set_col(ctx, c, a)
    ctx.set_line_width(lw)
    ctx.stroke()


def circle(ctx, x, y, r, c, a=1.0):
    ctx.new_sub_path()
    ctx.arc(x, y, max(0.01, r), 0, 2 * math.pi)
    set_col(ctx, c, a)
    ctx.fill()


def ring(ctx, x, y, r, c, a=1.0, lw=4):
    ctx.new_sub_path()
    ctx.arc(x, y, max(0.01, r), 0, 2 * math.pi)
    set_col(ctx, c, a)
    ctx.set_line_width(lw)
    ctx.stroke()


def line(ctx, x1, y1, x2, y2, c, lw=4, a=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.save()
    ctx.set_line_cap(cap)
    set_col(ctx, c, a)
    ctx.set_line_width(lw)
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    ctx.stroke()
    ctx.restore()


def radial(ctx, cx, cy, r0, r1, stops):
    """stops: [(pos, (r,g,b,a)), ...]"""
    g = cairo.RadialGradient(cx, cy, r0, cx, cy, r1)
    for p, c in stops:
        g.add_color_stop_rgba(p, c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0)
    ctx.set_source(g)


def linear(ctx, x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for p, c in stops:
        g.add_color_stop_rgba(p, c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0)
    ctx.set_source(g)


def set_font(ctx, family, size, weight="bold"):
    if weight == "bold":
        ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    elif weight == "normal":
        ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    else:
        ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)


def text_w(ctx, s):
    return ctx.text_extents(s)[4]


def draw_text(ctx, s, x, y, size, family=FONT_BODY, weight="bold", color=(1, 1, 1, 1), alpha=1.0,
              align="center", stroke=None, stroke_w=0, shadow=None, shadow_off=(0, 4), baseline="middle",
              letter_space=0.0):
    """Gambar teks satu baris. (x,y) = titik tengah vertikal (baseline=middle)."""
    ctx.save()
    set_font(ctx, family, size, weight)
    if letter_space:
        # manual letter spacing
        widths = [ctx.text_extents(ch)[4] for ch in s]
        total = sum(widths) + letter_space * max(0, len(s) - 1)
        cx = x - total / 2 if align == "center" else (x if align == "left" else x - total)
        for ch, w in zip(s, widths):
            ext = ctx.text_extents(ch)
            bx = cx - ext[0]
            _draw_str(ctx, ch, bx, y, ext, color, alpha, stroke, stroke_w, shadow, shadow_off, baseline)
            cx += w + letter_space
        ctx.restore()
        return total
    ext = ctx.text_extents(s)
    if align == "center":
        bx = x - ext[4] / 2 - ext[0]
    elif align == "left":
        bx = x - ext[0]
    else:
        bx = x - ext[4] - ext[0]
    _draw_str(ctx, s, bx, y, ext, color, alpha, stroke, stroke_w, shadow, shadow_off, baseline)
    ctx.restore()
    return ext[4]


def _draw_str(ctx, s, bx, y, ext, color, alpha, stroke, stroke_w, shadow, shadow_off, baseline):
    if baseline == "middle":
        by = y + ext[3] / 2 - (ext[1] + ext[3]) / 2 + 0.0
        by = y - (ext[1] + ext[3]) / 2
    else:
        by = y
    if shadow:
        ctx.move_to(bx + shadow_off[0], by + shadow_off[1])
        ctx.text_path(s)
        set_col(ctx, shadow, alpha * 0.55)
        ctx.fill()
    if stroke is not None and stroke_w > 0:
        ctx.move_to(bx, by)
        ctx.text_path(s)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        set_col(ctx, stroke, alpha)
        ctx.set_line_width(stroke_w)
        ctx.stroke()
    ctx.move_to(bx, by)
    ctx.text_path(s)
    set_col(ctx, color, alpha)
    ctx.fill()


def ik(sx, sy, tx, ty, l1, l2, hint):
    """2-tulang IK: kembalikan siku/lutut terdekat dengan arah hint (vektor)."""
    dx, dy = tx - sx, ty - sy
    d = math.hypot(dx, dy)
    d = max(1e-3, min(d, l1 + l2 - 0.01))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))
    ux, uy = dx / (math.hypot(dx, dy) + 1e-9), dy / (math.hypot(dx, dy) + 1e-9)
    px, py = -uy, ux
    c1 = (sx + ux * a + px * h, sy + uy * a + py * h)
    c2 = (sx + ux * a - px * h, sy + uy * a - py * h)
    hv = (hint[0], hint[1])
    d1 = c1[0] * hv[0] + c1[1] * hv[1] - (sx * hv[0] + sy * hv[1])
    d2 = c2[0] * hv[0] + c2[1] * hv[1] - (sx * hv[0] + sy * hv[1])
    return c1 if d1 >= d2 else c2
