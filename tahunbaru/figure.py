# -*- coding: utf-8 -*-
"""figure.py — rig stickman 2.5D (3 karakter), pose, ekspresi, koreografi."""
import math

import cairocffi as cairo

from gfx import (clamp, lerp, smooth, ease_out, seg, rgb, mixc, shade, set_col, circle, ring, line, ik, linear,
                 fill_rrect, stroke_rrect, rrect_path, radial, FONT_BODY, draw_text)

GROUND_Y = 1008
OUTLINE = rgb("#0A1020")
SKIN_L, SKIN_M, SKIN_D = rgb("#FFE2C6"), rgb("#F4C095"), rgb("#D79A6C")

CHARS = {
    "Acil":  {"x": 368, "s": 1.00, "dir": -1, "phase": 0.0,
              "main": rgb("#3B82F6"), "dark": rgb("#1D4ED8"), "light": rgb("#A5CDFF"),
              "hair": rgb("#10182E"), "label": "ACIL"},
    "Neng":  {"x": 170, "s": 0.90, "dir": +1, "phase": 1.9,
              "main": rgb("#F43F5E"), "dark": rgb("#BE123C"), "light": rgb("#FFB3C1"),
              "hair": rgb("#2B1B22"), "label": "NENG"},
    "Bagus": {"x": 566, "s": 1.06, "dir": -1, "phase": 3.3,
              "main": rgb("#FB923C"), "dark": rgb("#C2410C"), "light": rgb("#FFD0A1"),
              "hair": rgb("#241A14"), "label": "BAGUS"},
}

# ---------------- pose library ----------------
# Koordinat lokal: origin = titik pijak, +x = arah hadap, y negatif = ke atas.
POSES = {
    "idle":        dict(lean=-1, head=0, hipx=0, crouch=0, hL=(-34, -158), hR=(36, -160), fL=(-24, 0), fR=(24, 0), expr="neutral", phone=None),
    "deadpan":     dict(lean=0, head=2, hipx=0, crouch=0, hL=(-36, -160), hR=(38, -162), fL=(-24, 0), fR=(24, 0), expr="deadpan", phone=None),
    "smirk":       dict(lean=1, head=3, hipx=0, crouch=0, hL=(-36, -160), hR=(38, -162), fL=(-24, 0), fR=(24, 0), expr="smirk", phone=None),
    "complain":    dict(lean=7, head=-3, hipx=0, crouch=0, hL=(-64, -238), hR=(66, -232), fL=(-26, 0), fR=(26, 0), expr="complain", phone=None),
    "complain2":   dict(lean=10, head=2, hipx=0, crouch=0, hL=(-34, -170), hR=(72, -206), fL=(-26, 0), fR=(26, 0), expr="complain", phone=None),
    "explain":     dict(lean=3, head=0, hipx=0, crouch=0, hL=(-32, -164), hR=(68, -214), fL=(-24, 0), fR=(24, 0), expr="talk", phone=None),
    "shrug":       dict(lean=-2, head=-4, hipx=0, crouch=0, hL=(-66, -214), hR=(68, -212), fL=(-24, 0), fR=(24, 0), expr="neutral", phone=None),
    "pray":        dict(lean=2, head=8, hipx=0, crouch=0, hL=(-3, -234), hR=(4, -236), fL=(-22, 0), fR=(22, 0), expr="pray", phone=None),
    "pray_loud":   dict(lean=-2, head=-10, hipx=0, crouch=0, hL=(-22, -262), hR=(22, -264), fL=(-26, 0), fR=(26, 0), expr="shout", phone=None),
    "cheer":       dict(lean=-4, head=-6, hipx=0, crouch=0, hL=(-70, -292), hR=(72, -290), fL=(-28, 0), fR=(28, 0), expr="grin", phone=None),
    "shock":       dict(lean=-7, head=-5, hipx=0, crouch=0, hL=(-74, -252), hR=(74, -254), fL=(-30, 0), fR=(26, 0), expr="shock", phone=None),
    "point_clock": dict(lean=-4, head=-12, hipx=0, crouch=0, hL=(-34, -162), hR=(58, -336), fL=(-24, 0), fR=(24, 0), expr="shock", phone=None),
    "phone_look":  dict(lean=10, head=15, hipx=0, crouch=0, hL=(-30, -170), hR=(26, -204), fL=(-24, 0), fR=(24, 0), expr="neutral", phone=(-28, "front")),
    "phone_show":  dict(lean=6, head=4, hipx=0, crouch=0, hL=(-30, -170), hR=(54, -216), fL=(-24, 0), fR=(24, 0), expr="talk", phone=(-10, "front")),
    "lean_look":   dict(lean=12, head=8, hipx=0, crouch=0, hL=(-34, -162), hR=(48, -206), fL=(-24, 0), fR=(24, 0), expr="neutral", phone=None),
    "hands_hips":  dict(lean=0, head=2, hipx=0, crouch=0, hL=(-46, -160), hR=(48, -160), fL=(-26, 0), fR=(26, 0), expr="smirk", phone=None),
    "facepalm":    dict(lean=4, head=10, hipx=0, crouch=0, hL=(-34, -158), hR=(12, -288), fL=(-24, 0), fR=(24, 0), expr="deadpan", phone=None),
    "slump":       dict(lean=-2, head=9, hipx=0, crouch=8, hL=(-30, -148), hR=(32, -150), fL=(-24, 0), fR=(24, 0), expr="sad", phone=None),
    "relaxed":     dict(lean=-3, head=0, hipx=0, crouch=0, hL=(-32, -152), hR=(34, -154), fL=(-26, 0), fR=(24, 0), expr="smile", phone=None),
    "thumb_up":    dict(lean=-2, head=-2, hipx=0, crouch=0, hL=(-34, -158), hR=(58, -226), fL=(-24, 0), fR=(24, 0), expr="grin", phone=None),
    "sarcastic":   dict(lean=-3, head=-3, hipx=0, crouch=0, hL=(-38, -160), hR=(76, -238), fL=(-26, 0), fR=(24, 0), expr="smirk", phone=None),
    "blank":       dict(lean=0, head=0, hipx=0, crouch=0, hL=(-34, -158), hR=(36, -160), fL=(-24, 0), fR=(24, 0), expr="blank", phone=None),
    "laughA":      dict(lean=-6, head=-8, hipx=0, crouch=2, hL=(-40, -176), hR=(62, -246), fL=(-26, 0), fR=(26, 0), expr="laugh", phone=None),
    "laughB":      dict(lean=5, head=-4, hipx=0, crouch=4, hL=(-54, -236), hR=(36, -176), fL=(-26, 0), fR=(26, 0), expr="laugh", phone=None),
}

