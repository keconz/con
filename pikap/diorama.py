# -*- coding: utf-8 -*-
"""diorama.py - plate 3D low-poly "jalan malam hujan" + pikap TB. Kecon Makmur.

Semua koordinat dunia: x kanan, y atas, z maju (masuk layar). Jalan membentang
sepanjang +z. Bangunan ruko di kiri (x < 0), pikap di lajur kiri menghadap +z.
"""
import math
import random
import numpy as np
import lowpoly as lp

SHOPS_X = -4.05          # muka fasad ruko kiri
TRUCK_X = -1.42
TRUCK_Z0 = 3.55          # z bibir bak (paling dekat kamera)

WALL_COLS = [(0.155, 0.225, 0.300), (0.205, 0.270, 0.335), (0.265, 0.320, 0.365),
             (0.125, 0.175, 0.255), (0.235, 0.290, 0.340), (0.320, 0.355, 0.375),
             (0.175, 0.235, 0.345), (0.240, 0.265, 0.325)]
WIN_WARM = [(1.00, 0.80, 0.44), (1.00, 0.86, 0.55), (0.98, 0.73, 0.38), (1.0, 0.78, 0.50)]
SIGN_TXT = [("SATE", (0.78, 0.16, 0.14)), ("SOTO", (0.78, 0.18, 0.15)),
            ("MIE AYAM", (0.75, 0.15, 0.13)), ("BAKSO", (0.15, 0.13, 0.12)),
            ("KOPI", (0.20, 0.22, 0.38)), ("LAUNDRY", (0.16, 0.30, 0.55))]
BANNER = [("APOTEK", (1.0, 0.33, 0.28), (0.08, 0.08, 0.16)),
          ("MIE", (0.80, 0.56, 1.0), (0.15, 0.10, 0.30)),
          ("KOS", (1.0, 0.84, 0.30), (0.10, 0.10, 0.17)),
          ("MIE", (0.80, 0.56, 1.0), (0.15, 0.10, 0.30)),
          ("KOS", (1.0, 0.84, 0.30), (0.09, 0.09, 0.16)),
          ("SOTO", (1.0, 0.46, 0.62), (0.17, 0.10, 0.22)),
          ("KOS", (1.0, 0.84, 0.30), (0.10, 0.10, 0.17)),
          ("MIE", (0.80, 0.56, 1.0), (0.15, 0.10, 0.30)),
          ("APOTEK", (1.0, 0.33, 0.28), (0.08, 0.08, 0.16)),
          ("KOS", (1.0, 0.84, 0.30), (0.09, 0.09, 0.16)),
          ("SOTO", (1.0, 0.46, 0.62), (0.17, 0.10, 0.22)),
          ("MIE", (0.80, 0.56, 1.0), (0.15, 0.10, 0.30))]


