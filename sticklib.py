# -*- coding: utf-8 -*-
"""Core helpers + stickman rig (cairo)."""
import math, re, cairocffi as cairo

W, H = 1080, 1920
FPS = 30

# ---------- palette ----------
BG_TOP = (0.031, 0.047, 0.125)
BG_MID = (0.067, 0.098, 0.235)
BG_BOT = (0.102, 0.141, 0.290)
INK    = (1.0, 1.0, 1.0)
DARK   = (0.027, 0.039, 0.098)
YELLOW = (1.0, 0.827, 0.290)
BLUE   = (0.184, 0.549, 1.0)
BLUE_L = (0.396, 0.702, 1.0)
ORANGE = (1.0, 0.420, 0.239)
ORANGE_L = (1.0, 0.576, 0.384)
GOLD   = (1.0, 0.780, 0.235)
GREEN  = (0.290, 0.847, 0.502)
PINK   = (1.0, 0.420, 0.553)
SKIN   = (1.0, 0.925, 0.855)
MUTED  = (0.647, 0.706, 0.878)
OUTLINE= (0.020, 0.031, 0.082)

CHARS = {
    "bagus":  dict(name="BAGUS",  main=BLUE,   light=BLUE_L,   skin=SKIN, hair=(0.11,0.16,0.30)),
    "samsul": dict(name="SAMSUL", main=ORANGE, light=ORANGE_L, skin=SKIN, hair=(0.18,0.10,0.08)),
}

# ---------- math / easing ----------
def clamp(x, a=0.0, b=1.0): return a if x < a else (b if x > b else x)
def lerp(a, b, t): return a + (b - a) * t
def smooth(t):
    t = clamp(t); return t * t * (3 - 2 * t)
def ease_io(t): t = clamp(t); return 4*t*t*t if t < 0.5 else 1 - (-2*t+2)**3/2
def ease_out(t): t = clamp(t); return 1 - (1 - t)**3
def ease_in(t): t = clamp(t); return t**3
def back_out(t, k=1.70158):
    t = clamp(t); return 1 + (k+1)*(t-1)**3 + k*(t-1)**2
def elastic_out(t):
    t = clamp(t)
    if t in (0, 1): return t
    return 2**(-10*t) * math.sin((t*10 - 0.75) * (2*math.pi/3)) + 1
def rng(t, a, b): return clamp((t - a) / (b - a)) if b != a else (1.0 if t >= b else 0.0)
def seg(t, a, b, ease=smooth): return ease(rng(t, a, b))
def pulse(t, a, b):
    """0 -> 1 -> 0 across [a,b] (smooth in/out)."""
    if t <= a or t >= b: return 0.0
    p = (t - a) / (b - a)
    return math.sin(math.pi * p) ** 2 if False else (smooth(p*2) if p < 0.5 else smooth((1-p)*2))
def K(t, keys, ease=smooth):
    """Numeric keyframes [(time, value), ...]."""
    if t <= keys[0][0]: return keys[0][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]; t1, v1 = keys[i+1]
        if t <= t1:
            return lerp(v0, v1, ease(rng(t, t0, t1)))
    return keys[-1][1]
def KV(t, keys, ease=smooth):
    """Tuple keyframes [(time, (x,y)), ...]."""
    if t <= keys[0][0]: return keys[0][1]
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]; t1, v1 = keys[i+1]
        if t <= t1:
            u = ease(rng(t, t0, t1))
            return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
    return keys[-1][1]
def pick(t, keys):
    """Discrete keyframes: last value whose time <= t."""
    v = keys[0][1]
    for tk, vk in keys:
        if t >= tk: v = vk
        else: break
    return v
def add(p, q): return (p[0]+q[0], p[1]+q[1])
def sub(p, q): return (p[0]-q[0], p[1]-q[1])
def mul(p, k): return (p[0]*k, p[1]*k)
def norm(p):
    d = math.hypot(p[0], p[1])
    return (p[0]/d, p[1]/d) if d > 1e-6 else (0.0, 0.0)