EXPR = {
    "neutral": dict(brow=0.0, brow_y=0, eye=1.0, mouth="flat_smile"),
    "talk":    dict(brow=0.0, brow_y=-1, eye=1.0, mouth="open"),
    "smile":   dict(brow=0.0, brow_y=-1, eye=0.90, mouth="smile"),
    "grin":    dict(brow=0.0, brow_y=-2, eye=0.95, mouth="grin"),
    "laugh":   dict(brow=-1.0, brow_y=-2, eye=0.0, mouth="laugh"),
    "complain": dict(brow=-2.2, brow_y=0, eye=1.0, mouth="wavy"),
    "shock":   dict(brow=0.0, brow_y=-4, eye=1.25, mouth="o"),
    "deadpan": dict(brow=0.0, brow_y=2, eye=0.70, mouth="flat"),
    "smirk":   dict(brow=-1.4, brow_y=1, eye=0.85, mouth="smirk"),
    "sad":     dict(brow=-2.2, brow_y=1, eye=0.95, mouth="frown"),
    "pray":    dict(brow=-0.5, brow_y=-1, eye=0.0, mouth="smile"),
    "shout":   dict(brow=1.4, brow_y=-2, eye=0.90, mouth="open_wide"),
    "blank":   dict(brow=0.0, brow_y=-1, eye=1.15, mouth="flat"),
}

FALLBACK = POSES["idle"]


def blend_pose(a, b, k):
    out = {}
    for key in ("lean", "head", "hipx", "crouch"):
        out[key] = lerp(a[key], b[key], k)
    for key in ("hL", "hR", "fL", "fR"):
        out[key] = (lerp(a[key][0], b[key][0], k), lerp(a[key][1], b[key][1], k))
    out["expr"] = b["expr"] if k >= 0.5 else a["expr"]
    out["phone"] = b["phone"] if k >= 0.5 else a["phone"]
    return out


def pose_at(cues, t):
    """cues: [(t, pose_name, dir), ...] terurut."""
    cur = cues[0]
    for c in cues:
        if c[0] <= t:
            cur = c
        else:
            break
    idx = cues.index(cur)
    prev = cues[max(0, idx - 1)]
    k = 1.0 if idx == 0 else smooth((t - cur[0]) / 0.26)
    a = POSES.get(prev[1], FALLBACK)
    b = POSES.get(cur[1], FALLBACK)
    p = blend_pose(a, b, k)
    # arah hadap: ganti cepat (0.14s) tanpa interpolasi x (cuma visual flip)
    p["dir"] = cur[2]
    return p