def build_env():
    """Ruko, trotoar, jalan, pohon, rambu. Return (scene, texts, glows)."""
    sc = lp.Scene()
    texts = []       # (kind, payload)
    glows = []       # (pos, color, r_world, alpha, sx, sy)
    rng = random.Random(11)

    # ---------- jalan & trotoar ----------
    sc.panel_y(0.0, -2.93, 6.2, -7.5, 64.0, (0.060, 0.064, 0.100))
    sc.panel_y(0.006, -2.80, -2.69, -7.5, 64.0, (0.62, 0.65, 0.70), emis=0.35)
    sc.panel_y(0.006, 6.02, 6.20, -7.5, 64.0, (0.42, 0.44, 0.50), emis=0.25)
    z = 1.2
    while z < 60.0:
        sc.panel_y(0.007, 0.55, 0.69, z, z + 1.75, (0.74, 0.76, 0.80), emis=0.50)
        z += 3.8
    # trotoar kanan + siluet ruko kanan (gelap, jarang menyala)
    sc.panel_y(0.11, 6.2, 6.9, -7.5, 64.0, (0.10, 0.11, 0.17))
    zz = -6.0
    while zz < 58.0:
        w = rng.uniform(4.2, 5.6)
        h = rng.choice([8.5, 10.0, 11.5, 12.5])
        sc.box((6.9 + 3.0, h / 2.0, zz + w / 2.0), (6.0, h, w), (0.075, 0.085, 0.15))
        for k in range(2):
            for yy in (5.2, 7.7, 10.2):
                if yy + 1.2 > h:
                    continue
                zc = zz + w * (k + 0.5) / 2.0
                if rng.random() < 0.10:
                    sc.panel_x(6.9 - 0.01, yy, yy + 1.25, zc - 0.45, zc + 0.45,
                               rng.choice(WIN_WARM), emis=1.0)
        zz += w

    # ---------- ruko kiri ----------
    z = -1.0
    i = 0
    while z < 60.0:
        w = rng.uniform(4.0, 5.0)
        h = rng.choice([9.6, 11.0, 12.4, 13.4, 10.4])
        wall = rng.choice(WALL_COLS)
        sc.box((SHOPS_X - 3.0, h / 2.0, z + w / 2.0), (6.0, h, w), wall,
               top=tuple(np.array(wall) * 0.75))
        # bukaan toko gelap di lantai dasar
        sc.panel_x(SHOPS_X + 0.02, 0.28, 2.92, z + 0.3, z + w - 0.3, (0.045, 0.05, 0.10))
        # papan nama krim + huruf merah
        sc.panel_x(SHOPS_X + 0.03, 3.02, 3.86, z + 0.12, z + w - 0.12, (0.88, 0.80, 0.60), emis=0.30)
        txt, col = SIGN_TXT[i % len(SIGN_TXT)]
        texts.append(("sign", (SHOPS_X + 0.045, 3.06, 3.82, z + 0.35, z + w - 0.35, txt, col)))
        # list hijau memanjang di atas papan nama
        sc.panel_x(SHOPS_X + 0.05, 3.90, 4.20, z - 0.02, z + w + 0.02, (0.12, 0.36, 0.25), emis=0.18)
        sc.panel_x(SHOPS_X + 0.051, 3.90, 3.95, z - 0.02, z + w + 0.02, (0.30, 0.56, 0.38), emis=0.18)
        # jendela lantai atas
        rows = []
        yy = 4.62
        while yy + 0.86 < h - 0.30:
            rows.append(yy)
            yy += 1.42
        cols = 4
        for r, yy in enumerate(rows):
            for c in range(cols):
                zc = z + w * (c + 0.5) / cols
                z0w, z1w = zc - 0.33, zc + 0.33
                if rng.random() < 0.62:
                    wc = rng.choice(WIN_WARM)
                    em = rng.uniform(0.72, 1.0)
                    sc.panel_x(SHOPS_X + 0.03, yy, yy + 0.88, z0w, z1w, wc, emis=em)
                    if zc < 26:
                        glows.append(((SHOPS_X + 0.06, yy + 0.44, zc), wc,
                                      rng.uniform(0.85, 1.25), 0.26 * em, 1.0, 1.0))
                else:
                    sc.panel_x(SHOPS_X + 0.03, yy, yy + 0.88, z0w, z1w, (0.075, 0.085, 0.16), emis=0.04)
        if z < 34:
            glows.append(((SHOPS_X + 0.4, 3.45, z + w / 2.0), (1.0, 0.82, 0.58), 2.3, 0.10, 1.6, 0.8))
            # pantulan hangat di aspal basah
            glows.append(((-1.60, -0.02, z + w / 2.0 + 1.0), (1.0, 0.74, 0.50), 2.1, 0.085, 1.0, 0.22))
        z += w
        i += 1

    # ---------- papan vertikal (banner) ----------
    z = 0.3
    i = 0
    while z < 34.0:
        txt, col, bg = BANNER[i % len(BANNER)]
        sc.box((SHOPS_X + 0.34, 6.22, z), (0.60, 2.70, 0.56), bg, left=bg, right=bg)
        texts.append(("banner", (SHOPS_X + 0.65, 4.98, 7.46, z, txt, col)))
        z += 4.45
        i += 1

    # ---------- planter + pagar hijau + pohon ----------
    sc.box((-3.50, 0.50, 28.0), (0.95, 0.98, 70.0), (0.10, 0.115, 0.20))
    sc.box((-3.44, 1.10, 28.0), (0.50, 0.14, 70.0), (0.13, 0.40, 0.27),
           top=(0.22, 0.55, 0.36))
    sc.panel_y(0.004, -4.05, -3.00, -7.5, 64.0, (0.085, 0.09, 0.145))
    k = 0
    z = 3.3
    while z < 44:
        sc.box((-3.20, 1.80, z), (0.16, 2.0, 0.16), (0.26, 0.18, 0.13))
        sc.ico((-3.20, 3.00, z), 0.74, (0.16, 0.42, 0.25), sy=0.90, jitter=0.16, seed=100 + k)
        sc.ico((-3.55, 2.80, z + 0.55), 0.52, (0.13, 0.36, 0.22), sy=0.90, jitter=0.16, seed=200 + k)
        z += 6.2
        k += 1

    # ---------- bokeh lampu jauh dekat titik hilang ----------
    rng2 = random.Random(5)
    for j in range(16):
        p = (-3.3 + rng2.uniform(0.0, 4.5), rng2.uniform(1.5, 6.5), rng2.uniform(36, 58))
        c = rng2.choice([(1.0, 0.72, 0.48), (1.0, 0.55, 0.72), (1.0, 0.88, 0.62), (0.95, 0.95, 1.0)])
        glows.append((p, c, rng2.uniform(0.55, 1.3), rng2.uniform(0.30, 0.55), 1.0, 1.0))
    return sc, texts, glows


