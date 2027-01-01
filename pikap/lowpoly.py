# -*- coding: utf-8 -*-
"""lowpoly.py - software 3D low-poly renderer (numpy + cairocffi).

Bukan WebGL: semua mesh diproyeksikan ke 2D lalu digambar berurutan dari belakang
ke depan (painter's algorithm) dengan flat shading. Cukup untuk plate diorama
gaya video Pikap TB Kecon Makmur di renderer cairo yang sudah dipakai repo ini.
"""
import math
import numpy as np
import cairocffi as cairo

W, H = 720, 1280
FOG_COL = np.array([0.040, 0.048, 0.115])
LIGHT = np.array([-0.45, 0.82, -0.36])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
AMB, DIF = 0.54, 0.50


class Camera:
    def __init__(self, pos, target, fov=42.0, w=W, h=H):
        self.pos = np.array(pos, float)
        self.f = np.linalg.norm(np.array(target, float) - self.pos) and (np.array(target, float) - self.pos) / np.linalg.norm(np.array(target, float) - self.pos)
        up = np.array([0.0, 1.0, 0.0])
        r = np.cross(up, self.f)          # x kanan saat menghadap +z
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.f, self.r)
        self.focal = (h / 2.0) / math.tan(math.radians(fov) / 2.0)
        self.w, self.h = w, h

    def cam(self, P):
        d = np.asarray(P, float) - self.pos
        return np.stack([d @ self.r, d @ self.u, d @ self.f], axis=-1)

    def project(self, P):
        pc = self.cam(np.atleast_2d(np.asarray(P, float)))
        z = np.maximum(pc[:, 2], 1e-6)
        xy = np.stack([self.w / 2 + self.focal * pc[:, 0] / z,
                       self.h / 2 - self.focal * pc[:, 1] / z], axis=-1)
        return xy, pc[:, 2]


def _clip_near(pc, zmin=0.35):
    out = []
    n = len(pc)
    for i in range(n):
        a, b = pc[i], pc[(i + 1) % n]
        ina, inb = a[2] >= zmin, b[2] >= zmin
        if ina:
            out.append(a)
        if ina != inb:
            t = (zmin - a[2]) / (b[2] - a[2])
            out.append(a + (b - a) * t)
    return np.array(out) if len(out) >= 3 else None


def _newell(pts):
    n = np.zeros(3)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    ln = np.linalg.norm(n)
    return n / ln if ln > 1e-9 else np.array([0.0, 1.0, 0.0])