# ---------------- koreografi ----------------
def build_cues(tl):
    B = {b["id"]: b for b in tl["beats"]}
    def T(i, off=0.0):
        return round(B[i]["t0"] + off, 3)
    def E(i, off=0.0):
        return round(B[i]["t1"] + off, 3)
    mt = tl["midnight_t"]
    s3 = tl["scene3_t0"]
    tamat = tl["tamat_t"]

    acil = [
        (0.0, "idle", -1),
        (T("l01") - 0.15, "complain", -1),
        (T("l01", 1.9), "complain2", -1),
        (T("l01", 3.0), "explain", -1),
        (T("l02") - 0.1, "deadpan", -1),
        (T("l02", 1.6), "slump", -1),
        (T("l02", 4.4), "deadpan", -1),
        (T("l03") - 0.1, "idle", 1),
        (T("l03", 2.2), "smirk", 1),
        (T("l04") - 0.12, "complain", 1),
        (T("l05") - 0.1, "deadpan", 1),
        (T("l05", 1.5), "facepalm", 1),
        (T("l06") - 0.1, "idle", 1),
        (T("l06", 0.5), "shock", 1),
        (T("l07") - 0.12, "cheer", -1),
        (T("l07", 1.3), "explain", -1),
        (T("l07", 3.1), "pray", -1),
        (mt - 0.25, "cheer", -1),
        (mt + 0.9, "pray", -1),
        (T("l08", 3.2), "cheer", -1),
        (T("l09") - 0.1, "idle", 1),
        (T("l09", 0.55), "shrug", 1),
        (s3 + 0.3, "shock", -1),
        (s3 + 0.75, "phone_look", -1),
        (T("l10") - 0.1, "phone_show", -1),
        (T("l11") - 0.1, "phone_look", -1),
        (T("l12") - 0.1, "phone_look", -1),
        (T("l12", 1.15), "phone_show", -1),
        (E("l12") + 0.15, "slump", -1),
        (T("l13") - 0.15, "idle", 1),
        (T("l13", 0.7), "deadpan", 1),
        (T("l14") - 0.1, "deadpan", -1),
        (T("l15") - 0.12, "sarcastic", 1),
        (T("l15", 0.65), "explain", 1),
        (tamat, "laughA", 1),
    ]
    neng = [
        (0.0, "idle", 1),
        (T("l01") - 0.1, "deadpan", 1),
        (T("l01", 2.2), "smirk", 1),
        (T("l02") - 0.12, "explain", 1),
        (T("l02", 2.9), "hands_hips", 1),
        (T("l02", 4.6), "explain", 1),
        (T("l03") - 0.1, "deadpan", 1),
        (T("l04") - 0.1, "idle", 1),
        (T("l05") - 0.1, "smirk", 1),
        (T("l05", 1.6), "facepalm", 1),
        (T("l06") - 0.25, "point_clock", 1),
        (T("l06", 2.55), "shock", 1),
        (T("l07") - 0.1, "idle", 1),
        (T("l08") - 0.1, "pray", 1),
        (mt - 0.2, "cheer", 1),
        (T("l09") - 0.15, "pray_loud", 1),
        (E("l09") + 0.05, "hands_hips", 1),
        (s3 + 0.35, "lean_look", 1),
        (s3 + 0.95, "shock", 1),
        (T("l10") - 0.1, "lean_look", 1),
        (T("l11") - 0.12, "explain", 1),
        (T("l11", 0.8), "lean_look", 1),
        (T("l12") - 0.1, "lean_look", 1),
        (T("l12", 1.5), "shock", 1),
        (T("l13") - 0.15, "deadpan", 1),
        (T("l13", 0.9), "hands_hips", 1),
        (T("l14") - 0.12, "hands_hips", 1),
        (T("l14", 0.55), "sarcastic", 1),
        (T("l15") - 0.1, "deadpan", 1),
        (T("l15", 0.9), "facepalm", 1),
        (tamat, "laughA", 1),
    ]
    bagus = [
        (0.0, "relaxed", -1),
        (T("l01") - 0.1, "idle", -1),
        (T("l01", 2.1), "smirk", -1),
        (T("l02") - 0.1, "idle", -1),
        (T("l02", 3.8), "relaxed", -1),
        (T("l03") - 0.12, "explain", -1),
        (T("l03", 1.2), "shrug", -1),
        (T("l04") - 0.1, "relaxed", -1),
        (T("l05") - 0.12, "explain", -1),
        (T("l05", 0.75), "smirk", -1),
        (T("l05", 1.55), "thumb_up", -1),
        (T("l06") - 0.1, "idle", -1),
        (T("l06", 0.55), "point_clock", 1),
        (T("l06", 1.7), "relaxed", -1),
        (T("l07") - 0.1, "relaxed", -1),
        (T("l08") - 0.12, "pray", -1),
        (mt - 0.22, "cheer", -1),
        (mt + 0.95, "pray", -1),
        (T("l08", 3.3), "cheer", -1),
        (E("l08") + 0.05, "pray", -1),
        (T("l09") - 0.1, "cheer", -1),
        (T("l09", 0.85), "relaxed", -1),
        (s3 + 0.35, "relaxed", -1),
        (T("l10") - 0.1, "idle", -1),
        (T("l11") - 0.1, "idle", -1),
        (T("l12") - 0.1, "idle", -1),
        (T("l12", 1.0), "blank", -1),
        (E("l12") + 0.02, "blank", -1),
        (E("l12") + 0.95, "relaxed", -1),
        (T("l13") - 0.12, "explain", -1),
        (T("l13", 1.15), "thumb_up", -1),
        (T("l14") - 0.1, "relaxed", -1),
        (T("l14", 0.75), "shrug", -1),
        (T("l15") - 0.1, "idle", -1),
        (T("l15", 0.75), "shrug", -1),
        (tamat, "laughA", -1),
    ]

    # ending: ganti laughA/laughB tiap 0.34 dtk (ketawa menggeleng)
    def add_laugh_flip(cues, shift):
        t = tamat + 0.34
        i = 0
        while t < tl["total"]:
            cues.append((round(t + shift, 3), "laughB" if i % 2 == 0 else "laughA", cues[-1][2]))
            t += 0.34
            i += 1
        cues.sort(key=lambda c: c[0])
        return cues

    return {"Acil": add_laugh_flip(acil, 0.0), "Neng": add_laugh_flip(neng, 0.07), "Bagus": add_laugh_flip(bagus, 0.13)}