def build_truck():
    """Pikap bak terbuka lokal (origin = bibir belakang bak di tanah, +z = arah maju)."""
    sc = lp.Scene()
    wht = (0.82, 0.83, 0.80)
    wht_l = (0.88, 0.89, 0.86)
    wht_d = (0.62, 0.63, 0.62)
    dark = (0.055, 0.06, 0.08)

    # sasis + bak
    sc.box((0, 0.74, 2.30), (1.76, 0.52, 4.50), wht_d, top=wht_d)
    sc.box((0, 0.52, 2.20), (1.55, 0.20, 3.60), (0.04, 0.045, 0.06))
    # dinding bak kiri/kanan
    sc.box((-0.90, 1.27, 1.47), (0.085, 0.44, 2.94), wht, top=wht_l)
    sc.box((0.90, 1.27, 1.47), (0.085, 0.44, 2.94), wht, top=wht_l)
    # rel gelap atas bak
    sc.box((-0.90, 1.51, 1.47), (0.115, 0.055, 2.94), dark, top=(0.10, 0.10, 0.14))
    sc.box((0.90, 1.51, 1.47), (0.115, 0.055, 2.94), dark, top=(0.10, 0.10, 0.14))
    # tailgate
    sc.box((0, 1.27, -0.03), (1.88, 0.45, 0.10), wht_l, back=(0.86, 0.87, 0.84), top=wht_l)
    # kabin bawah + atas
    sc.box((0, 0.98, 3.72), (1.84, 0.98, 1.60), wht, right=wht, back=wht, top=wht_l)
    sc.box((0, 1.71, 3.70), (1.70, 0.56, 1.52), wht_l, back=wht, right=wht, top=(0.93, 0.94, 0.92), front=(0.06, 0.07, 0.11))
    # kaca samping kanan (menghadap kamera) + kaca belakang
    sc.panel_x(0.855, 1.44, 1.94, 3.18, 4.18, (0.045, 0.055, 0.10), emis=0.15)
    sc.panel_z(2.935, -0.72, 0.72, 1.44, 1.94, (0.045, 0.055, 0.10), emis=0.15)
    # strip merah samping
    sc.panel_x(0.905, 0.90, 0.99, 0.55, 4.42, (0.72, 0.20, 0.20), emis=0.12)
    sc.panel_x(-0.905, 0.90, 0.99, 0.55, 4.42, (0.72, 0.20, 0.20), emis=0.12)
    # sekat depan bak (headboard putih) + bar gelap di atasnya
    sc.box((0, 1.53, 2.94), (1.82, 0.86, 0.085), wht, back=wht_l, top=wht_l)
    sc.box((0, 2.00, 2.94), (1.88, 0.08, 0.12), dark, top=(0.11, 0.11, 0.15))
    # bumper belakang
    sc.box((0, 0.95, -0.10), (1.90, 0.15, 0.18), (0.16, 0.17, 0.22), top=(0.22, 0.23, 0.28))
    # lampu rem
    sc.panel_z(-0.085, -0.88, -0.70, 1.16, 1.44, (1.0, 0.26, 0.24), emis=1.0)
    sc.panel_z(-0.085, 0.70, 0.88, 1.16, 1.44, (1.0, 0.26, 0.24), emis=1.0)
    # pelat nomor
    sc.panel_z(-0.195, -0.27, 0.27, 0.60, 0.82, (0.06, 0.065, 0.08), emis=0.2)
    # roda
    for wx in (-0.93, 0.93):
        sc.cylinder_x((wx * 1.06, 0.44, 1.62), 0.44, 0.26, (0.050, 0.055, 0.075))
        sc.cylinder_x((wx * 1.065, 0.44, 3.56), 0.44, 0.26, (0.050, 0.055, 0.075))
    # velg (cakram abu di sisi luar roda kanan)
    for wz in (1.62, 3.56):
        sc.add([(0.93 * 1.19, 0.44 + 0.27 * math.sin(a), wz + 0.27 * math.cos(a))
                for a in [2 * math.pi * i / 10 for i in range(10)]], (0.55, 0.57, 0.62), emis=0.15)
    # ---------- muatan bak ----------
    # kotak rendah (tinggi 0.50 dari lantai bak -> nongol di atas rel gelap)
    sc.box((-0.34, 1.33, 0.46), (0.58, 0.50, 0.66), (0.80, 0.44, 0.15), top=(0.86, 0.50, 0.20))
    sc.box((0.32, 1.33, 0.52), (0.58, 0.50, 0.94), (0.16, 0.46, 0.27), top=(0.22, 0.56, 0.33))
    sc.box((0.34, 1.33, 1.46), (0.56, 0.50, 0.78), (0.80, 0.45, 0.16), top=(0.86, 0.50, 0.20))
    # keranjang hijau tinggi di atas kotak kiri
    sc.box((-0.34, 1.82, 0.94), (0.58, 0.46, 0.80), (0.15, 0.45, 0.25), top=(0.22, 0.56, 0.32))
    sc.box((-0.34, 1.84, 0.94), (0.60, 0.055, 0.82), (0.09, 0.26, 0.15))
    # keranjang gelap di belakang kiri
    sc.box((-0.36, 1.56, 2.12), (0.50, 0.42, 0.55), (0.12, 0.34, 0.21), top=(0.17, 0.44, 0.27))
    # karung / kardus tan
    sc.ico((0.14, 1.60, 1.62), 0.40, (0.78, 0.66, 0.49), sy=0.95, jitter=0.05, seed=3)
    sc.ico((0.16, 1.56, 2.32), 0.40, (0.76, 0.64, 0.48), sy=0.95, jitter=0.05, seed=4)
    return sc