# ---------- cairo helpers ----------
def rgb(c, a=1.0):
    return (c[0], c[1], c[2], a)
def shade(c, f):
    return (clamp(c[0]*f), clamp(c[1]*f), clamp(c[2]*f))
def mixc(c1, c2, t):
    return tuple(lerp(c1[i], c2[i], t) for i in range(3))
def set_col(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)

def rrect(ctx, x, y, w, h, r):
    r = min(r, w/2, h/2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi/2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi/2)
    ctx.arc(x + r, y + h - r, r, math.pi/2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3*math.pi/2)
    ctx.close_path()

def fill_rrect(ctx, x, y, w, h, r, c, a=1.0):
    rrect(ctx, x, y, w, h, r); set_col(ctx, c, a); ctx.fill()

def stroke_rrect(ctx, x, y, w, h, r, c, a=1.0, lw=4):
    rrect(ctx, x, y, w, h, r); set_col(ctx, c, a); ctx.set_line_width(lw); ctx.stroke()

def circle(ctx, x, y, r, c, a=1.0):
    ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2*math.pi); set_col(ctx, c, a); ctx.fill()

def ring(ctx, x, y, r, c, a=1.0, lw=4):
    ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2*math.pi); set_col(ctx, c, a); ctx.set_line_width(lw); ctx.stroke()