# ---------------- gambar ----------------
def _limb(ctx, pts, w, col, hi, dirn, alpha=1.0, outline=OUTLINE, ow=6.5):
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    set_col(ctx, outline, alpha)
    ctx.set_line_width(w + ow)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()
    set_col(ctx, col, alpha)
    ctx.set_line_width(w)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()
    # highlight tipis (offset ke arah cahaya: kiri-atas di layar)
    set_col(ctx, hi, alpha * 0.55)
    ctx.set_line_width(max(1.5, w * 0.28))
    dx, dy = 1.3 * dirn, -1.7
    ctx.move_to(pts[0][0] + dx, pts[0][1] + dy)
    for p in pts[1:]:
        ctx.line_to(p[0] + dx, p[1] + dy)
    ctx.stroke()
    ctx.restore()


def draw_phone(ctx, x, y, ang, glow=1.0, screen=True):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(ang)
    # glow
    radial(ctx, 0, 0, 2, 52, [(0, (0.45, 0.85, 1.0, 0.42 * glow)), (1, (0.45, 0.85, 1.0, 0.0))])
    ctx.rectangle(-52, -52, 104, 104)
    ctx.fill()
    fill_rrect(ctx, -15, -26, 30, 52, 6, rgb("#0C1222"))
    stroke_rrect(ctx, -15, -26, 30, 52, 6, rgb("#33415E"), 1.0, 2)
    if screen:
        fill_rrect(ctx, -12, -22, 24, 42, 3, rgb("#9EE8FF"))
        fill_rrect(ctx, -9, -18, 18, 6, 2, rgb("#1F9D55"))
        fill_rrect(ctx, -9, -9, 14, 3, 1.5, rgb("#0F3D5C"), 0.7)
        fill_rrect(ctx, -9, -3, 17, 3, 1.5, rgb("#0F3D5C"), 0.55)
        fill_rrect(ctx, -9, 3, 11, 3, 1.5, rgb("#0F3D5C"), 0.55)
    ctx.restore()


