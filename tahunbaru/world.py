# -*- coding: utf-8 -*-
"""world.py — latar Indomaret malam tahun baru (2.5D parallax): layer far, wall, floor, fg,
plus elemen hidup: jam dinding, kembang api, bunting, glow neon."""
import math
import random

import cairocffi as cairo
from PIL import Image, ImageFilter

from gfx import (W, H, PAD, LW, LH, clamp, lerp, smooth, rgb, shade, set_col, circle, ring, line,
                 fill_rrect, stroke_rrect, rrect_path, radial, linear, draw_text, FONT_BODY, FONT_DISPLAY, FONT_COND)

WIN = (40, 200, 290, 412)   # x, y, w, h lubang jendela di dunia
SHELF_PALETTE = ["#E63946", "#FFD23F", "#2A9D8F", "#3B82F6", "#F77F00", "#9D4EDD", "#06D6A0", "#FF6B9D",
                 "#F4F1DE", "#118AB2", "#EF476F", "#FFC300", "#8AC926", "#FF9F1C"]
FRAME_COL = rgb("#141C30")
BOARD = rgb("#2B3857")
BOARD_HI = rgb("#4D628F")


def new_layer():
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, LW, LH)
    ctx = cairo.Context(surf)
    ctx.translate(PAD, PAD)
    return surf, ctx


def blur_surface(surf, radius):
    w, h = surf.get_width(), surf.get_height()
    surf.flush()
    buf = surf.get_data()
    img = Image.frombuffer("RGBA", (w, h), bytes(buf), "raw", "BGRA", surf.get_stride(), 1)
    img = img.filter(ImageFilter.GaussianBlur(radius))
    data = bytearray(img.tobytes("raw", "BGRA"))
    out = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, w, h, surf.get_stride())
    out._keep = data
    return out