class Scene:
    def __init__(self):
        self.polys = []

    def add(self, pts, color, emis=0.0, alpha=1.0, fog=True):
        self.polys.append({"pts": np.asarray(pts, float), "col": np.asarray(color, float),
                           "emis": float(emis), "alpha": float(alpha), "fog": bool(fog)})

    def quad(self, p0, p1, p2, p3, color, **kw):
        self.add([p0, p1, p2, p3], color, **kw)

    def box(self, c, s, color, top=None, bottom=None, front=None, back=None,
            left=None, right=None, alpha=1.0, emis=0.0):
        cx, cy, cz = c
        sx, sy, sz = s
        x0, x1 = cx - sx / 2.0, cx + sx / 2.0
        y0, y1 = cy - sy / 2.0, cy + sy / 2.0
        z0, z1 = cz - sz / 2.0, cz + sz / 2.0
        col = np.asarray(color, float)
        f = lambda v: col if v is None else np.asarray(v, float)
        self.add([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], f(front), emis=emis, alpha=alpha)
        self.add([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], f(back), emis=emis, alpha=alpha)
        self.add([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], f(right), emis=emis, alpha=alpha)
        self.add([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], f(left), emis=emis, alpha=alpha)
        self.add([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], f(top), emis=emis, alpha=alpha)
        self.add([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], f(bottom), emis=emis, alpha=alpha)

    def panel_x(self, x, y0, y1, z0, z1, color, **kw):
        self.add([(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)], color, **kw)

    def panel_z(self, z, x0, x1, y0, y1, color, **kw):
        self.add([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], color, **kw)

    def panel_y(self, y, x0, x1, z0, z1, color, **kw):
        self.add([(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)], color, **kw)

    def cylinder_x(self, c, r, w, color, nseg=14, cap=None):
        cx, cy, cz = c
        capcol = np.asarray(color, float) if cap is None else np.asarray(cap, float)
        col = np.asarray(color, float)
        ring0, ring1 = [], []
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            ring0.append((cx - w / 2, cy + r * math.sin(a), cz + r * math.cos(a)))
            ring1.append((cx + w / 2, cy + r * math.sin(a), cz + r * math.cos(a)))
        for i in range(nseg):
            j = (i + 1) % nseg
            self.add([ring0[i], ring0[j], ring1[j], ring1[i]], col)
        self.add(ring0, col)
        self.add(ring1, capcol)

    def cylinder_z(self, c, r, w, color, nseg=12):
        cx, cy, cz = c
        col = np.asarray(color, float)
        ring0, ring1 = [], []
        for i in range(nseg):
            a = 2 * math.pi * i / nseg
            ring0.append((cx + r * math.cos(a), cy + r * math.sin(a), cz - w / 2))
            ring1.append((cx + r * math.cos(a), cy + r * math.sin(a), cz + w / 2))
        for i in range(nseg):
            j = (i + 1) % nseg
            self.add([ring0[i], ring0[j], ring1[j], ring1[i]], col)
        self.add(ring0, col)
        self.add(ring1, col)

    def ico(self, c, r, color, sy=1.0, jitter=0.0, seed=0):
        """Icosahedron (low-poly blob): kanopi pohon & karung."""
        t = (1.0 + math.sqrt(5.0)) / 2.0
        vs = np.array([[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0],
                       [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t],
                       [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], float)
        vs = vs / np.linalg.norm(vs[0])
        if jitter > 0:
            rng = np.random.RandomState(seed)
            vs = vs * (1.0 + jitter * rng.uniform(-1, 1, (12, 1)))
        cc = np.asarray(c, float)
        vs = vs * r + cc
        vs[:, 1] = cc[1] + (vs[:, 1] - cc[1]) * sy
        faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
                 (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
                 (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
                 (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        col = np.asarray(color, float)
        for a, b, d in faces:
            self.add([vs[a], vs[b], vs[d]], col)


def _shade(col, emis, pts):
    n = _newell(pts)
    d = abs(float(n @ LIGHT))
    k = AMB + DIF * d
    return col * ((1.0 - emis) * k + emis)


def draw_scene(ctx, scene, cam, fog_near=16.0, fog_far=80.0, fog_max=0.86,
               tint=None, tint_a=1.0, alpha_mul=1.0, depth_range=None, skip=None):
    """Gambar poligon scene dari jauh ke dekat (painter's algorithm)."""
    items = []
    for p in scene.polys:
        pts = p["pts"]
        pc = cam.cam(pts)
        if pc[:, 2].max() <= 0.36:
            continue
        if depth_range is not None:
            mz = float(pc[:, 2].mean())
            if mz < depth_range[0] or mz > depth_range[1]:
                continue
        cc = _clip_near(pc, 0.36)
        if cc is None:
            continue
        z = float(cc[:, 2].mean())
        sx = cam.w / 2 + cam.focal * cc[:, 0] / cc[:, 2]
        sy = cam.h / 2 - cam.focal * cc[:, 1] / cc[:, 2]
        if sx.max() < -40 or sx.min() > cam.w + 40 or sy.max() < -40 or sy.min() > cam.h + 40:
            continue
        items.append((z, sx, sy, p))
    items.sort(key=lambda it: -it[0])
    ctx.save()
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for z, sx, sy, p in items:
        col = _shade(p["col"], p["emis"], p["pts"])
        if p["fog"]:
            t = min(1.0, max(0.0, (z - fog_near) / (fog_far - fog_near))) * fog_max
            t *= (1.0 - 0.55 * p["emis"])
            col = col * (1.0 - t) + FOG_COL * t
        if tint is not None:
            col = col * np.asarray(tint, float)
        a = p["alpha"] * alpha_mul * tint_a
        if a <= 0.004:
            continue
        ctx.new_path()
        ctx.move_to(sx[0], sy[0])
        for i in range(1, len(sx)):
            ctx.line_to(sx[i], sy[i])
        ctx.close_path()
        ctx.set_source_rgba(float(col[0]), float(col[1]), float(col[2]), float(a))
        ctx.fill_preserve()
        ctx.set_line_width(0.9)
        ctx.stroke()
    ctx.restore()
    return len(items)


def glow(ctx, cam, pos, color, r_world, alpha=0.6, sx=1.0, sy=1.0, core=0.0):
    """Radial glow di titik dunia. sx/sy = elongasi (mis. 1, 0.35 untuk pantulan)."""
    xy, z = cam.project(pos)
    x, y = float(xy[0, 0]), float(xy[0, 1])
    z = float(z[0])
    if z <= 0.2:
        return
    r = r_world * cam.focal / z
    if r < 0.6 or r > 2600:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sx, sy)
    g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    cr, cg, cb = color
    g.add_color_stop_rgba(0.0, cr, cg, cb, alpha * (1.0 + core))
    g.add_color_stop_rgba(0.35, cr, cg, cb, alpha * 0.45)
    g.add_color_stop_rgba(1.0, cr, cg, cb, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def text_on_quad(ctx, text, A, B, D, color, alpha=1.0, family="Montserrat ExtraBold",
                 fill=0.88, shadow=None, shadow_a=0.5):
    """Teks pada parallelogram layar: A=ujung awal baseline atas, B=ujung akhir,
    D=titik bawah-kiri (arah turun glyph). Affine -> cukup untuk papan nama & plat.

    Glyph DIRASTER di permukaan A8 terpisah (CTM identitas) lalu di-mask ke layar
    dengan transform affine. show_text langsung di bawah transform rotasi/skala
    ekstrem memicu CAIRO_STATUS_FREETYPE_ERROR di libcairo/libfreetype baru (runner)."""
    A = np.asarray(A, float); B = np.asarray(B, float); D = np.asarray(D, float)
    if not (np.isfinite(A).all() and np.isfinite(B).all() and np.isfinite(D).all()):
        return
    ux, uy = (B[0] - A[0]), (B[1] - A[1])
    vx, vy = (D[0] - A[0]), (D[1] - A[1])
    if abs(ux) + abs(uy) < 5.5 or abs(vx) + abs(vy) < 5.5:
        return
    ctx.save()
    fo = cairo.FontOptions()
    fo.set_hint_style(cairo.HINT_STYLE_NONE)
    fo.set_hint_metrics(cairo.HINT_METRICS_OFF)
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    ctx.set_font_options(fo)
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(100)
    e = ctx.text_extents(text)
    tw, th = max(e[4], 1e-3), max(e[3], 1e-3)
    pad = 3
    mw, mh = int(tw + 2 * pad) + 2, int(th + 2 * pad) + 2
    if mw > 6000 or mh > 600:
        ctx.restore()
        return
    mask = cairo.ImageSurface(cairo.FORMAT_A8, mw, mh)
    mc = cairo.Context(mask)
    mc.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    mc.set_font_size(100)
    mc.set_source_rgba(0, 0, 0, 1)
    mc.move_to(pad - e[0], pad - e[1])
    mc.show_text(text)
    mask.flush()
    ctx.restore()

    sx, sy = fill, fill * 0.86
    ox, oy = ux * (1 - sx) / 2.0, vx * (1 - sy) / 2.0
    p0x, p0y = A[0] + ox, A[1] + oy
    m = cairo.Matrix((ux * sx) / tw, (uy * sx) / tw, (vx * sy) / th, (vy * sy) / th, p0x, p0y)

    def put(col, a, dx=0.0, dy=0.0):
        ctx.save()
        ctx.transform(m)
        ctx.set_source_rgba(col[0], col[1], col[2], a * alpha)
        ctx.mask_surface(mask, -pad - dx, -pad - dy)
        ctx.restore()

    if shadow is not None:
        put(shadow, shadow_a, 4.0, 8.0)
    put(color, 1.0)


def quad_x(cam, x, y0, y1, z0, z1):
    """Proyeksi bidang x=konstan -> (kiri-atas, kanan-atas, kiri-bawah) di layar."""
    xy, _ = cam.project([(x, y1, z0), (x, y1, z1), (x, y0, z0), (x, y0, z1)])
    tl, tr, bl, br = xy[0], xy[1], xy[2], xy[3]
    if tl[0] > tr[0]:
        tl, tr, bl, br = tr, tl, br, bl
    return tl, tr, bl, br


def quad_z(cam, z, x0, x1, y0, y1):
    """Proyeksi bidang z=konstan (menghadap kamera di -z) -> (kiri-atas, kanan-atas, kiri-bawah)."""
    xy, _ = cam.project([(x0, y1, z), (x1, y1, z), (x0, y0, z), (x1, y0, z)])
    return xy[0], xy[1], xy[2], xy[3]