def draw_face(ctx, head_r, expr_name, mouth_open, t, phase, blink_on, look_x=1.5):
    ex = EXPR.get(expr_name, EXPR["neutral"])
    k = head_r / 40.0
    # mata
    for i, ex_x in enumerate((7.5, 24.0)):
        ey = -3.5
        es = ex["eye"] * (0.14 if blink_on else 1.0)
        if es <= 0.02:
            # mata tertutup: lengkung senyum ^
            ctx.save()
            ctx.set_line_width(4.2 * k)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            set_col(ctx, rgb("#20263A"))
            ctx.move_to((ex_x - 6.2) * k, (ey + 2.0) * k)
            ctx.curve_to((ex_x - 2.5) * k, (ey - 5.5) * k, (ex_x + 2.5) * k, (ey - 5.5) * k, (ex_x + 6.2) * k, (ey + 2.0) * k)
            ctx.stroke()
            ctx.restore()
        else:
            ctx.save()
            ctx.translate(ex_x * k, ey * k)
            ctx.scale(1.0, es)
            ctx.new_sub_path(); ctx.arc(0, 0, 5.6 * k, 0, 2 * math.pi)
            set_col(ctx, rgb("#FFFFFF")); ctx.fill()
            ctx.new_sub_path(); ctx.arc(look_x * k, 0.6 * k, 2.9 * k, 0, 2 * math.pi)
            set_col(ctx, rgb("#161C2E")); ctx.fill()
            ctx.new_sub_path(); ctx.arc(look_x * k + 0.9 * k, -0.6 * k, 0.95 * k, 0, 2 * math.pi)
            set_col(ctx, rgb("#FFFFFF")); ctx.fill()
            ctx.restore()
        # alis
        b = ex["brow"]; by = ex["brow_y"] - 13.5
        inner_x = ex_x + (5.6 if i == 0 else -5.6)
        outer_x = ex_x + (-5.2 if i == 0 else 5.2)
        ctx.save()
        ctx.set_line_width(3.8 * k)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        set_col(ctx, rgb("#1A2033"))
        ctx.move_to(inner_x * k, (by + b * 1.9) * k)
        ctx.line_to(outer_x * k, (by - b * 1.9) * k)
        ctx.stroke()
        ctx.restore()
    # pipi (khusus cewek ditambah blush di draw_char)
    # mulut
    mx, my = 17.0 * k, 15.5 * k
    m = ex["mouth"]
    ctx.save()
    ctx.translate(mx, my)
    ctx.scale(k, k)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    dark = rgb("#4A1420")
    if m == "open":
        o = mouth_open
        h = 2.5 + 13.5 * o
        ctx.save(); ctx.scale(1, max(0.05, h / 9.0))
        ctx.new_sub_path(); ctx.arc(0, 0, 9.0, 0, 2 * math.pi); set_col(ctx, dark); ctx.fill()
        if o > 0.42:
            ctx.new_sub_path(); ctx.arc(0, 3.5, 5.2, 0, 2 * math.pi); set_col(ctx, rgb("#D9526B")); ctx.fill()
        ctx.restore()
        if o > 0.55:
            fill_rrect(ctx, -6.0, -2.5 - 11.0 * o, 12.0, 3.0, 1.2, rgb("#FFF7EE"))
    elif m == "open_wide":
        o = max(0.55, mouth_open)
        ctx.save(); ctx.scale(1, max(0.2, (5 + 15 * o) / 10.0))
        ctx.new_sub_path(); ctx.arc(0, 0, 10.5, 0, 2 * math.pi); set_col(ctx, dark); ctx.fill()
        ctx.new_sub_path(); ctx.arc(0, 4.0, 6.2, 0, 2 * math.pi); set_col(ctx, rgb("#D9526B")); ctx.fill()
        ctx.restore()
        fill_rrect(ctx, -7.0, -3.0 - 12.0 * o, 14.0, 3.2, 1.2, rgb("#FFF7EE"))
    elif m == "smile":
        ctx.set_line_width(4.0); set_col(ctx, dark)
        ctx.move_to(-9.5, -3.0); ctx.curve_to(-4.5, 6.5, 4.5, 6.5, 9.5, -3.0); ctx.stroke()
    elif m == "flat_smile":
        ctx.set_line_width(4.0); set_col(ctx, dark)
        ctx.move_to(-7.5, 0.5); ctx.curve_to(-2.5, 4.8, 3.5, 4.8, 8.5, 0.0); ctx.stroke()
    elif m == "flat":
        ctx.set_line_width(4.0); set_col(ctx, dark)
        ctx.move_to(-7.5, 1.5); ctx.line_to(8.0, 1.5); ctx.stroke()
    elif m == "frown":
        ctx.set_line_width(4.0); set_col(ctx, dark)
        ctx.move_to(-8.5, 4.0); ctx.curve_to(-3.5, -4.0, 3.5, -4.0, 8.5, 4.0); ctx.stroke()
    elif m == "wavy":
        ctx.set_line_width(3.8); set_col(ctx, dark)
        ctx.move_to(-9.0, 2.5)
        ctx.curve_to(-6.0, -3.5, -3.0, -3.5, 0.0, 2.0)
        ctx.curve_to(3.0, 6.5, 6.0, 6.0, 9.2, 0.5)
        ctx.stroke()
    elif m == "smirk":
        ctx.set_line_width(4.0); set_col(ctx, dark)
        ctx.move_to(-6.5, 2.5); ctx.curve_to(0.0, 5.0, 6.0, 3.5, 9.5, -2.8); ctx.stroke()
    elif m == "grin":
        ctx.move_to(-9.5, -2.0); ctx.line_to(9.5, -2.0)
        ctx.curve_to(8.5, 9.0, -8.0, 9.0, -9.5, -2.0); ctx.close_path()
        set_col(ctx, dark); ctx.fill()
        fill_rrect(ctx, -6.5, -2.0, 13.0, 3.4, 1.2, rgb("#FFF7EE"))
        ctx.new_sub_path(); ctx.arc(0.5, 6.2, 4.2, 0, 2 * math.pi); set_col(ctx, rgb("#D9526B")); ctx.fill()
    elif m == "laugh":
        o = 0.75 + 0.25 * abs(math.sin(t * 11.0 + phase))
        ctx.save(); ctx.scale(1, o)
        ctx.move_to(-11.0, -4.0); ctx.line_to(11.0, -4.0)
        ctx.curve_to(10.0, 14.0, -10.0, 14.0, -11.0, -4.0); ctx.close_path()
        set_col(ctx, dark); ctx.fill()
        fill_rrect(ctx, -7.5, -4.0, 15.0, 3.6, 1.2, rgb("#FFF7EE"))
        ctx.new_sub_path(); ctx.arc(0.5, 8.5, 5.2, 0, 2 * math.pi); set_col(ctx, rgb("#E06077")); ctx.fill()
        ctx.restore()
    elif m == "o":
        ctx.new_sub_path(); ctx.arc(0, 1.5, 6.2, 0, 2 * math.pi); set_col(ctx, dark); ctx.fill()
        ctx.new_sub_path(); ctx.arc(0, 1.5, 6.2, 0, 2 * math.pi); set_col(ctx, dark); ctx.fill()
    ctx.restore()