# pelat & papan di badan pikap (teks 2D di atas quad 3D)
def truck_texts():
    return [
        ("tailplate", (TRUCK_X + 0.0, 1.165, 1.415, -0.085, -0.62, 0.62)),
        ("plate", (TRUCK_X, 0.615, 0.805, -0.198, -0.245, 0.245)),
    ]


def camera_at(t, T):
    """Dolly maju halus: z kamera naik ~0.95 m selama hook, target ikut maju."""
    u = min(max(t / T, 0.0), 1.0)
    u = 1.0 - (1.0 - u) ** 2.2
    d = 0.95 * u
    dx, dy, dz_ = -0.219, -0.143, 0.965      # yaw 12.8 ke kiri (VP di kanan layar), pitch -8.2
    pos = (0.86 + dx * d, 3.10 + dy * d, -4.45 + dz_ * d)
    tgt = (pos[0] + dx * 10.0, pos[1] + dy * 10.0, pos[2] + dz_ * 10.0)
    return lp.Camera(pos, tgt, fov=44.0)


TAIL_GLOWS = [  # (pos dunia, warna, radius dunia, alpha)
    ((TRUCK_X - 0.79, 1.30, TRUCK_Z0 - 0.10), (1.0, 0.20, 0.18), 0.95, 0.55),
    ((TRUCK_X + 0.79, 1.30, TRUCK_Z0 - 0.10), (1.0, 0.20, 0.18), 0.95, 0.55),
    ((TRUCK_X - 0.79, 0.05, TRUCK_Z0 + 0.15), (1.0, 0.18, 0.16), 0.80, 0.30),
    ((TRUCK_X + 0.79, 0.05, TRUCK_Z0 + 0.15), (1.0, 0.18, 0.16), 0.80, 0.30),
]


def draw_reflection(ctx, truck, cam):
    """Bayangan cermin di aspal basah: poligon dipantulkan (y -> -y) lalu digambar
    tipis sebelum pikap."""
    mir = lp.Scene()
    for p in truck.polys:
        pts = p["pts"].copy()
        pts[:, 1] = -pts[:, 1] * 0.92
        if pts[:, 1].max() < 0.02:
            mir.polys.append({"pts": pts, "col": p["col"], "emis": p["emis"] * 0.8,
                              "alpha": p["alpha"], "fog": False})
    lp.draw_scene(ctx, mir, cam, fog_near=0, fog_far=1, fog_max=0.0,
                  tint=(0.40, 0.44, 0.70), alpha_mul=0.33)