def line(ctx, x1, y1, x2, y2, c, lw=4, a=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.save(); ctx.set_line_cap(cap); ctx.set_line_width(lw); set_col(ctx, c, a)
    ctx.move_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke(); ctx.restore()

def circle_path(ctx, x, y, r):
    ctx.new_sub_path(); ctx.arc(x, y, r, 0, 2*math.pi)

# ---------- text ----------
FONT_TITLE = "Bebas Neue"
FONT_NUM   = "Anton"
FONT_BODY  = "Poppins"

def set_font(ctx, family, size, bold=False, italic=False):
    ctx.select_font_face(family, cairo.FONT_SLANT_ITALIC if italic else cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)

def text_w(ctx, s):
    return ctx.text_extents(s)[4]

def draw_text(ctx, s, x, y, size, family=FONT_BODY, bold=True, color=INK, alpha=1.0,
              align="center", shadow=None, shadow_off=(0, 6), stroke=None, stroke_w=0, max_w=None, italic=False):
    """Draw text; (x,y) is the anchor: align left/center/right, y = vertical CENTER of glyph box."""
    if max_w:
        while size > 8:
            set_font(ctx, family, size, bold, italic)
            if text_w(ctx, s) <= max_w: break
            size -= 2
    set_font(ctx, family, size, bold, italic)
    e = ctx.text_extents(s)
    w, h = e[4], e[3]
    if align == "center": x0 = x - w/2
    elif align == "right": x0 = x - w
    else: x0 = x
    by = y - e[1] - h/2  # baseline so that glyph ink box is centered on y (y_bearing is negative)
    ctx.save()
    if shadow is not None:
        ctx.move_to(x0 + shadow_off[0], by + shadow_off[1]); set_col(ctx, shadow, alpha*0.55); ctx.show_text(s)
    ctx.move_to(x0, by)
    ctx.text_path(s)
    if stroke is not None:
        set_col(ctx, stroke, alpha); ctx.set_line_width(stroke_w); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    set_col(ctx, color, alpha); ctx.fill()
    ctx.restore()
    return x0, w

TOKEN_RE = re.compile(r"(\[\[.*?\]\])")
def parse_rich(s):
    """'a [[b]] c' -> [('a ',False), ('b',True), (' c',False)]"""
    out = []
    for part in TOKEN_RE.split(s):
        if not part: continue
        if part.startswith("[[") and part.endswith("]]"):
            out.append((part[2:-2], True))
        else:
            out.append((part, False))
    return out

def rich_w(ctx, segs, size, family=FONT_BODY, bold=True):
    set_font(ctx, family, size, bold)
    return sum(ctx.text_extents(t)[4] for t, _ in segs)

def draw_rich_center(ctx, s, x, y, size, family=FONT_BODY, bold=True, color=INK, hl=YELLOW, alpha=1.0, align="center"):
    segs = parse_rich(s)
    set_font(ctx, family, size, bold)
    tw = sum(ctx.text_extents(t)[4] for t, _ in segs)
    if align == "center": cx = x - tw/2
    elif align == "right": cx = x - tw
    else: cx = x
    e = ctx.text_extents("Ag")
    by = y - e[1] - e[3]/2
    for t, h in segs:
        ctx.move_to(cx, by); set_col(ctx, hl if h else color, alpha); ctx.show_text(t)
        cx += ctx.text_extents(t)[4]
    return tw

def wrap_rich(ctx, s, max_w, size, family=FONT_BODY, bold=True):
    """Greedy word wrap of rich markup into lines: list of list[(word, is_hl)] (words keep trailing space logic)."""
    segs = parse_rich(s)
    words = []
    for t, h in segs:
        parts = re.split(r"(\s+)", t)
        for p in parts:
            if not p: continue
            if p.isspace(): continue
            words.append((p, h))
    set_font(ctx, family, size, bold)
    space_w = ctx.text_extents(" ")[4]
    lines, cur, cur_w = [], [], 0.0
    for w, h in words:
        ww = ctx.text_extents(w)[4]
        add_w = ww if not cur else space_w + ww
        if cur and cur_w + add_w > max_w:
            lines.append((cur, cur_w)); cur, cur_w = [], 0.0
            add_w = ww
        cur.append((w, h)); cur_w += add_w
    if cur: lines.append((cur, cur_w))
    return lines

def draw_wrapped_center(ctx, lines, x, y, size, line_h, family=FONT_BODY, bold=True, color=INK, hl=YELLOW, alpha=1.0):
    set_font(ctx, family, size, bold)
    space_w = ctx.text_extents(" ")[4]
    n = len(lines)
    y0 = y - (n - 1) * line_h / 2
    for i, (words, tw) in enumerate(lines):
        cx = x - tw/2
        e = ctx.text_extents("Ag"); by = (y0 + i*line_h) - e[1] - e[3]/2
        for w, h in words:
            ctx.move_to(cx, by); set_col(ctx, hl if h else color, alpha); ctx.show_text(w)
            cx += ctx.text_extents(w)[4] + space_w

# ---------- IK ----------
def ik(sx, sy, tx, ty, l1, l2, hint):
    dx, dy = tx - sx, ty - sy
    d = math.hypot(dx, dy)
    if d < 1e-4: return (sx + l1, sy)
    d2 = min(d, l1 + l2 - 0.01)
    d2 = max(d2, abs(l1 - l2) + 0.01)
    ux, uy = dx / d, dy / d
    a = (l1*l1 - l2*l2 + d2*d2) / (2*d2)
    h = math.sqrt(max(l1*l1 - a*a, 0.0))
    mx, my = sx + a*ux, sy + a*uy
    px, py = -uy, ux
    c1 = (mx + h*px, my + h*py); c2 = (mx - h*px, my - h*py)
    d1 = (c1[0]-mx)*hint[0] + (c1[1]-my)*hint[1]
    d2h = (c2[0]-mx)*hint[0] + (c2[1]-my)*hint[1]
    return c1 if d1 >= d2h else c2

ELBOW_HINTS = {"down": (0.0, 1.0), "back": (-1.0, 0.55), "fwd": (1.0, 0.45), "up": (0.0, -1.0), "out": (-0.8, 0.6)}

DEFAULT_POSE = dict(
    dx=0.0, dy=0.0, crouch=0.0, lean=0.0, head=0.0, headDx=0.0, headDy=0.0,
    handL=(-48.0, -156.0), handR=(48.0, -156.0),
    footL=(-30.0, 0.0), footR=(30.0, 0.0),
    elbowL="down", elbowR="down", expr="neutral", mouth=0.0, sweat=0.0, look=0.0,
    holdL=None, holdR=None, scale_extra=1.0,
)

def P(**kw):
    p = dict(DEFAULT_POSE); p.update(kw); return p

def stroke_limb(ctx, pts, width, color, outline_w=7.0, alpha=1.0):
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    set_col(ctx, OUTLINE, alpha*0.95); ctx.set_line_width(width + outline_w)
    ctx.move_to(*pts[0])
    for q in pts[1:]: ctx.line_to(*q)
    ctx.stroke()
    set_col(ctx, color, alpha); ctx.set_line_width(width)
    ctx.move_to(*pts[0])
    for q in pts[1:]: ctx.line_to(*q)
    ctx.stroke(); ctx.restore()

def draw_tear(ctx, x, y, s, alpha):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    ctx.new_sub_path()
    ctx.move_to(0, -16); ctx.curve_to(10, -2, 10, 10, 0, 10); ctx.curve_to(-10, 10, -10, -2, 0, -16)
    ctx.close_path(); set_col(ctx, (0.56, 0.83, 1.0), alpha); ctx.fill()
    ctx.restore()

def draw_face(ctx, head, ang, dirn, s, expr, mouth, char):
    """head: (hx,hy) screen center; ang: head rotation (local, radians, + = lean toward facing)."""
    def loc(lx, ly):
        # local unmirrored coords (x forward) relative to head center → screen
        rx = lx*math.cos(ang) - ly*math.sin(ang)
        ry = lx*math.sin(ang) + ly*math.cos(ang)
        return (head[0] + dirn*rx*s, head[1] + ry*s)
    eye_dx = [4.0, 22.0]
    ink = (0.09, 0.13, 0.24)
    er = 5.2
    # eyes
    if expr == "happy":
        for ex in eye_dx:
            pts = [loc(ex-6, -4), loc(ex, -10), loc(ex+6, -4)]
            ctx.save(); ctx.set_line_width(5*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
            ctx.move_to(*pts[0]); ctx.line_to(*pts[1]); ctx.line_to(*pts[2]); ctx.stroke(); ctx.restore()
    elif expr == "deadpan":
        for ex in eye_dx:
            a = loc(ex-6, -6); b = loc(ex+6, -6)
            line(ctx, a[0], a[1], b[0], b[1], ink, 5*s)
            # half-lid hint
            a2 = loc(ex-6, -9.5); b2 = loc(ex+6, -9.5)
    elif expr == "shock":
        for ex in eye_dx:
            c = loc(ex, -6); circle(ctx, c[0], c[1], 10*s, (1,1,1)); ring(ctx, c[0], c[1], 10*s, ink, 1.0, 3.5*s)
            c2 = loc(ex+0.5, -5); circle(ctx, c2[0], c2[1], 3.4*s, ink)
    else:
        for ex in eye_dx:
            c = loc(ex, -6)
            circle(ctx, c[0], c[1], er*s, ink)
    # brows
    if expr in ("angry", "sad", "shock", "deadpan", "neutral", "talk", "happy"):
        if expr == "sad":
            b1 = (loc(eye_dx[0]-7, -17), loc(eye_dx[0]+7, -23))   # inner (forward) up
            b2 = (loc(eye_dx[1]-7, -23), loc(eye_dx[1]+7, -17))
        elif expr == "angry":
            b1 = (loc(eye_dx[0]-7, -23), loc(eye_dx[0]+7, -17))
            b2 = (loc(eye_dx[1]-7, -17), loc(eye_dx[1]+7, -23))
        elif expr == "shock":
            b1 = (loc(eye_dx[0]-7, -25), loc(eye_dx[0]+7, -27))
            b2 = (loc(eye_dx[1]-7, -27), loc(eye_dx[1]+7, -25))
        elif expr == "deadpan":
            b1 = (loc(eye_dx[0]-7, -15), loc(eye_dx[0]+7, -15))
            b2 = (loc(eye_dx[1]-7, -15), loc(eye_dx[1]+7, -15))
        elif expr == "happy":
            b1 = (loc(eye_dx[0]-6, -21), loc(eye_dx[0]+6, -23))
            b2 = (loc(eye_dx[1]-6, -23), loc(eye_dx[1]+6, -21))
        else:  # neutral / talk
            b1 = (loc(eye_dx[0]-6, -19), loc(eye_dx[0]+6, -20))
            b2 = (loc(eye_dx[1]-6, -20), loc(eye_dx[1]+6, -19))
        ctx.save(); ctx.set_line_width(4.2*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
        ctx.move_to(*b1[0]); ctx.line_to(*b1[1]); ctx.move_to(*b2[0]); ctx.line_to(*b2[1]); ctx.stroke(); ctx.restore()
    # mouth
    if mouth > 0.06:
        mc = loc(14, 15)
        ctx.save(); ctx.translate(mc[0], mc[1]); ctx.rotate(ang*0.4)
        rx = (9 + 3*mouth)*s; ry = (3.5 + 10.5*mouth)*s
        ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, 2*math.pi); ctx.scale(rx, ry)
        set_col(ctx, (0.10, 0.07, 0.14), 1); ctx.fill(); ctx.restore()
        # tongue hint when wide
        if mouth > 0.55:
            ctx.save(); ctx.translate(mc[0], mc[1] + 5.5*s); ctx.scale(rx*0.55, ry*0.4)
            ctx.arc(0, 0, 1, 0, 2*math.pi); set_col(ctx, (0.93, 0.42, 0.48), 1); ctx.fill(); ctx.restore()
    elif expr == "happy":
        p1 = loc(2, 12); p2 = loc(14, 21); p3 = loc(26, 12)
        ctx.save(); ctx.set_line_width(5*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
        ctx.move_to(*p1); ctx.curve_to(p2[0], p2[1], p2[0], p2[1], p3[0], p3[1]); ctx.stroke(); ctx.restore()
    elif expr == "sad":
        p1 = loc(4, 20); p2 = loc(14, 13); p3 = loc(24, 20)
        ctx.save(); ctx.set_line_width(5*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
        ctx.move_to(*p1); ctx.curve_to(p2[0], p2[1], p2[0], p2[1], p3[0], p3[1]); ctx.stroke(); ctx.restore()
    elif expr == "deadpan":
        a = loc(5, 17); b = loc(23, 17); line(ctx, a[0], a[1], b[0], b[1], ink, 5*s)
    elif expr == "shock":
        c = loc(14, 17); ctx.save(); ctx.translate(c[0], c[1]); ctx.scale(9*s, 11*s)
        ctx.arc(0, 0, 1, 0, 2*math.pi); set_col(ctx, (0.10, 0.07, 0.14), 1); ctx.fill(); ctx.restore()
    elif expr == "angry":
        p1 = loc(3, 19); p2 = loc(14, 14); p3 = loc(25, 19)
        ctx.save(); ctx.set_line_width(5*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
        ctx.move_to(*p1); ctx.curve_to(p2[0], p2[1], p2[0], p2[1], p3[0], p3[1]); ctx.stroke(); ctx.restore()
    else:  # neutral / talk closed
        p1 = loc(4, 16); p2 = loc(14, 19); p3 = loc(24, 16)
        ctx.save(); ctx.set_line_width(4.6*s); ctx.set_line_cap(cairo.LINE_CAP_ROUND); set_col(ctx, ink, 1)
        ctx.move_to(*p1); ctx.curve_to(p2[0], p2[1], p2[0], p2[1], p3[0], p3[1]); ctx.stroke(); ctx.restore()

def draw_stickman(ctx, char, X, Y, s, pose, dirn=1, t=0.0, alpha=1.0, scarf=True, show_shadow=True, headband=True, walk_phase=None):
    """Draw stickman. (X,Y)=ground contact; s=scale; dirn=+1 facing right, -1 facing left."""
    ch = CHARS[char]; main = ch["main"]; light = ch["light"]; hair = ch["hair"]
    def M(lx, ly):
        return (X + dirn * lx * s, Y + ly * s)
    dy = pose.get("dy", 0.0)
    hip = (pose.get("dx", 0.0), -160 + pose.get("crouch", 0.0) + dy)
    th = math.radians(pose.get("lean", 0.0))
    tdir = (math.sin(th), -math.cos(th))
    neck = (hip[0] + 150*tdir[0], hip[1] + 150*tdir[1])
    sh = (hip[0] + 126*tdir[0], hip[1] + 126*tdir[1])
    ha = th*0.55 + math.radians(pose.get("head", 0.0))
    hdir = (math.sin(ha), -math.cos(ha))
    head_local = (neck[0] + 44*hdir[0] + pose.get("headDx", 0.0), neck[1] + 44*hdir[1] + pose.get("headDy", 0.0))
    handL = pose["handL"]; handR = pose["handR"]
    footL = pose["footL"]; footR = pose["footR"]
    # IK
    elL = ik(sh[0], sh[1], handL[0], handL[1], 72, 70, ELBOW_HINTS[pose.get("elbowL", "down")])
    elR = ik(sh[0], sh[1], handR[0], handR[1], 72, 70, ELBOW_HINTS[pose.get("elbowR", "down")])
    knL = ik(hip[0], hip[1], footL[0], footL[1], 86, 86, (1.0, -0.45))
    knR = ik(hip[0], hip[1], footR[0], footR[1], 86, 86, (1.0, -0.45))
    # shadow
    if show_shadow:
        ctx.save(); ctx.translate(X, Y + 8*s); ctx.scale(1, 0.20)
        jump = clamp(-dy / 220.0, 0.0, 0.7)
        circle(ctx, 0, 0, (96 - 26*jump)*s, (0, 0, 0), alpha*(0.34 - 0.18*jump)); ctx.restore()
    lw_limb = 17*s; lw_torso = 21*s; ol = 7*s
    # far leg
    stroke_limb(ctx, [M(*hip), M(*knL), M(*footL)], lw_limb, shade(main, 0.60), ol, alpha)
    fl = M(footL[0] + 13, footL[1] - 1); fl0 = M(footL[0] - 4, footL[1])
    stroke_limb(ctx, [fl0, fl], 15*s, shade(shade(main, 0.45), 0.8), ol, alpha)
    # far arm
    stroke_limb(ctx, [M(*sh), M(*elL), M(*handL)], lw_limb, shade(main, 0.68), ol, alpha)
    hl = M(*handL); circle(ctx, hl[0], hl[1], 11*s, shade(main, 0.68)); ring(ctx, hl[0], hl[1], 11*s, OUTLINE, alpha*0.95, ol)
    # torso
    stroke_limb(ctx, [M(*hip), M(*neck)], lw_torso, main, ol, alpha)
    # chest accent (small white-ish stripe, jersey feel)
    if True:
        cm = (hip[0] + 104*tdir[0], hip[1] + 104*tdir[1]); cp = (hip[0] + 82*tdir[0], hip[1] + 82*tdir[1])
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_BUTT); set_col(ctx, (1,1,1), alpha*0.85); ctx.set_line_width(7*s)
        ctx.move_to(*M(*cp)); ctx.line_to(*M(*cm)); ctx.stroke(); ctx.restore()
    # scarf tail (behind body, flapping)
    if scarf:
        bx = neck[0] - 10*tdir[0]; by = neck[1] + 2
        pts = [M(bx, by)]
        for i, k in enumerate([1, 2, 3, 4, 5]):
            wx = math.sin(t*7.0 + i*1.15) * (6 + 5*i)
            pts.append(M(bx - (16 + 11*i), by + (2 + 2.2*i) + wx*0.75 - 2*math.sin(t*4.0)))
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        set_col(ctx, OUTLINE, alpha*0.95); ctx.set_line_width(16*s + 6.5*s)
        ctx.move_to(*pts[0]); [ctx.line_to(*q) for q in pts[1:]]; ctx.stroke()
        set_col(ctx, mixc(main, light, 0.45), alpha); ctx.set_line_width(16*s)
        ctx.move_to(*pts[0]); [ctx.line_to(*q) for q in pts[1:]]; ctx.stroke()
        # little knot at neck
        circle(ctx, pts[0][0], pts[0][1], 12*s + 3.5*s, OUTLINE, alpha*0.95); circle(ctx, pts[0][0], pts[0][1], 12*s, light, alpha)
        ctx.restore()
    # near leg
    stroke_limb(ctx, [M(*hip), M(*knR), M(*footR)], lw_limb, main, ol, alpha)
    fr = M(footR[0] + 13, footR[1] - 1); fr0 = M(footR[0] - 4, footR[1])
    stroke_limb(ctx, [fr0, fr], 15*s, shade(main, 0.55), ol, alpha)
    # head
    hc = M(*head_local)
    ctx.save()
    circle(ctx, hc[0], hc[1], 44*s + ol, OUTLINE, alpha*0.95)
    circle(ctx, hc[0], hc[1], 44*s, ch["skin"], alpha)
    # hair: arc cap on top-back of head + little spikes
    ctx.save()
    ctx.new_sub_path(); ctx.arc(hc[0], hc[1], 44*s, 0, 2*math.pi); ctx.clip()
    ctx.translate(hc[0], hc[1]); ctx.rotate(ha*0.5)
    ctx.new_sub_path(); ctx.arc(0, 0, 44*s, 0, 2*math.pi)
    ctx.set_line_width(22*s); set_col(ctx, hair, alpha)
    # draw only top-back arc: from -205deg to -15deg
    ctx.new_sub_path(); ctx.arc(0, 0, 35*s, math.radians(-205), math.radians(-15)); ctx.stroke()
    ctx.restore()
    # hair tufts sticking out at top
    hb = head_local
    def _rot(px, py, ang):
        x = px - head_local[0]; y = py - head_local[1]
        return (head_local[0] + x*math.cos(ang) - y*math.sin(ang), head_local[1] + x*math.sin(ang) + y*math.cos(ang))
    for ox, oy, ex, ey in [(-24, -36, -36, -58), (-8, -42, -10, -66), (8, -42, 14, -62)]:
        q1 = M(*_rot(hb[0] + ox, hb[1] + oy, ha)); q2 = M(*_rot(hb[0] + ex, hb[1] + ey, ha))
        line(ctx, q1[0], q1[1], q2[0], q2[1], hair, 9*s, alpha)
    # headband (accent ring band across forehead)
    if headband:
        ctx.save(); ctx.new_sub_path()
        # arc band on upper-forward part of head
        a0 = -math.pi*0.86 - (0 if dirn > 0 else math.pi)
        ctx.restore()
        # simple thick stroke chord across upper head, rotated with head
        pA = (-40, -17); pB = (36, -23)
        def trot(px, py):
            x = px; y = py
            return (hb[0] + x*math.cos(ha) - y*math.sin(ha), hb[1] + x*math.sin(ha) + y*math.cos(ha))
        qa = M(*trot(*pA)); qb = M(*trot(*pB))
        ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_width(12*s); set_col(ctx, light, alpha)
        ctx.move_to(*qa); ctx.line_to(*qb); ctx.stroke(); ctx.restore()
    # outline ring around head in main color (thin)
    ctx.save(); ctx.new_sub_path(); ctx.arc(hc[0], hc[1], 44*s, 0, 2*math.pi); set_col(ctx, main, alpha); ctx.set_line_width(6*s); ctx.stroke(); ctx.restore()
    # face
    draw_face(ctx, hc, ha, dirn, s, pose.get("expr", "neutral"), pose.get("mouth", 0.0), char)
    # sweat
    sw = pose.get("sweat", 0.0)
    if sw > 0.02:
        tp = M(head_local[0] - 34, head_local[1] - 30 - 10*math.sin(t*5))
        draw_tear(ctx, tp[0], tp[1], s*1.2, alpha*sw)
    # near arm (front)
    stroke_limb(ctx, [M(*sh), M(*elR), M(*handR)], lw_limb, main, ol, alpha)
    hr = M(*handR); circle(ctx, hr[0], hr[1], 11*s, main); ring(ctx, hr[0], hr[1], 11*s, OUTLINE, alpha*0.95, ol)
    # held props
    for key in ("holdL", "holdR"):
        prop = pose.get(key)
        if prop:
            hp = M(*handL) if key == "holdL" else M(*handR)
            if prop == "ball":
                draw_ball(ctx, hp[0], hp[1] - 30*s + 4, 30*s, t*3.0, alpha)
            elif prop == "popcorn":
                draw_popcorn_bucket(ctx, hp[0], hp[1] - 34*s, s, alpha)
            elif prop == "mic":
                line(ctx, hp[0], hp[1], hp[0] + 4*s, hp[1] - 36*s, (0.2,0.22,0.3), 9*s)
                circle(ctx, hp[0] + 4*s, hp[1] - 44*s, 11*s, (0.92,0.93,1.0)); ring(ctx, hp[0] + 4*s, hp[1] - 44*s, 11*s, OUTLINE, 1, 3*s)
    ctx.restore()  # FIX Phase2: tutup ctx.save() blok head (sebelumnya bocor 1 gstate per panggilan)
    return dict(head=hc, neck=M(*neck), hip=M(*hip))

def draw_ball(ctx, x, y, r, rot=0.0, alpha=1.0, squash=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(1.0, squash)
    circle(ctx, 0, 0, r + 4, OUTLINE, alpha)
    circle(ctx, 0, 0, r, (0.985, 0.99, 1.0), alpha)
    # patches
    set_col(ctx, (0.11, 0.13, 0.22), alpha)
    ctx.new_sub_path(); ctx.arc(0, 0, r*0.34, 0, 2*math.pi); ctx.fill()
    for i in range(5):
        a = i * 2*math.pi/5 - math.pi/2
        p1x, p1y = math.cos(a)*r*0.40, math.sin(a)*r*0.40
        p2x, p2y = math.cos(a)*r*0.78, math.sin(a)*r*0.78
        line(ctx, p1x, p1y, p2x, p2y, (0.11, 0.13, 0.22), max(2.0, r*0.075), alpha)
        # small edge patch
        ctx.new_sub_path(); ctx.arc(math.cos(a + 0.31)*r*0.95, math.sin(a + 0.31)*r*0.95, r*0.16, 0, 2*math.pi); ctx.fill()
    ctx.restore()

def draw_popcorn_bucket(ctx, x, y, s, alpha=1.0):
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s)
    # bucket
    ctx.new_sub_path(); ctx.move_to(-32, -20); ctx.line_to(32, -20); ctx.line_to(24, 38); ctx.line_to(-24, 38); ctx.close_path()
    set_col(ctx, (0.86, 0.16, 0.20), alpha); ctx.fill_preserve(); set_col(ctx, OUTLINE, alpha); ctx.set_line_width(5); ctx.stroke()
    # stripes
    for i, xx in enumerate([-16, 0, 16]):
        set_col(ctx, (1, 1, 1), alpha*0.9); ctx.set_line_width(6)
        ctx.move_to(xx*1.02, -18); ctx.line_to(xx*0.78, 36); ctx.stroke()
    # popcorn
    for i, (px, py, rr) in enumerate([(-22, -30, 12), (-6, -38, 13), (10, -32, 13), (24, -36, 11), (0, -26, 12), (-14, -24, 10), (16, -24, 10)]):
        circle(ctx, px, py, rr + 3, OUTLINE, alpha); circle(ctx, px, py, rr, (1.0, 0.96, 0.80), alpha)
    ctx.restore()