def draw_char(ctx, who, t, pose, env, opts=None):
    opts = opts or {}
    ch = CHARS[who]
    s = ch["s"]
    dirn = pose.get("dir", ch["dir"])
    gx, gy = ch["x"], GROUND_Y
    gx += opts.get("dx", 0.0)
    phase = ch["phase"]
    lean = pose["lean"] + opts.get("lean_add", 0.0)
    head_t = pose["head"] + opts.get("head_add", 0.0)
    crouch = pose["crouch"] + opts.get("crouch_add", 0.0)
    hipx = pose["hipx"]
    hL, hR = pose["hL"], pose["hR"]
    fL, fR = pose["fL"], pose["fR"]
    expr = opts.get("expr", pose["expr"])
    mouth_open = opts.get("mouth_open", 0.0)
    alpha = opts.get("alpha", 1.0)

    # --- gerak prosedural ---
    # napas
    crouch += 1.0 * math.sin(t * 2.1 + phase)
    if env > 0.02:
        # bicara: tangan kanan mengayun, kepala mengangguk, badan condong
        w = math.sin(t * 2 * math.pi * 2.9 + phase)
        w2 = math.sin(t * 2 * math.pi * 4.3 + phase * 1.7)
        hR = (hR[0] + 7.0 * env * w, hR[1] - 8.0 * env * (0.5 + 0.5 * w2))
        hL = (hL[0] - 3.0 * env * w2, hL[1] - 3.0 * env * (0.5 + 0.5 * w))
        lean += 1.6 * env * math.sin(t * 2 * math.pi * 2.1 + phase)
        head_t += 2.8 * env * math.sin(t * 2 * math.pi * 3.4 + phase + 0.8)
        crouch += 1.4 * env * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 3.1 + phase))
    if expr == "laugh":
        crouch += 3.4 * abs(math.sin(t * 2 * math.pi * 3.6 + phase))
        head_t += 4.0 * math.sin(t * 2 * math.pi * 3.6 + phase)
        lean += 2.2 * math.sin(t * 2 * math.pi * 1.8 + phase * 0.5)

    ctx.save()
    ctx.translate(gx, gy)
    ctx.scale(dirn * s, s)
    if alpha < 1.0:
        ctx.push_group()

    # bayangan lantai (elips radial)
    ctx.save()
    ctx.translate(0, 6)
    ctx.scale(1.0, 0.24)
    radial(ctx, 0, 0, 4, 108, [(0, (0.02, 0.03, 0.08, 0.50)), (0.55, (0.02, 0.03, 0.08, 0.28)), (1, (0.02, 0.03, 0.08, 0.0))])
    ctx.arc(0, 0, 110, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()

    hr = 40.0
    hip = (hipx, -132.0 + crouch)
    th = math.radians(lean)
    tv = (math.sin(th), -math.cos(th))         # arah torso (ke atas)
    neck = (hip[0] + 138 * tv[0], hip[1] + 138 * tv[1])
    sh = (hip[0] + 116 * tv[0], hip[1] + 116 * tv[1])
    ha = th * 0.55 + math.radians(head_t)
    hv = (math.sin(ha), -math.cos(ha))
    head = (neck[0] + (hr + 9) * hv[0], neck[1] + (hr + 9) * hv[1])

    # IK
    kL = ik(hip[0], hip[1], fL[0], fL[1], 70, 70, (1.0, -0.2))
    kR = ik(hip[0], hip[1], fR[0], fR[1], 70, 70, (1.0, -0.2))
    eL = ik(sh[0], sh[1], hL[0], hL[1], 56, 54, (-0.55, 0.85))
    eR = ik(sh[0], sh[1], hR[0], hR[1], 56, 54, (-0.55, 0.85))

    main, dark, light = ch["main"], ch["dark"], ch["light"]

    # kaki jauh
    _limb(ctx, [hip, kL, fL], 15, shade(dark, 0.85, 1), light, dirn)
    _limb(ctx, [(fL[0] - 6, fL[1] - 1), (fL[0] + 14, fL[1] - 2)], 13, shade(dark, 0.7, 1), light, dirn)
    # tangan jauh
    _limb(ctx, [sh, eL, hL], 13, shade(dark, 0.92, 1), light, dirn)
    circle(ctx, hL[0], hL[1], 9.5, shade(dark, 0.92), 1)
    ring(ctx, hL[0], hL[1], 9.5, OUTLINE, 1, 5.0)

    # torso (baju) + outline
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    set_col(ctx, OUTLINE); ctx.set_line_width(21 + 6.5)
    ctx.move_to(*hip); ctx.line_to(*neck); ctx.stroke()
    set_col(ctx, main); ctx.set_line_width(21)
    ctx.move_to(*hip); ctx.line_to(*neck); ctx.stroke()
    set_col(ctx, light, 0.5); ctx.set_line_width(5.5)
    ctx.move_to(hip[0] + 1.2 * dirn, hip[1] - 2); ctx.line_to(neck[0] + 1.2 * dirn, neck[1] - 2); ctx.stroke()
    ctx.restore()

    # apron / celemek toko (2.5D: bidang datar dengan bayangan)
    ax, ay = hip[0] + 4 * tv[0], hip[1] + 4 * tv[1]
    ctx.save()
    ctx.translate(ax, ay)
    ctx.rotate(th)
    fill_rrect(ctx, -21, -8, 42, 62, 10, dark)
    stroke_rrect(ctx, -21, -8, 42, 62, 10, OUTLINE, 1, 5.5)
    fill_rrect(ctx, -15, -2, 30, 48, 7, main)
    fill_rrect(ctx, -15, -2, 30, 16, 7, light, 0.35)
    # saku + garis
    stroke_rrect(ctx, -9, 18, 18, 15, 4, rgb("#FFFFFF"), 0.75, 2.5)
    ctx.restore()

    # kaki dekat
    _limb(ctx, [hip, kR, fR], 15, dark, light, dirn)
    _limb(ctx, [(fR[0] - 6, fR[1] - 1), (fR[0] + 15, fR[1] - 2)], 13, shade(main, 0.78, 1), light, dirn)

    # kepala
    hx, hy = head
    # rambut belakang / ponytail Neng (di belakang kepala)
    if who == "Neng":
        sw = math.sin(t * 2 * math.pi * 1.1 + phase) * 7 + math.sin(t * 2 * math.pi * 3.1)
        px0, py0 = hx - 34, hy - 6
        px1, py1 = hx - 62, hy + 30 + sw * 0.4
        px2, py2 = hx - 66, hy + 64 + sw
        ctx.save()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        set_col(ctx, OUTLINE); ctx.set_line_width(24)
        ctx.move_to(px0, py0); ctx.curve_to(hx - 58, hy + 4, px1, py1 - 8, px2, py2); ctx.stroke()
        set_col(ctx, ch["hair"]); ctx.set_line_width(18)
        ctx.move_to(px0, py0); ctx.curve_to(hx - 58, hy + 4, px1, py1 - 8, px2, py2); ctx.stroke()
        set_col(ctx, rgb("#F43F5E")); ctx.set_line_width(9)
        ctx.move_to(hx - 44, hy - 24); ctx.line_to(hx - 32, hy - 6); ctx.stroke()
        set_col(ctx, rgb("#FF8FA3")); ctx.set_line_width(3.5)
        ctx.move_to(hx - 44, hy - 24); ctx.line_to(hx - 32, hy - 6); ctx.stroke()
        ctx.restore()

    # bola kepala dengan outline + gradient + highlight (rambut digambar sesudahnya)
    ctx.save()
    ctx.new_sub_path(); ctx.arc(hx, hy, hr + 5.5, 0, 2 * math.pi); set_col(ctx, OUTLINE); ctx.fill()
    radial(ctx, hx - 12, hy - 13, 2, hr * 1.55, [(0, SKIN_L), (0.55, SKIN_M), (1, SKIN_D)])
    ctx.new_sub_path(); ctx.arc(hx, hy, hr, 0, 2 * math.pi); ctx.fill()
    # rim light warna karakter (2.5D volume, tipis)
    ctx.save(); ctx.new_sub_path(); ctx.arc(hx, hy, hr - 2.5, 0, 2 * math.pi); ctx.clip()
    linear(ctx, hx - hr, hy + hr, hx + hr * 0.1, hy - hr * 0.2, [(0, (main[0], main[1], main[2], 0.0)), (1, (main[0], main[1], main[2], 0.17))])
    ctx.paint()
    ctx.restore()
    ctx.restore()

    # rambut dasar / topi
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(ha * 0.6)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if who == "Acil":
        # jambul dulu (di belakang tudung rambut)
        for jx, jy, tx, ty in ((-24, -52, -38, -70), (-4, -58, -8, -80), (18, -55, 30, -72)):
            ctx.move_to(jx - 9, jy + 8); ctx.line_to(tx, ty); ctx.line_to(jx + 9, jy + 6); ctx.close_path()
            set_col(ctx, ch["hair"]); ctx.fill_preserve()
            set_col(ctx, OUTLINE); ctx.set_line_width(5.0); ctx.stroke()
        # tudung rambut miring (belah samping)
        ctx.move_to(-49, -6)
        ctx.curve_to(-54, -46, -32, -62, 0, -62)
        ctx.curve_to(30, -62, 52, -46, 50, -10)
        ctx.curve_to(38, -30, 16, -36, -4, -30)
        ctx.curve_to(-22, -25, -38, -19, -49, -6)
        ctx.close_path()
        set_col(ctx, ch["hair"]); ctx.fill_preserve()
        set_col(ctx, OUTLINE); ctx.set_line_width(5.5); ctx.stroke()
    elif who == "Neng":
        # rambut belah samping + poni
        ctx.move_to(-50, -4)
        ctx.curve_to(-56, -48, -30, -62, 0, -62)
        ctx.curve_to(30, -62, 54, -46, 51, -6)
        ctx.curve_to(40, -28, 16, -34, -2, -30)
        ctx.curve_to(-22, -27, -40, -20, -50, -4)
        ctx.close_path()
        set_col(ctx, ch["hair"]); ctx.fill_preserve()
        set_col(ctx, OUTLINE); ctx.set_line_width(5.5); ctx.stroke()
        # poni menyapu ke depan
        ctx.move_to(2, -30); ctx.curve_to(22, -34, 42, -24, 52, -4)
        ctx.curve_to(40, -18, 20, -20, 0, -18); ctx.close_path()
        set_col(ctx, ch["hair"]); ctx.fill_preserve()
        set_col(ctx, OUTLINE); ctx.set_line_width(4.5); ctx.stroke()
        # headband pink
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-48, -22); ctx.curve_to(-22, -44, 16, -46, 47, -24)
        set_col(ctx, OUTLINE); ctx.set_line_width(16); ctx.stroke()
        ctx.move_to(-48, -22); ctx.curve_to(-22, -44, 16, -46, 47, -24)
        set_col(ctx, rgb("#FF4D79")); ctx.set_line_width(10); ctx.stroke()
        ctx.restore()
    else:  # Bagus: topi oranye
        # dome
        ctx.move_to(-52, -14)
        ctx.curve_to(-58, -56, -32, -68, 0, -68)
        ctx.curve_to(32, -68, 58, -56, 52, -14)
        ctx.close_path()
        set_col(ctx, rgb("#FF8A2A")); ctx.fill_preserve()
        set_col(ctx, OUTLINE); ctx.set_line_width(5.5); ctx.stroke()
        # panel terang di atas
        ctx.save(); ctx.move_to(-34, -30); ctx.curve_to(-36, -54, -18, -62, 0, -62); ctx.curve_to(18, -62, 36, -54, 34, -30); ctx.close_path()
        set_col(ctx, rgb("#FFB35C")); ctx.fill(); ctx.restore()
        # visor ke depan
        ctx.move_to(4, -22); ctx.curve_to(38, -28, 64, -24, 76, -11); ctx.curve_to(60, -2, 30, 0, 2, -6); ctx.close_path()
        set_col(ctx, rgb("#E06A12")); ctx.fill_preserve()
        set_col(ctx, OUTLINE); ctx.set_line_width(5.0); ctx.stroke()
        # kancing atas
        circle(ctx, 0, -66, 7.5, rgb("#FFF3DC"), 1)
        ring(ctx, 0, -66, 7.5, OUTLINE, 1, 4.5)
    ctx.restore()

    # aksen wajah: blush & bulu mata Neng, rambut samping Bagus
    ctx.save()
    ctx.translate(hx, hy); ctx.rotate(ha * 0.6)
    if who == "Neng":
        circle(ctx, 8, 10, 7.0, rgb("#FF6B81"), 0.32)
        ctx.save(); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, rgb("#1A2033"))
        ctx.move_to(27, -12); ctx.line_to(34, -16); ctx.move_to(29, -8); ctx.line_to(36, -9); ctx.stroke(); ctx.restore()
    elif who == "Bagus":
        fill_rrect(ctx, -40, -16, 12, 26, 5, ch["hair"])
    ctx.restore()

    # wajah (koordinat relatif kepala, ikut rotasi kepala)
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ha * 0.6)
    blink_phase = (t + phase * 0.37) % 3.4
    blink_on = blink_phase < 0.11 and opts.get("blink", True)
    look_x = 2.2 if opts.get("look", 0) >= 0 else -1.2
    draw_face(ctx, hr, expr, mouth_open, t, phase, blink_on, look_x=look_x)
    # keringat (Acil kalau sedang mengeluh/panik)
    if opts.get("sweat", 0) > 0.02:
        sw = opts["sweat"]
        dy = (t * 34) % 16
        sx, sy = -hr - 2, -hr + 18 + dy
        ctx.save(); ctx.translate(sx, sy); ctx.rotate(0.35)
        ctx.move_to(0, -9); ctx.curve_to(6, 0, 5.5, 6, 0, 6); ctx.curve_to(-5.5, 6, -6, 0, 0, -9); ctx.close_path()
        set_col(ctx, rgb("#7FD4FF"), 0.9 * sw); ctx.fill()
        ctx.restore()
    ctx.restore()

    # tangan dekat di depan + HP
    if pose.get("phone") is not None:
        ang, side = pose["phone"]
        draw_phone(ctx, hR[0] + 4, hR[1] - 2, math.radians(ang), glow=1.0)
    _limb(ctx, [sh, eR, hR], 13, main, light, dirn)
    circle(ctx, hR[0], hR[1], 9.5, main, 1)
    ring(ctx, hR[0], hR[1], 9.5, OUTLINE, 1, 5.0)

    if alpha < 1.0:
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(alpha)
    ctx.restore()
    return {"head": (gx + dirn * hx * s, gy + hy * s), "top": gy + (hy - hr - 12) * s, "mouth": (gx + dirn * (hx + 17) * s, gy + (hy + 16) * s)}


def draw_speech_waves(ctx, mx, my, t, color, strength=1.0):
    """Gelombang suara kecil dekat mulut saat bicara."""
    for i in range(3):
        ph = (t * 2.4 + i * 0.33) % 1.0
        r = 14 + 26 * ph
        a = (1 - ph) * 0.75 * strength
        ctx.save()
        ctx.set_line_width(4.0)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        set_col(ctx, color, a)
        ctx.new_sub_path(); ctx.arc(mx, my, r, -0.55, 0.55); ctx.stroke()
        ctx.restore()