# ------------------------------------------------------------------ FAR
def build_far():
    surf, ctx = new_layer()
    rnd = random.Random(7)
    # langit malam
    linear(ctx, 0, 0, 0, 820, [(0, rgb("#04061A")), (0.35, rgb("#0E0C33")), (0.68, rgb("#2B1650")), (0.88, rgb("#6B2A5C")), (1.0, rgb("#B0466A"))])
    ctx.rectangle(-PAD, -PAD, LW, LH)
    ctx.fill()
    # bintang
    for _ in range(130):
        x, y = rnd.uniform(-PAD, W + PAD), rnd.uniform(-PAD, 560)
        r = rnd.choice([0.7, 0.9, 1.1, 1.4, 1.8])
        circle(ctx, x, y, r, rgb("#FFF6E0"), rnd.uniform(0.35, 0.95))
    # bulan sabit
    mx, my, mr = 252, 318, 30
    radial(ctx, mx, my, mr, mr * 3.2, [(0, (1.0, 0.95, 0.78, 0.30)), (1, (1.0, 0.95, 0.78, 0.0))])
    ctx.arc(mx, my, mr * 3.2, 0, 2 * math.pi); ctx.fill()
    circle(ctx, mx, my, mr, rgb("#FFF3CF"))
    circle(ctx, mx + 12, my - 7, mr * 0.92, rgb("#0B0B2C"))
    # skyline jauh
    base = 780
    for layer_i, (col, col_win, hmin, hmax, n) in enumerate([
            (rgb("#141338"), rgb("#FFCE73"), 150, 330, 26),
            (rgb("#0B0C26"), rgb("#FFB84D"), 110, 260, 22),
            (rgb("#06071A"), rgb("#7FD4FF"), 70, 190, 20)]):
        x = -PAD
        while x < W + PAD:
            w = rnd.uniform(26, 70)
            h = rnd.uniform(hmin, hmax)
            top = base - h - layer_i * 6
            ctx.rectangle(x, top, w, base - top + 40)
            set_col(ctx, col); ctx.fill()
            # jendela
            cols = int(w // 9)
            rows = int(h // 11)
            for cx in range(cols):
                for cy in range(rows):
                    if rnd.random() < 0.26:
                        wx = x + 4 + cx * 9
                        wy = top + 6 + cy * 11
                        if wx + 4 < x + w and wy < base:
                            ctx.rectangle(wx, wy, 4, 5.5)
                            set_col(ctx, col_win, rnd.uniform(0.35, 0.9)); ctx.fill()
            x += w + rnd.uniform(2, 14)
    # kabut horizon
    linear(ctx, 0, 520, 0, 830, [(0, (1, 0.45, 0.55, 0.0)), (0.6, (1, 0.48, 0.55, 0.16)), (1, (1, 0.62, 0.5, 0.34))])
    ctx.rectangle(-PAD, 520, LW, 330); ctx.fill()
    return blur_surface(surf, 0.7)


# ------------------------------------------------------------------ WALL
def draw_box(ctx, x, y, w, h, col, depth=6):
    """Kotak produk 2.5D: depan + atas + samping kanan."""
    d = depth
    # samping
    ctx.move_to(x + w, y); ctx.line_to(x + w + d, y - d * 0.7); ctx.line_to(x + w + d, y + h - d * 0.7); ctx.line_to(x + w, y + h); ctx.close_path()
    set_col(ctx, shade(col, 0.62)); ctx.fill()
    # atas
    ctx.move_to(x, y); ctx.line_to(x + d, y - d * 0.7); ctx.line_to(x + w + d, y - d * 0.7); ctx.line_to(x + w, y); ctx.close_path()
    set_col(ctx, shade(col, 1.25)); ctx.fill()
    # depan
    ctx.rectangle(x, y, w, h); set_col(ctx, col); ctx.fill()
    # label band + kilau
    ctx.rectangle(x + 2, y + h * 0.36, w - 4, h * 0.26); set_col(ctx, rgb("#FFFFFF"), 0.62); ctx.fill()
    ctx.rectangle(x + 3, y + h * 0.40, w * 0.45, h * 0.16); set_col(ctx, shade(col, 0.55)); ctx.fill()
    ctx.rectangle(x, y, w * 0.22, h); set_col(ctx, rgb("#FFFFFF"), 0.13); ctx.fill()


def draw_bottle(ctx, x, y, w, h, col, cap_col):
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    nw, nh = w * 0.42, h * 0.2
    # badan
    fill_rrect(ctx, x, y + nh, w, h - nh, w * 0.28, col)
    # leher
    fill_rrect(ctx, x + (w - nw) / 2, y + nh * 0.35, nw, nh, 2, shade(col, 0.85))
    # tutup
    fill_rrect(ctx, x + (w - nw) / 2 - 1.5, y, nw + 3, nh * 0.48, 2.5, cap_col)
    # label
    ctx.rectangle(x + 1, y + h * 0.48, w - 2, h * 0.3); set_col(ctx, rgb("#FFF8E7"), 0.9); ctx.fill()
    ctx.rectangle(x + w * 0.2, y + h * 0.55, w * 0.6, h * 0.07); set_col(ctx, shade(col, 0.5)); ctx.fill()
    ctx.rectangle(x + w * 0.12, y + h * 0.66, w * 0.5, h * 0.06); set_col(ctx, shade(col, 0.8), 0.8); ctx.fill()
    # kilau
    ctx.rectangle(x + w * 0.1, y + nh + 2, w * 0.16, h - nh - 4); set_col(ctx, rgb("#FFFFFF"), 0.3); ctx.fill()
    ctx.restore()


def draw_can(ctx, x, y, w, h, col):
    fill_rrect(ctx, x, y, w, h, 4, col)
    fill_rrect(ctx, x, y, w, h * 0.16, 4, rgb("#D9DEE8"))
    fill_rrect(ctx, x + 1, y + h * 0.42, w - 2, h * 0.3, 2, rgb("#FFFFFF"), 0.75)
    ctx.rectangle(x + w * 0.18, y + h * 0.5, w * 0.5, h * 0.08); set_col(ctx, shade(col, 0.5)); ctx.fill()
    ctx.rectangle(x + w * 0.08, y, w * 0.14, h); set_col(ctx, rgb("#FFFFFF"), 0.22); ctx.fill()


def draw_shelf_unit(ctx, x0, x1, y_top, y_bot, rows, seed):
    rnd = random.Random(seed)
    # panel belakang
    linear(ctx, 0, y_top, 0, y_bot, [(0, rgb("#1B2742")), (1, rgb("#141D33"))])
    ctx.rectangle(x0, y_top, x1 - x0, y_bot - y_top); ctx.fill()
    row_h = (y_bot - y_top) / rows
    for r in range(rows):
        yb = y_top + (r + 1) * row_h - 10
        # produk
        x = x0 + 8
        while x < x1 - 16:
            kind = rnd.choice(["box", "box", "bottle", "can", "bag"])
            col = rgb(rnd.choice(SHELF_PALETTE))
            if kind == "box":
                w = rnd.uniform(24, 40); h = rnd.uniform(row_h * 0.45, row_h * 0.8)
                draw_box(ctx, x, yb - h, w, h, col, depth=6)
                x += w + 8 + rnd.uniform(0, 4)
            elif kind == "bottle":
                w = rnd.uniform(18, 24); h = rnd.uniform(row_h * 0.6, row_h * 0.86)
                draw_bottle(ctx, x, yb - h, w, h, col, rgb(rnd.choice(["#E63946", "#FFD23F", "#2A9D8F", "#3B82F6"])))
                x += w + 6 + rnd.uniform(0, 3)
            elif kind == "can":
                w = rnd.uniform(18, 24); h = rnd.uniform(row_h * 0.36, row_h * 0.5)
                draw_can(ctx, x, yb - h, w, h, col)
                x += w + 6
            else:
                w = rnd.uniform(30, 42); h = rnd.uniform(row_h * 0.5, row_h * 0.72)
                fill_rrect(ctx, x, yb - h, w, h, 5, col)
                fill_rrect(ctx, x + 3, yb - h + 4, w - 6, 6, 3, rgb("#FFFFFF"), 0.55)
                circle(ctx, x + w * 0.5, yb - h * 0.42, w * 0.22, rgb("#FFFFFF"), 0.6)
                x += w + 7
        # papan rak
        ctx.rectangle(x0, yb, x1 - x0, 10); set_col(ctx, BOARD); ctx.fill()
        ctx.rectangle(x0, yb, x1 - x0, 2.5); set_col(ctx, BOARD_HI); ctx.fill()
        # label harga kuning
        for _ in range(max(1, int((x1 - x0) // 90))):
            px = rnd.uniform(x0 + 12, x1 - 44)
            fill_rrect(ctx, px, yb + 2.5, 26, 6, 1.5, rgb("#FFD23F"))
            fill_rrect(ctx, px + 3, yb + 4.5, 14, 2, 1, rgb("#B3261E"))
    # tiang samping
    for xs in (x0 - 7, x1):
        linear(ctx, xs, 0, xs + 7, 0, [(0, rgb("#33436B")), (0.5, rgb("#222E4A")), (1, rgb("#161F36"))])
        ctx.rectangle(xs, y_top - 6, 7, y_bot - y_top + 12); ctx.fill()
    # atap rak
    ctx.rectangle(x0 - 9, y_top - 12, x1 - x0 + 18, 12); set_col(ctx, rgb("#1D2841")); ctx.fill()
    ctx.rectangle(x0 - 9, y_top - 12, x1 - x0 + 18, 3); set_col(ctx, rgb("#4D628F")); ctx.fill()


def build_wall():
    surf, ctx = new_layer()
    # ---------- dinding dasar ----------
    linear(ctx, 0, 0, 0, 820, [(0, rgb("#EADDC7")), (0.45, rgb("#D9C8AC")), (1, rgb("#A99A83"))])
    ctx.rectangle(-PAD, -PAD, LW, LH); ctx.fill()
    # tekstur garis panel dinding tipis
    for y in range(170, 800, 26):
        ctx.rectangle(-PAD, y, LW, 1.2); set_col(ctx, rgb("#000000"), 0.045); ctx.fill()

    # ---------- plafon ----------
    linear(ctx, 0, -PAD, 0, 96, [(0, rgb("#0D1326")), (1, rgb("#1B2440"))])
    ctx.rectangle(-PAD, -PAD, LW, 96 + PAD); ctx.fill()
    # lampu TL
    for lx in (86, 330, 574):
        fill_rrect(ctx, lx, 52, 128, 14, 6, rgb("#FFF7E0"))
        fill_rrect(ctx, lx + 6, 55, 116, 4, 2, rgb("#FFFFFF"))
        radial(ctx, lx + 64, 70, 4, 170, [(0, (1.0, 0.95, 0.8, 0.40)), (0.4, (1.0, 0.93, 0.78, 0.14)), (1, (1.0, 0.9, 0.7, 0.0))])
        ctx.rectangle(lx - 110, 40, 350, 260); ctx.fill()
    # kabel lampu
    for lx in (150, 394, 638):
        line(ctx, lx, 0, lx, 52, rgb("#0A0F1E"), 3)

    # ---------- fascia toko ----------
    linear(ctx, 0, 92, 0, 152, [(0, rgb("#17418A")), (0.5, rgb("#0F2F66")), (1, rgb("#0A2250"))])
    ctx.rectangle(-PAD, 92, LW, 60); ctx.fill()
    ctx.rectangle(-PAD, 140, LW, 7); set_col(ctx, rgb("#FFD23F")); ctx.fill()
    ctx.rectangle(-PAD, 147, LW, 6); set_col(ctx, rgb("#E63946")); ctx.fill()
    ctx.rectangle(-PAD, 92, LW, 3); set_col(ctx, rgb("#5B8EE0"), 0.6); ctx.fill()

    # papan nama INDOMARET
    fill_rrect(ctx, 368, 97, 336, 68, 12, rgb("#0C2C63"))
    stroke_rrect(ctx, 368, 97, 336, 68, 12, rgb("#FFFFFF"), 0.85, 3)
    draw_text(ctx, "INDOMARET", 536, 130, 44, FONT_BODY, "bold", color=rgb("#FFFFFF"), align="center", letter_space=1.5)
    ctx.rectangle(398, 153, 276, 6); set_col(ctx, rgb("#FFD23F")); ctx.fill()
    ctx.rectangle(398, 159, 92, 6); set_col(ctx, rgb("#E63946")); ctx.fill()

    # sign gantung BUKA 24 JAM (kiri atas)
    line(ctx, 108, 92, 108, 108, rgb("#0A0F1E"), 3); line(ctx, 206, 92, 206, 108, rgb("#0A0F1E"), 3)
    fill_rrect(ctx, 62, 106, 190, 40, 8, rgb("#0A1F3D"))
    stroke_rrect(ctx, 62, 106, 190, 40, 8, rgb("#4D628F"), 1, 2.5)
    circle(ctx, 82, 126, 6, rgb("#3DFF8B"))
    draw_text(ctx, "BUKA 24 JAM", 112, 126, 21, FONT_BODY, "bold", color=rgb("#9DFF6A"), align="left")

    # ---------- jendela: lubang + bayangan ----------
    wx, wy, ww, wh = WIN
    ctx.save()
    ctx.rectangle(wx, wy, ww, wh)
    ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.fill()
    ctx.restore()
    # inner shadow kaca
    ctx.save()
    ctx.rectangle(wx, wy, ww, wh); ctx.clip()
    linear(ctx, wx, wy, wx + 90, wy + 90, [(0, (0.0, 0.0, 0.05, 0.55)), (1, (0.0, 0.0, 0.05, 0.0))])
    ctx.paint()
    # refleksi diagonal
    for i, (ox, wdt, a) in enumerate([(40, 46, 0.07), (110, 18, 0.05), (260, 60, 0.05)]):
        ctx.move_to(wx + ox, wy + wh); ctx.line_to(wx + ox + wdt, wy + wh); ctx.line_to(wx + ox + wdt + 180, wy); ctx.line_to(wx + ox + 180, wy); ctx.close_path()
        set_col(ctx, rgb("#CFF0FF"), a); ctx.fill()
    ctx.restore()
    # kusen
    ctx.save()
    set_col(ctx, rgb("#18213A")); ctx.set_line_width(18); ctx.rectangle(wx, wy, ww, wh); ctx.stroke()
    set_col(ctx, rgb("#3E5382")); ctx.set_line_width(4); ctx.rectangle(wx - 7, wy - 7, ww + 14, wh + 14); ctx.stroke()
    set_col(ctx, rgb("#22304F")); ctx.set_line_width(10)
    ctx.move_to(wx + ww * 0.5, wy); ctx.line_to(wx + ww * 0.5, wy + wh); ctx.stroke()
    ctx.move_to(wx, wy + wh * 0.55); ctx.line_to(wx + ww, wy + wh * 0.55); ctx.stroke()
    ctx.restore()
    # ambang jendela
    linear(ctx, 0, wy + wh + 8, 0, wy + wh + 24, [(0, rgb("#3A4C74")), (1, rgb("#131B30"))])
    ctx.rectangle(wx - 16, wy + wh + 8, ww + 32, 16); ctx.fill()
    ctx.rectangle(wx - 16, wy + wh + 8, ww + 32, 3); set_col(ctx, rgb("#7C95C7"), 0.8); ctx.fill()

    # ---------- jam dinding (muka saja; jarum digambar live) ----------
    cx, cy, cr = 566, 300, 56
    circle(ctx, cx + 3, cy + 5, cr + 12, rgb("#000000"), 0.25)
    circle(ctx, cx, cy, cr + 9, rgb("#16203A"))
    circle(ctx, cx, cy, cr + 9, rgb("#3E5382"), 0.0)
    ring(ctx, cx, cy, cr + 9, rgb("#3E5382"), 0.9, 3)
    radial(ctx, cx - 16, cy - 18, 4, cr * 1.5, [(0, rgb("#FFFFFF")), (0.6, rgb("#F4EFE2")), (1, rgb("#CFC7B4"))])
    ctx.new_sub_path(); ctx.arc(cx, cy, cr, 0, 2 * math.pi); ctx.fill()
    for i in range(12):
        a = i * math.pi / 6
        r0 = cr - (14 if i % 3 == 0 else 9)
        line(ctx, cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * (cr - 4), cy - math.cos(a) * (cr - 4),
             rgb("#16203A"), 4.5 if i % 3 == 0 else 2.2, 1.0)
    # kotak jam digital
    fill_rrect(ctx, cx - 52, cy + cr + 20, 104, 36, 8, rgb("#0A0F1C"))
    stroke_rrect(ctx, cx - 52, cy + cr + 20, 104, 36, 8, rgb("#3E5382"), 1, 2.5)

    # ---------- poster promo ----------
    ctx.save()
    ctx.translate(432, 498); ctx.rotate(math.radians(-2.5))
    fill_rrect(ctx, -78, -74, 156, 148, 6, rgb("#D7263D"))
    stroke_rrect(ctx, -78, -74, 156, 148, 6, rgb("#FFF1D6"), 1, 4)
    fill_rrect(ctx, -68, -64, 136, 40, 4, rgb("#FFD23F"))
    draw_text(ctx, "PROMO", 0, -43, 32, FONT_DISPLAY, "bold", color=rgb("#C1121F"))
    draw_text(ctx, "TAHUN BARU", 0, 0, 25, FONT_BODY, "bold", color=rgb("#FFFFFF"))
    draw_text(ctx, "DISKON", 0, 28, 24, FONT_BODY, "bold", color=rgb("#FFD23F"))
    draw_text(ctx, "50%", 0, 54, 32, FONT_DISPLAY, "bold", color=rgb("#FFFFFF"))
    ctx.restore()

    ctx.save()
    ctx.translate(608, 484); ctx.rotate(math.radians(2.0))
    fill_rrect(ctx, -74, -56, 148, 112, 6, rgb("#FFD23F"))
    stroke_rrect(ctx, -74, -56, 148, 112, 6, rgb("#0C2C63"), 1, 4)
    draw_text(ctx, "SERBA", 0, -28, 30, FONT_DISPLAY, "bold", color=rgb("#C1121F"))
    draw_text(ctx, "5 RIBU", 0, 4, 36, FONT_DISPLAY, "bold", color=rgb("#0C2C63"))
    draw_text(ctx, "*)syarat berlaku", 0, 34, 12, FONT_BODY, "normal", color=rgb("#5A4A12"))
    ctx.restore()

    # ---------- freezer es krim di bawah jendela ----------
    fx0, fx1, fy0, fy1 = 46, 322, 676, 806
    linear(ctx, 0, fy0, 0, fy1, [(0, rgb("#F4F7FB")), (0.5, rgb("#D8E2F0")), (1, rgb("#9FB0CB"))])
    fill_rrect(ctx, fx0, fy0, fx1 - fx0, fy1 - fy0, 10, rgb("#E4EBF5"))
    ctx.save(); linear(ctx, 0, fy0, 0, fy1, [(0, rgb("#F4F7FB")), (0.5, rgb("#D8E2F0")), (1, rgb("#9FB0CB"))]); rrect_path(ctx, fx0, fy0, fx1 - fx0, fy1 - fy0, 10); ctx.fill(); ctx.restore()
    stroke_rrect(ctx, fx0, fy0, fx1 - fx0, fy1 - fy0, 10, rgb("#141C30"), 1, 5)
    # tutup kaca
    fill_rrect(ctx, fx0 + 14, fy0 - 22, fx1 - fx0 - 28, 34, 8, rgb("#13233D"))
    ctx.save(); linear(ctx, fx0, fy0 - 22, fx1, fy0 + 12, [(0, rgb("#9FE8FF")), (0.5, rgb("#4FB8E8")), (1, rgb("#2A7FB8"))]); rrect_path(ctx, fx0 + 20, fy0 - 17, fx1 - fx0 - 40, 24, 6); ctx.fill(); ctx.restore()
    ctx.save(); rrect_path(ctx, fx0 + 20, fy0 - 17, fx1 - fx0 - 40, 24, 6); ctx.clip()
    for i, ox in enumerate((40, 110, 170, 230)):
        ctx.move_to(fx0 + ox, fy0 + 7); ctx.line_to(fx0 + ox + 16, fy0 + 7); ctx.line_to(fx0 + ox + 52, fy0 - 17); ctx.line_to(fx0 + ox + 36, fy0 - 17); ctx.close_path()
        set_col(ctx, rgb("#FFFFFF"), 0.22); ctx.fill()
    ctx.restore()
    # logo pita biru/kuning/merah
    ctx.rectangle(fx0, fy1 - 46, fx1 - fx0, 14); set_col(ctx, rgb("#17418A")); ctx.fill()
    ctx.rectangle(fx0, fy1 - 32, fx1 - fx0, 9); set_col(ctx, rgb("#FFD23F")); ctx.fill()
    ctx.rectangle(fx0, fy1 - 23, fx1 - fx0, 8); set_col(ctx, rgb("#E63946")); ctx.fill()
    draw_text(ctx, "ES KRIM & MINUMAN", (fx0 + fx1) / 2, fy1 - 66, 20, FONT_BODY, "bold", color=rgb("#12305E"))
    # pintu freezer (garis)
    ctx.rectangle(fx0 + 4, fy0 + 30, fx1 - fx0 - 8, 2); set_col(ctx, rgb("#12305E"), 0.25); ctx.fill()
    for hx in (fx0 + 60, fx1 - 60):
        fill_rrect(ctx, hx - 18, fy1 - 130, 36, 8, 4, rgb("#8FA3C2"))

    # ---------- rak-rak ----------
    draw_shelf_unit(ctx, 346, 512, 596, 810, 3, seed=11)
    draw_shelf_unit(ctx, 526, 700, 596, 810, 3, seed=23)

    # ---------- lighting malam: tint dingin + genangan cahaya ----------
    linear(ctx, 0, 0, 0, 810, [(0, (0.06, 0.10, 0.26, 0.22)), (0.55, (0.06, 0.10, 0.26, 0.12)), (1, (0.03, 0.05, 0.16, 0.30))])
    ctx.rectangle(-PAD, -PAD, LW, LH); ctx.fill()
    # glow biru/pink dari jendela ke dinding sekitar
    radial(ctx, wx + ww * 0.5, wy + wh * 0.5, 60, 420, [(0, (0.35, 0.55, 1.0, 0.16)), (1, (0.35, 0.55, 1.0, 0.0))])
    ctx.rectangle(-PAD, -PAD, LW, LH); ctx.fill()
    # genangan cahaya hangat lampu plafon di dinding
    for lx in (150, 394, 638):
        radial(ctx, lx, 330, 20, 420, [(0, (1.0, 0.92, 0.75, 0.12)), (1, (1.0, 0.92, 0.75, 0.0))])
        ctx.rectangle(-PAD, -PAD, LW, LH); ctx.fill()
    # shadow bawah dinding
    linear(ctx, 0, 700, 0, 830, [(0, (0.0, 0.0, 0.06, 0.0)), (1, (0.0, 0.0, 0.06, 0.45))])
    ctx.rectangle(-PAD, 700, LW, 200); ctx.fill()
    return surf


# ------------------------------------------------------------------ FLOOR
def build_floor():
    surf, ctx = new_layer()
    y0 = 790
    linear(ctx, 0, y0, 0, H + PAD, [(0, rgb("#1D2540")), (0.35, rgb("#232D4B")), (1, rgb("#141A2E"))])
    ctx.rectangle(-PAD, y0, LW, LH); ctx.fill()
    # ubin perspektif
    vx, vy = 360, 560
    ctx.save()
    ctx.rectangle(-PAD, y0, LW, LH); ctx.clip()
    rows = [y0 + (H + PAD - y0) * (k / 9.0) ** 1.85 for k in range(10)]
    cols = [-360 + i * 120 for i in range(12)]
    # isi ubin selang-seling
    for j in range(9):
        ya, yb = rows[j], rows[j + 1]
        for i in range(len(cols) - 1):
            xa0 = vx + (cols[i] - vx) * (ya - vy) / (H + PAD - vy)
            xb0 = vx + (cols[i + 1] - vx) * (ya - vy) / (H + PAD - vy)
            xa1 = vx + (cols[i] - vx) * (yb - vy) / (H + PAD - vy)
            xb1 = vx + (cols[i + 1] - vx) * (yb - vy) / (H + PAD - vy)
            ctx.move_to(xa0, ya); ctx.line_to(xb0, ya); ctx.line_to(xb1, yb); ctx.line_to(xa1, yb); ctx.close_path()
            if (i + j) % 2 == 0:
                set_col(ctx, rgb("#FFFFFF"), 0.055 + 0.02 * (j / 9.0))
            else:
                set_col(ctx, rgb("#000000"), 0.10)
            ctx.fill()
    # garis nat
    for i, x in enumerate(cols):
        line(ctx, vx + (x - vx) * (y0 - vy) / (H + PAD - vy), y0, x, H + PAD, rgb("#0A0F1E"), 1.6, 0.35)
    for yy in rows:
        line(ctx, -PAD, yy, W + PAD, yy, rgb("#0A0F1E"), 1.6, 0.35)
    # bayangan di garis horizon (tempat rak berdiri)
    linear(ctx, 0, y0, 0, y0 + 40, [(0, (0.02, 0.03, 0.09, 0.55)), (1, (0.02, 0.03, 0.09, 0.0))])
    ctx.rectangle(-PAD, y0, LW, 44); ctx.fill()
    # refleksi jendela (biru) & lampu (hangat) di lantai
    linear(ctx, 0, y0, 0, 1120, [(0, (0.42, 0.62, 1.0, 0.22)), (0.5, (0.42, 0.62, 1.0, 0.08)), (1, (0.42, 0.62, 1.0, 0.0))])
    ctx.save(); ctx.translate(168, 0); ctx.scale(1.0, 1.0)
    ctx.rectangle(-70, y0, 240, 330); ctx.fill(); ctx.restore()
    linear(ctx, 0, y0, 0, 1050, [(0, (1.0, 0.82, 0.5, 0.10)), (1, (1.0, 0.82, 0.5, 0.0))])
    ctx.rectangle(360, y0, 380, 260); ctx.fill()
    ctx.restore()
    return surf


# ------------------------------------------------------------------ FOREGROUND (blur)
def build_fg():
    surf, ctx = new_layer()
    # konter kiri
    pts = [(-PAD, 1030), (268, 1012), (300, 1040), (300, H + PAD), (-PAD, H + PAD)]
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    linear(ctx, 0, 1000, 0, 1280, [(0, rgb("#1B2540")), (0.4, rgb("#0E1528")), (1, rgb("#070B16"))])
    ctx.fill()
    line(ctx, -PAD, 1030, 268, 1012, rgb("#7E9AD6"), 5, 0.55)
    line(ctx, 268, 1012, 300, 1040, rgb("#3C4E7A"), 5, 0.7)
    # mesin kasir (siluet + layar glow)
    fill_rrect(ctx, -20, 860, 132, 150, 12, rgb("#121A30"))
    stroke_rrect(ctx, -20, 860, 132, 150, 12, rgb("#2B3A5E"), 1, 5)
    fill_rrect(ctx, 6, 880, 80, 44, 6, rgb("#0A2A2A"))
    fill_rrect(ctx, 10, 884, 72, 36, 4, rgb("#2EF2B0"), 0.50)
    for i in range(3):
        fill_rrect(ctx, 16, 892 + i * 8, 30 + i * 10, 4, 2, rgb("#0B4A3C"), 0.55)
    fill_rrect(ctx, 8, 940, 78, 44, 8, rgb("#232F4E"))
    for r in range(3):
        for c in range(4):
            fill_rrect(ctx, 14 + c * 17, 946 + r * 11, 12, 8, 2, rgb("#3C4E7A"), 0.9)
    radial(ctx, 46, 902, 6, 170, [(0, (0.18, 0.95, 0.7, 0.10)), (1, (0.18, 0.95, 0.7, 0.0))])
    ctx.rectangle(-140, 760, 380, 290); ctx.fill()
    # rak snack kecil di atas konter
    for i, (col, h) in enumerate([(rgb("#E63946"), 46), (rgb("#FFD23F"), 38), (rgb("#3B82F6"), 52), (rgb("#06D6A0"), 40)]):
        fill_rrect(ctx, 160 + i * 24, 1006 - h, 20, h, 4, col)
    # tepi rak kanan
    linear(ctx, 668, 0, 740, 0, [(0, rgb("#1B2540")), (1, rgb("#0A0F1E"))])
    ctx.move_to(700, 880); ctx.line_to(760, 850); ctx.line_to(760, H + PAD); ctx.line_to(660, H + PAD); ctx.close_path()
    set_col(ctx, rgb("#121A30")); ctx.fill()
    line(ctx, 700, 880, 660, H + PAD, rgb("#7E9AD6"), 4, 0.5)
    for i in range(6):
        fill_rrect(ctx, 676, 900 + i * 58, 34, 40, 8, shade(rgb(SHELF_PALETTE[i % len(SHELF_PALETTE)]), 0.62, 1), 0.8)
    # dangler gantung atas kiri & kanan
    line(ctx, 92, -PAD, 92, 24, rgb("#0A0F1E"), 5)
    fill_rrect(ctx, 24, 22, 140, 92, 14, rgb("#FFD23F"))
    fill_rrect(ctx, 24, 22, 140, 28, 14, rgb("#E63946"))
    radial(ctx, 92, 70, 4, 190, [(0, (1.0, 0.85, 0.35, 0.20)), (1, (1.0, 0.85, 0.35, 0.0))])
    ctx.rectangle(-100, -40, 400, 300); ctx.fill()
    line(ctx, 628, -PAD, 628, 30, rgb("#0A0F1E"), 5)
    fill_rrect(ctx, 560, 28, 138, 86, 14, rgb("#17418A"))
    fill_rrect(ctx, 560, 28, 138, 26, 14, rgb("#FFD23F"))
    return blur_surface(surf, 4.2)


# ------------------------------------------------------------------ FIREWORKS
def make_bursts(tl):
    mt = tl["midnight_t"]
    b = [
        (4.2, 150, 330, "#FFD34D", 26, 70, 1), (10.5, 240, 300, "#FF5DA2", 30, 82, 2), (10.78, 112, 360, "#5CE1FF", 24, 60, 3),
        (15.9, 170, 318, "#9DFF6A", 28, 76, 4), (20.9, 228, 350, "#FF8A3D", 30, 78, 5),
        (23.5, 96, 372, "#5CE1FF", 22, 56, 6),
        (mt, 186, 318, "#FFD34D", 48, 132, 7), (mt + 0.12, 104, 404, "#FF5DA2", 38, 96, 8), (mt + 0.24, 268, 392, "#5CE1FF", 38, 100, 9),
        (mt + 0.5, 150, 296, "#B388FF", 34, 110, 10), (mt + 0.78, 236, 330, "#9DFF6A", 34, 104, 11), (mt + 3.1, 208, 338, "#FFD34D", 26, 70, 12),
        (44.6, 140, 340, "#5CE1FF", 24, 70, 13), (47.6, 236, 316, "#FF5DA2", 26, 74, 14), (51.6, 176, 348, "#FFD34D", 28, 78, 15),
        (55.1, 228, 332, "#FF8A3D", 26, 72, 16), (58.15, 150, 326, "#FFD34D", 30, 82, 17), (58.65, 244, 306, "#FF5DA2", 26, 76, 18),
    ]
    out = []
    for (t0, x, y, col, n, R, seed) in b:
        rnd = random.Random(seed * 97 + 13)
        parts = []
        for j in range(n):
            ang = 2 * math.pi * j / n + rnd.uniform(-0.12, 0.12)
            sp = R * rnd.uniform(0.62, 1.0)
            parts.append((ang, sp, rnd.uniform(0.7, 1.3), rnd.uniform(1.3, 2.6)))
        out.append({"t": t0, "x": x, "y": y, "col": rx_color(col), "parts": parts, "R": R})
    return out


def rx_color(hx):
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16) / 255.0, int(hx[2:4], 16) / 255.0, int(hx[4:6], 16) / 255.0)


def draw_burst(ctx, b, t, strength=1.0):
    dt = t - b["t"]
    life = 1.5 + b["R"] / 160.0
    if dt < 0 or dt > life:
        return
    cx, cy = b["x"], b["y"]
    k = 2.4
    col = b["col"]
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    # kilat awal
    if dt < 0.22:
        f = (1 - dt / 0.22) ** 2
        radial(ctx, cx, cy, 2, b["R"] * 1.5, [(0, (1.0, 0.97, 0.85, 0.95 * f * strength)), (0.35, (col[0], col[1], col[2], 0.55 * f * strength)), (1, (col[0], col[1], col[2], 0.0))])
        ctx.arc(cx, cy, b["R"] * 1.5, 0, 2 * math.pi); ctx.fill()
    fade = clamp(1 - dt / life) ** 1.3
    for (ang, sp, size, life_m) in b["parts"]:
        d = sp * (1 - math.exp(-k * dt))
        px = cx + math.cos(ang) * d
        py = cy + math.sin(ang) * d + 22 * dt * dt
        a = fade * life_m
        tail_d = d * 0.88
        tx = cx + math.cos(ang) * tail_d
        ty = cy + math.sin(ang) * tail_d + 22 * (dt * 0.88) ** 2
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        line(ctx, tx, ty, px, py, (col[0], col[1], col[2], 0.55 * a * strength), size * 1.5)
        circle(ctx, px, py, size * (0.7 + 0.5 * fade), (1.0, 0.98, 0.9, min(1.0, a * 1.1 * strength)))
        circle(ctx, px, py, size * 2.8, (col[0], col[1], col[2], 0.22 * a * strength))
    ctx.restore()


def draw_fireworks(ctx, bursts, t):
    # hanya gambar yang aktif; potong ke jendela (koordinat dunia)
    wx, wy, ww, wh = WIN
    ctx.save()
    ctx.rectangle(wx + 6, wy + 6, ww - 12, wh - 12)
    ctx.clip()
    for b in bursts:
        if b["t"] - 0.05 <= t <= b["t"] + 2.6:
            draw_burst(ctx, b, t)
    ctx.restore()


# ------------------------------------------------------------------ BUNTING
FLAG_COLS = [rgb("#FF4757"), rgb("#FFD23F"), rgb("#2ED573"), rgb("#3B82F6"), rgb("#FF6BCB"), rgb("#FF9F1A")]


def draw_bunting(ctx, t, x0, y0, x1, y1, sag, n, phase=0.0, flag_w=30, flag_h=34, alpha=1.0):
    def pt(u):
        return (lerp(x0, x1, u), lerp(y0, y1, u) + sag * 4 * u * (1 - u))
    # tali
    ctx.save()
    ctx.set_line_width(2.6)
    set_col(ctx, rgb("#2A2238"), 0.9 * alpha)
    ctx.move_to(x0, y0)
    for i in range(1, 21):
        p = pt(i / 20.0)
        ctx.line_to(*p)
    ctx.stroke()
    for i in range(n):
        u = (i + 0.5) / n
        px, py = pt(u)
        sway = math.sin(t * 2.2 + i * 0.7 + phase) * 0.14
        col = FLAG_COLS[(i + int(phase * 3)) % len(FLAG_COLS)]
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(sway)
        ctx.move_to(-flag_w / 2, 0)
        ctx.line_to(flag_w / 2, 0)
        ctx.line_to(0, flag_h)
        ctx.close_path()
        ctx.save(); ctx.clip()
        set_col(ctx, col, alpha)
        ctx.paint()
        # highlight & bayangan lipatan
        ctx.move_to(-flag_w / 2, 0); ctx.line_to(0, 0); ctx.line_to(0, flag_h); ctx.close_path()
        set_col(ctx, rgb("#FFFFFF"), 0.16 * alpha); ctx.fill()
        ctx.move_to(flag_w / 2, 0); ctx.line_to(0, 0); ctx.line_to(0, flag_h); ctx.close_path()
        set_col(ctx, rgb("#000000"), 0.14 * alpha); ctx.fill()
        ctx.restore()
        ctx.move_to(-flag_w / 2, 0); ctx.line_to(flag_w / 2, 0); ctx.line_to(0, flag_h); ctx.close_path()
        set_col(ctx, rgb("#0A1020"), 0.55 * alpha); ctx.set_line_width(2.2); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
        ctx.restore()
    ctx.restore()


# ------------------------------------------------------------------ JAM (live)
def clock_seconds_at(t, tl):
    mt = tl["midnight_t"]
    if t < mt:
        return max(0.0, (mt - t) * 2.4)
    return -(t - mt) * 1.0


def draw_clock_live(ctx, t, tl):
    cx, cy, cr = 566, 300, 56
    k = 2.4 if t < tl["midnight_t"] else 1.0
    # sudut jarum (0 = jam 12, searah jarum jam)
    mt = tl["midnight_t"]
    if t < mt:
        rem = (mt - t) * k
        sec_total = 12 * 3600 - rem
    else:
        sec_total = (t - mt) * k
    sec_a = (sec_total % 60) / 60.0 * 2 * math.pi
    min_a = (sec_total / 60.0) % 60 / 60.0 * 2 * math.pi
    hr_a = (sec_total / 3600.0) % 12 / 12.0 * 2 * math.pi
    # jarum jam
    line(ctx, cx, cy, cx + math.sin(hr_a) * 28, cy - math.cos(hr_a) * 28, rgb("#16203A"), 7)
    line(ctx, cx, cy, cx + math.sin(min_a) * 40, cy - math.cos(min_a) * 40, rgb("#16203A"), 5)
    line(ctx, cx, cy, cx + math.sin(sec_a) * 45, cy - math.cos(sec_a) * 45, rgb("#E63946"), 2.6)
    circle(ctx, cx, cy, 5.5, rgb("#16203A"))
    circle(ctx, cx, cy, 2.4, rgb("#E63946"))
    # kedip ring saat < 12 dtk simulasi menuju tengah malam
    if t < mt and (mt - t) < 5.0:
        ph = (t * 4) % 1.0
        ring(ctx, cx, cy, cr + 10 + ph * 16, rgb("#FFD23F"), (1 - ph) * 0.8, 5)
    if 0 <= t - mt < 1.2:
        f = 1 - (t - mt) / 1.2
        radial(ctx, cx, cy, cr, cr + 60 + 80 * (1 - f), [(0, (1.0, 0.95, 0.7, 0.55 * f)), (1, (1.0, 0.9, 0.6, 0.0))])
        ctx.arc(cx, cy, cr + 140, 0, 2 * math.pi); ctx.fill()
    # jam digital
    hh = int(sec_total // 3600) % 24
    mm = int((sec_total % 3600) // 60)
    ss = int(sec_total % 60)
    if t < mt and rem < 60:
        pass
    txt = f"{hh:02d}:{mm:02d}:{ss:02d}"
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_ADD)
    draw_text(ctx, txt, cx, cy + cr + 38, 24, FONT_COND, "bold", color=rgb("#FF4D4D"), alpha=0.5, letter_space=1.5)
    ctx.restore()
    draw_text(ctx, txt, cx, cy + cr + 37, 24, FONT_COND, "bold", color=rgb("#FF5A5A"), alpha=0.95, letter_space=1.5)
