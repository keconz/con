# -*- coding: utf-8 -*-
"""motion.py — sistem gerak karakter (versi 2):
- easing (in/out, back/overshoot) + antisipasi sebelum gerakan besar
- keyframe pose berlapis (tangan & kepala tertinggal = overlapping action)
- langkah kaki bergantian + hop, napas, sway berat badan, kedip, lip-sync dari VO
- tawa berirama, transisi halus antar pose
"""
import math
import os
import wave

import numpy as np

from gfx import clamp

HERE = os.path.dirname(os.path.abspath(__file__))
TWO_PI = 2.0 * math.pi
RATE = 100  # Hz untuk envelope lip-sync


# ---------------------------------------------------------------- easing
def e_lin(k):
    return clamp(k)


def e_io(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


def e_io2(k):
    k = clamp(k)
    return k * k * k * (k * (6 * k - 15) + 10)


def e_out(k):
    k = 1 - clamp(k)
    return 1 - k * k * k


def e_snap(k):
    k = 1 - clamp(k)
    return 1 - k * k * k * k


def e_in(k):
    k = clamp(k)
    return k * k


def e_back(k):
    k = clamp(k)
    c = 1.7
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


def e_back2(k):
    k = clamp(k)
    c = 2.6
    return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2


EASE = {"lin": e_lin, "io": e_io, "io2": e_io2, "out": e_out, "snap": e_snap,
        "in": e_in, "back": e_back, "back2": e_back2}


# ---------------------------------------------------------------- pose library
def P(lean=0.0, head=0.0, tilt=0.0, hipx=0.0, crouch=0.0, hL=(-36.0, -178.0), hR=(38.0, -180.0),
      fL=(-27.0, 0.0), fR=(26.0, 0.0), expr="neutral", phone=None):
    return dict(lean=lean, head=head, tilt=tilt, hipx=hipx, crouch=crouch, hL=hL, hR=hR,
                fL=fL, fR=fR, expr=expr, phone=phone)


POSES = {
    # --- dasar / idle ---
    "idle":          P(lean=-1, head=0, tilt=-3, hipx=1, crouch=1, hL=(-36, -176), hR=(38, -180)),
    "idle2":         P(lean=0, head=2, tilt=2, hipx=2, crouch=2, hL=(-34, -178), hR=(36, -174)),
    "listen":        P(lean=2, head=2, tilt=4, hipx=2, crouch=1, hL=(-34, -180), hR=(33, -184)),
    "smile":         P(lean=-2, head=-2, tilt=-4, hipx=-2, crouch=0, hL=(-34, -178), hR=(40, -182), expr="smile"),
    "relaxed":       P(lean=-4, head=-2, tilt=5, hipx=-5, crouch=4, hL=(-30, -170), hR=(46, -172), fL=(-30, 0), fR=(23, 0), expr="smile"),
    "relaxed2":      P(lean=-2, head=1, tilt=2, hipx=3, crouch=3, hL=(-34, -172), hR=(42, -176), expr="smile"),
    "deadpan":       P(lean=1, head=1, tilt=4, hipx=-3, crouch=1, hL=(-38, -180), hR=(40, -172), expr="deadpan"),
    "smirk":         P(lean=-2, head=-1, tilt=-5, hipx=-2, crouch=0, hL=(-34, -180), hR=(42, -180), expr="smirk"),
    "blank":         P(lean=0, head=2, tilt=5, hL=(-36, -176), hR=(36, -178), expr="blank"),

    # --- Acil: mengeluh / kesal ---
    "sigh_in":       P(lean=3, head=6, tilt=2, crouch=6, hL=(-34, -166), hR=(34, -168), expr="complain"),
    "complainA":     P(lean=-7, head=5, tilt=7, hipx=2, crouch=2, hL=(-80, -254), hR=(78, -246), fL=(-30, 0), fR=(26, 0), expr="complain"),
    "complain_head": P(lean=3, head=-2, tilt=-5, crouch=2, hL=(-56, -212), hR=(40, -312), expr="complain"),
    "complain_out":  P(lean=4, head=0, tilt=-3, crouch=3, hL=(-66, -214), hR=(70, -222), expr="complain"),
    "point_down":    P(lean=9, head=4, tilt=-4, crouch=5, hL=(-30, -172), hR=(62, -190), expr="complain"),
    "slump":         P(lean=-2, head=12, tilt=6, crouch=12, hL=(-30, -146), hR=(32, -148), expr="sad"),
    "slump_deep":    P(lean=-1, head=16, tilt=-3, crouch=15, hL=(-28, -142), hR=(30, -142), expr="sad"),
    "slump_peek":    P(lean=0, head=6, tilt=6, crouch=10, hL=(-30, -150), hR=(34, -152), expr="sad"),

    # --- gestur penjelasan umum ---
    "explainR":      P(lean=3, head=0, tilt=-3, hL=(-32, -178), hR=(72, -228), expr="talk"),
    "explainL":      P(lean=0, head=-1, tilt=2, hL=(-68, -218), hR=(62, -216), expr="talk"),
    "present":       P(lean=-5, head=-3, tilt=-5, hipx=-3, crouch=0, hL=(-74, -226), hR=(76, -224), expr="grin"),
    "present_up":    P(lean=-5, head=-5, tilt=-3, hL=(-74, -256), hR=(78, -254), expr="grin"),
    "present_stretch": P(lean=-6, head=-4, tilt=-4, hipx=-2, hL=(-80, -236), hR=(82, -232), fL=(-32, 0), fR=(26, 0), expr="grin"),
    "shrug":         P(lean=-1, head=2, tilt=8, crouch=2, hL=(-68, -218), hR=(72, -210)),
    "shrug2":        P(lean=0, head=-2, tilt=-6, crouch=4, hL=(-70, -212), hR=(70, -218)),
    "thumb_up":      P(lean=-3, head=-3, tilt=4, hipx=-2, hL=(-34, -180), hR=(62, -244), expr="grin"),
    "thumb_up2":     P(lean=-5, head=-5, tilt=2, hipx=-3, crouch=-1, hL=(-36, -184), hR=(68, -256), expr="grin"),
    "fist_up":       P(lean=-2, head=-5, tilt=3, hL=(-36, -182), hR=(54, -296), expr="grin"),
    "both_up":       P(lean=-3, head=-6, tilt=2, hL=(-58, -284), hR=(58, -288), expr="grin"),
    "both_wide":     P(lean=-4, head=-4, tilt=-2, hL=(-76, -262), hR=(78, -266), expr="grin"),
    "cheer_small":   P(lean=-3, head=-5, tilt=4, hL=(-56, -262), hR=(58, -266), expr="grin"),
    "hope":          P(lean=-1, head=-5, tilt=5, crouch=1, hL=(-8, -236), hR=(10, -238)),
    "wave_a":        P(lean=-1, head=-3, tilt=5, hL=(-34, -182), hR=(66, -272), expr="smile"),
    "wave_b":        P(lean=-1, head=-3, tilt=-4, hL=(-34, -182), hR=(78, -264), expr="smile"),

    # --- sembahyang / sorak ---
    "pray":          P(lean=3, head=8, tilt=0, crouch=3, hL=(-4, -232), hR=(6, -234), expr="pray"),
    "pray_open":     P(lean=1, head=-4, tilt=3, crouch=1, hL=(-50, -262), hR=(52, -264), expr="pray"),
    "pray_loud":     P(lean=-3, head=-12, tilt=0, crouch=-2, hL=(-30, -350), hR=(32, -352), fL=(-32, 0), fR=(30, 0), expr="shout"),
    "pray_loud2":    P(lean=-5, head=-14, tilt=2, crouch=-3, hL=(-36, -358), hR=(38, -360), fL=(-32, 0), fR=(30, 0), expr="shout"),
    "cheer":         P(lean=-5, head=-8, tilt=3, crouch=-2, hL=(-70, -318), hR=(72, -322), fL=(-30, 0), fR=(28, 0), expr="grin"),
    "antic_crouch":  P(lean=6, head=6, tilt=0, crouch=12, hL=(-44, -186), hR=(46, -190), fL=(-28, 0), fR=(26, 0), expr="smile"),

    # --- kaget / shock ---
    "startle":       P(lean=-5, head=-6, tilt=-3, hipx=-4, crouch=7, hL=(-62, -226), hR=(64, -236), fL=(-30, 0), fR=(22, 0), expr="shock"),
    "shock":         P(lean=-10, head=-7, tilt=2, hipx=-6, crouch=8, hL=(-74, -236), hR=(78, -250), fL=(-32, 0), fR=(22, 0), expr="shock"),
    "shock_small":   P(lean=-5, head=-5, tilt=-4, hipx=-3, crouch=4, hL=(-40, -190), hR=(44, -196), expr="shock"),

    # --- Neng: jam & menunjuk ---
    "point_clock":   P(lean=-5, head=-15, tilt=-4, hipx=-2, crouch=-1, hL=(-36, -178), hR=(54, -330), fL=(-26, 0), fR=(24, 0), expr="shock"),
    "point_clock_b": P(lean=-2, head=-10, tilt=6, hL=(-36, -178), hR=(52, -322), expr="shock"),
    "tense":         P(lean=-3, head=-7, tilt=-3, crouch=-1, hL=(-48, -258), hR=(50, -262), expr="shock"),
    "tense2":        P(lean=-4, head=-9, tilt=2, crouch=-2, hL=(-50, -266), hR=(52, -268), expr="shock"),
    "look_up":       P(lean=-3, head=-13, tilt=-3, hL=(-36, -178), hR=(40, -190)),

    # --- HP ---
    "reach_pocket":  P(lean=6, head=10, tilt=-3, hipx=1, crouch=5, hL=(-30, -176), hR=(36, -160)),
    "phone_look":    P(lean=5, head=15, tilt=-3, hipx=1, crouch=3, hL=(-30, -180), hR=(30, -206), fL=(-28, 0), fR=(26, 0), phone=(-26, "front")),
    "phone_read":    P(lean=6, head=20, tilt=2, hipx=1, crouch=5, hL=(-30, -178), hR=(26, -202), expr="deadpan", phone=(-30, "front")),
    "phone_show":    P(lean=5, head=3, tilt=-4, crouch=2, hL=(-32, -180), hR=(56, -222), expr="talk", phone=(-12, "front")),
    "phone_show2":   P(lean=4, head=0, tilt=0, crouch=0, hL=(-34, -182), hR=(60, -236), expr="talk", phone=(-16, "front")),

    # --- Neng: cerewet / menyindir ---
    "wag_finger":    P(lean=4, head=-2, tilt=-5, hipx=-3, crouch=1, hL=(-44, -160), hR=(54, -268), expr="smirk"),
    "wag_down":      P(lean=6, head=0, tilt=2, hipx=-2, hL=(-44, -160), hR=(54, -256), expr="smirk"),
    "wag_point":     P(lean=7, head=1, tilt=-3, hL=(-44, -158), hR=(68, -244), expr="smirk"),
    "hands_hips":    P(lean=2, head=0, tilt=4, hipx=4, crouch=2, hL=(-46, -154), hR=(50, -154), fL=(-30, 0), fR=(28, 0), expr="smirk"),
    "hands_hips_fwd": P(lean=11, head=3, tilt=-4, hipx=3, crouch=5, hL=(-46, -156), hR=(50, -160), fL=(-30, 0), fR=(26, 0), expr="deadpan"),
    "lean_accuse":   P(lean=15, head=2, tilt=-5, hipx=5, crouch=6, hL=(-46, -160), hR=(60, -224), fL=(-32, 0), fR=(24, 0), expr="deadpan"),
    "lean_accuse2":  P(lean=18, head=-2, tilt=6, hipx=5, crouch=7, hL=(-46, -162), hR=(62, -226), expr="deadpan"),
    "count_up":      P(lean=2, head=-2, tilt=-4, hL=(-44, -160), hR=(52, -262), expr="talk"),
    "count_down":    P(lean=4, head=2, tilt=2, hL=(-44, -160), hR=(60, -224), expr="talk"),
    "point_shelf":   P(lean=5, head=-3, tilt=-5, hipx=0, hL=(-42, -160), hR=(76, -238), expr="smirk"),
    "ask":           P(lean=10, head=4, tilt=5, hipx=3, crouch=4, hL=(-34, -174), hR=(56, -218), expr="talk"),
    "ask2":          P(lean=12, head=2, tilt=-5, hL=(-34, -176), hR=(64, -232), expr="talk"),
    "peek":          P(lean=6, head=7, tilt=-5, hipx=3, crouch=3, hL=(-34, -176), hR=(40, -204)),
    "peek2":         P(lean=8, head=9, tilt=-2, hipx=4, crouch=4, hL=(-34, -176), hR=(44, -200)),
    "lean_look":     P(lean=13, head=8, tilt=-6, hipx=4, crouch=6, hL=(-38, -170), hR=(52, -204), fL=(-32, 0), fR=(24, 0)),
    "lean_look2":    P(lean=17, head=11, tilt=-3, hipx=6, crouch=7, hL=(-40, -168), hR=(56, -202), fL=(-34, 0), fR=(22, 0)),

    # --- Bagus: santai & jokes ---
    "sweep_a":       P(lean=4, head=2, tilt=-3, hL=(-34, -178), hR=(36, -204), expr="talk"),
    "sweep_b":       P(lean=0, head=-2, tilt=3, hL=(-34, -178), hR=(72, -236), expr="talk"),
    "shift_sore":    P(lean=9, head=4, tilt=-5, hipx=2, crouch=4, hL=(-40, -222), hR=(42, -176), fL=(-28, 0), fR=(26, 0), expr="talk"),
    "shift_sore2":   P(lean=11, head=6, tilt=-2, crouch=5, hL=(-42, -220), hR=(46, -170), expr="talk"),
    "shift_malam":   P(lean=-5, head=-7, tilt=4, hipx=-2, crouch=-1, hL=(-36, -180), hR=(78, -286), expr="grin"),

    # --- facepalm & gerakan yang berulang ---
    "facepalm":      P(lean=6, head=12, tilt=-4, hipx=1, crouch=4, hL=(-34, -172), hR=(12, -300), expr="deadpan"),
    "facepalm2":     P(lean=5, head=10, tilt=6, hipx=1, crouch=4, hL=(-34, -172), hR=(14, -300), expr="deadpan"),

    # --- Bagus: detak -> "..." -> ide ---
    "scratch1":      P(lean=2, head=5, tilt=-7, crouch=1, hL=(-36, -174), hR=(26, -306), expr="blank"),
    "scratch2":      P(lean=1, head=4, tilt=3, hL=(-36, -174), hR=(42, -308), expr="blank"),
    "ding":          P(lean=-3, head=-6, tilt=3, crouch=-1, hL=(-36, -184), hR=(48, -284), expr="grin"),

    # --- Acil: sindiran ---
    "sarcastic":     P(lean=-4, head=-2, tilt=-6, hipx=-2, crouch=1, hL=(-34, -178), hR=(44, -268), expr="smirk"),
    "sarcastic2":    P(lean=-2, head=0, tilt=3, hL=(-44, -200), hR=(70, -248), expr="smirk"),
    "sarcastic3":    P(lean=3, head=-1, tilt=-4, hL=(-34, -184), hR=(66, -230), expr="smirk"),

    # --- tawa ---
    "antic_laugh":   P(lean=5, head=8, tilt=0, crouch=10, hL=(-38, -170), hR=(40, -172), expr="smile"),
    "laughA":        P(lean=-8, head=-11, tilt=5, hipx=-2, crouch=2, hL=(-26, -184), hR=(66, -252), expr="laugh"),
    "laughB":        P(lean=3, head=-6, tilt=-5, hipx=2, crouch=5, hL=(-58, -240), hR=(34, -188), expr="laugh"),
}

VK = ("lean", "head", "tilt", "hipx", "crouch", "hLx", "hLy", "hRx", "hRy", "fLx", "fLy", "fRx", "fRy")


def _vec(p):
    return [float(p["lean"]), float(p["head"]), float(p["tilt"]), float(p["hipx"]), float(p["crouch"]),
            float(p["hL"][0]), float(p["hL"][1]), float(p["hR"][0]), float(p["hR"][1]),
            float(p["fL"][0]), float(p["fL"][1]), float(p["fR"][0]), float(p["fR"][1])]


# ---------------------------------------------------------------- evaluasi track
def _core(cues, t):
    c0 = cues[0]
    st = list(c0["v"])
    dirn, expr, phone = c0["dir"], c0["expr"], c0["phone"]
    for c in cues:
        if c["t"] > t:
            # antisipasi: sedikit bergerak berlawanan sebelum gerakan besar
            a = c["antic"]
            if a > 0 and t > c["t"] - a:
                u = clamp((t - (c["t"] - a)) / a)
                s = math.sin(math.pi * u) * c["ag"]
                v = c["v"]
                for j in range(13):
                    st[j] -= s * (v[j] - st[j])
            break
        k = 1.0 if c["dur"] <= 0 else clamp((t - c["t"]) / c["dur"])
        e = EASE[c["ease"]](k)
        v = c["v"]
        for j in range(13):
            st[j] += (v[j] - st[j]) * e
        if k >= 0.42:
            dirn = c["dir"]
        if k >= 0.5:
            expr = c["expr"]
            phone = c["phone"]
    return {"v": st, "dir": dirn, "expr": expr, "phone": phone}


def blink_at(t, ph):
    """Kedip: 0..1 (1 = mata tertutup), jadwal deterministik + sesekali kedip ganda."""
    per = 3.25
    x = t + ph * 0.61
    i = int(math.floor(x / per))
    best = 0.0
    for k in (i - 1, i):
        off = 0.55 + 1.05 * (((k * 53) % 17) / 17.0)
        tb = k * per + off
        dts = [t - tb]
        if k % 5 == 2:
            dts.append(t - tb - 0.21)
        for dt in dts:
            if 0.0 <= dt <= 0.17:
                best = max(best, math.sin(math.pi * dt / 0.17) ** 0.65)
    return best


def _env_of(path, rate=RATE):
    w = wave.open(path, "rb")
    n = w.getnframes()
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768.0
    w.close()
    hop = max(1, sr // rate)
    m = len(x) // hop
    x = x[:m * hop].reshape(m, hop)
    rms = np.sqrt((x * x).mean(axis=1))
    ref = float(np.percentile(rms, 97)) + 1e-6
    e = np.clip((rms / ref - 0.10) / 0.75, 0.0, 1.0) ** 0.8
    return e.astype(np.float32)


def _smooth(e, rate=RATE, a=0.035, r=0.080):
    out = np.empty_like(e)
    v = 0.0
    ca = 1.0 - math.exp(-1.0 / (rate * a))
    cr = 1.0 - math.exp(-1.0 / (rate * r))
    for i in range(len(e)):
        x = float(e[i])
        v += (x - v) * (ca if x > v else cr)
        out[i] = v
    return out


def _lip_arrays(tl, who, total):
    n = int(total * RATE) + 4
    raw = np.zeros(n, dtype=np.float32)
    for b in tl["beats"]:
        if b["who"] != who:
            continue
        e = _env_of(os.path.join(HERE, b["file"]))
        i0 = int(round(b["t0"] * RATE))
        i1 = min(n, i0 + len(e))
        raw[i0:i1] = np.maximum(raw[i0:i1], e[: i1 - i0] * 0.94)
    for lg in tl["laughs"]:
        if lg["who"] != who:
            continue
        e = _env_of(os.path.join(HERE, lg["file"]))
        i0 = int(round(lg["t0"] * RATE))
        i1 = min(n, i0 + len(e))
        raw[i0:i1] = np.maximum(raw[i0:i1], e[: i1 - i0] * 0.90)
    mouth = np.clip((raw - 0.03) / 0.92, 0.0, 1.0)
    return mouth, _smooth(raw)


# ---------------------------------------------------------------- sampling
def sample(tr, t):
    cues = tr["cues"]
    if t < 0:
        t = 0.0
    p = _core(cues, t)
    pl = _core(cues, t - tr["lag_head"])
    pa = _core(cues, t - tr["lag_arm"])
    pf = _core(cues, t - tr["lag_far"])
    v = p["v"]
    lean, head, tilt, hipx, crouch = v[0], v[1], v[2], v[3], v[4]
    head_core = head + tilt
    hL = [pf["v"][5], pf["v"][6]]
    hR = [pa["v"][7], pa["v"][8]]
    fL = [v[9], v[10]]
    fR = [v[11], v[12]]
    sway = clamp((pl["v"][1] + pl["v"][2]) - head_core, -10.0, 10.0)

    ph = tr["phase"]
    # --- napas (dada naik-turun) + sway berat badan + kepala hidup ---
    br = math.sin(TWO_PI * 0.23 * t + ph * 1.3)
    breath = br * 0.85 + 0.30 * math.sin(TWO_PI * 0.46 * t + ph * 0.4)
    crouch += 1.0 - 0.9 * br
    sw = math.sin(TWO_PI * 0.085 * t + ph * 0.7)
    hipx += 4.2 * sw
    tilt += 1.5 * math.sin(TWO_PI * 0.11 * t + ph * 2.1)
    head += 1.1 * math.sin(TWO_PI * 0.19 * t + ph * 1.7)

    # --- lip-sync & energi bicara dari envelope VO ---
    idx = int(t * RATE)
    if idx >= len(tr["mouth"]):
        idx = len(tr["mouth"]) - 1
    mouth = float(tr["mouth"][idx])
    e = float(tr["env"][idx])
    if e > 0.02:
        nod = math.sin(TWO_PI * 2.7 * t + ph)
        head += 2.4 * e * nod
        lean += 0.8 * e * math.sin(TWO_PI * 1.7 * t + ph * 0.8)
        beat = math.sin(TWO_PI * 2.3 * t + ph * 1.4)
        hR[1] -= 5.5 * e * (0.30 + 0.70 * (0.5 + 0.5 * beat))
        hR[0] += 2.6 * e * math.sin(TWO_PI * 1.6 * t + ph)
        hL[1] -= 2.2 * e * (0.5 + 0.5 * math.sin(TWO_PI * 1.9 * t + ph * 1.2))
        crouch += 0.7 * e * (0.5 + 0.5 * nod)

    # --- tawa: badan terguncang mengikuti suara ---
    if t > tr["tamat"] - 0.12:
        le = clamp(e * 1.15)
        crouch += 5.5 * le
        head += -5.0 * le + 2.0 * le * math.sin(TWO_PI * 5.2 * t + ph)
        lean += 2.4 * le * math.sin(TWO_PI * 2.6 * t + ph * 0.6)

    # --- langkah kaki & hop ---
    exL = exR = liL = liR = 0.0
    for ev in tr["steps"]:
        if t <= ev["t0"]:
            continue
        n = ev["n"]
        px = 2.0 * ev["dx"] / n
        for j in range(n):
            a = j / n
            b = (j + 1) / n
            uf = clamp((t - ev["t0"] - a * ev["dur"]) / ((b - a) * ev["dur"]))
            if uf <= 0:
                continue
            ex = px * e_io(uf)
            lf = ev["lift"] * math.sin(math.pi * uf)
            if (j + ev["first"]) % 2 == 0:
                exL += ex
                liL = max(liL, lf)
            else:
                exR += ex
                liR = max(liR, lf)
    dx = 0.5 * (exL + exR)          # pinggul mengikuti titik tengah dua kaki
    fL = [fL[0] + exL, fL[1] - liL]
    fR = [fR[0] + exR, fR[1] - liR]
    dy = 0.0
    for hp in tr["hops"]:
        u = (t - hp["t0"]) / hp["dur"]
        if 0.0 <= u <= 1.0:
            dy -= hp["h"] * math.sin(math.pi * u)

    return dict(lean=lean, head=head, tilt=tilt, hipx=hipx, crouch=crouch, hL=tuple(hL), hR=tuple(hR),
                fL=tuple(fL), fR=tuple(fR), dir=p["dir"], expr=p["expr"], phone=p["phone"],
                move=dx, dy=-dy, breath=breath, mouth=mouth, env=e, blink=blink_at(t, ph), sway=sway)


# ---------------------------------------------------------------- koreografi
def Q(t, name, d, dur=0.28, ease="io", antic=0.0):
    return (t, name, d, dur, ease, antic)


def build_tracks(tl):
    B = {b["id"]: b for b in tl["beats"]}

    def T(i, off=0.0):
        return round(B[i]["t0"] + off, 3)

    def E(i, off=0.0):
        return round(B[i]["t1"] + off, 3)

    mt = tl["midnight_t"]
    s3 = tl["scene3_t0"]
    tamat = tl["tamat_t"]
    total = tl["total"]

    acil = [
        Q(0.00, "idle", -1, 0),
        Q(1.35, "listen", -1, 0.45),
        Q(2.15, "sigh_in", -1, 0.30),                      # tarik napas, bahu turun (antisipasi)
        Q(3.02, "complainA", -1, 0.24, "back2"),           # lempar tangan: "Ya ampun-"
        Q(3.46, "complain_head", -1, 0.26, "back", 0.06),
        Q(4.30, "complain_out", -1, 0.24, "back", 0.07),   # "bukannya bakar-bakaran"
        Q(4.98, "explainR", -1, 0.22),
        Q(5.50, "complainA", -1, 0.20, "back2", 0.07),     # "malah-"
        Q(6.18, "point_down", -1, 0.22, "back", 0.06),     # "di Indomaret!"
        Q(6.95, "listen", -1, 0.30),
        Q(7.25, "deadpan", -1, 0.25),
        Q(9.00, "listen", -1, 0.30),
        Q(10.15, "slump", -1, 0.50),
        Q(12.35, "slump_peek", -1, 0.40),
        Q(13.95, "idle", -1, 0.35),
        Q(14.05, "listen", 1, 0.30),                       # berbalik ke Bagus
        Q(15.15, "hope", 1, 0.40),
        Q(17.62, "ask", 1, 0.22, "back", 0.10),
        Q(18.80, "shrug", 1, 0.20, "back", 0.06),
        Q(19.42, "ask2", 1, 0.18, "back", 0.04),
        Q(20.30, "listen", 1, 0.30),
        Q(21.40, "smirk", 1, 0.28),
        Q(22.15, "deadpan", 1, 0.25),
        Q(22.65, "slump", 1, 0.45, "io", 0.05),
        Q(23.30, "facepalm", 1, 0.26, "back", 0.10),
        Q(25.50, "facepalm2", 1, 0.10),
        Q(25.72, "facepalm", 1, 0.10),
        Q(25.94, "facepalm2", 1, 0.10),
        Q(26.16, "facepalm", 1, 0.10),
        Q(26.45, "look_up", 1, 0.30),
        Q(27.55, "shock", 1, 0.20, "back2", 0.08),
        Q(28.20, "cheer_small", 1, 0.20, "back", 0.06),
        Q(29.55, "listen", 1, 0.30),
        Q(30.20, "wave_a", -1, 0.18, "back", 0.06),
        Q(30.50, "wave_b", -1, 0.18, "back"),
        Q(30.80, "wave_a", -1, 0.18, "back"),
        Q(31.05, "wave_b", -1, 0.18, "back"),
        Q(31.55, "pray", -1, 0.30),
        Q(34.10, "antic_crouch", -1, 0.22, "out"),
        Q(34.40, "cheer", -1, 0.18, "back2"),
        Q(35.00, "pray", -1, 0.30),
        Q(36.80, "listen", -1, 0.30),
        Q(37.50, "cheer_small", -1, 0.20, "back", 0.05),
        Q(38.30, "pray", -1, 0.30),
        Q(39.90, "listen", 1, 0.35),
        Q(40.62, "idle", 1, 0.30),
        Q(40.72, "startle", 1, 0.13, "back2", 0.05),
        Q(41.06, "reach_pocket", 1, 0.20, "out"),
        Q(41.38, "phone_look", 1, 0.24, "back", 0.05),
        Q(41.95, "phone_show", 1, 0.20, "back", 0.07),
        Q(42.60, "phone_show2", 1, 0.16, "back"),
        Q(43.15, "phone_show", 1, 0.18),
        Q(43.70, "phone_look", 1, 0.28),
        Q(44.55, "phone_show", 1, 0.22, "back"),
        Q(45.85, "phone_look", 1, 0.25),
        Q(46.72, "phone_read", 1, 0.28),
        Q(47.90, "phone_show", 1, 0.20, "back", 0.08),
        Q(48.60, "phone_show2", 1, 0.16, "back"),
        Q(49.05, "slump", 1, 0.50),
        Q(49.70, "slump_deep", 1, 0.50),
        Q(50.95, "slump_peek", 1, 0.35),
        Q(51.90, "deadpan", 1, 0.30),
        Q(52.60, "listen", 1, 0.30),
        Q(53.40, "deadpan", 1, 0.30),
        Q(54.30, "listen", 1, 0.30),
        Q(54.98, "deadpan", 1, 0.25),
        Q(55.14, "sarcastic", 1, 0.20, "back", 0.08),
        Q(55.66, "sarcastic2", 1, 0.18, "back"),
        Q(56.12, "sarcastic3", 1, 0.20, "back", 0.06),
        Q(56.62, "antic_laugh", 1, 0.22, "out"),
        Q(tamat, "laughA", 1, 0.14, "back"),
    ]
    neng = [
        Q(0.00, "idle", 1, 0),
        Q(1.25, "smirk", 1, 0.45),
        Q(2.30, "listen", 1, 0.40),
        Q(3.05, "deadpan", 1, 0.25),
        Q(4.20, "smirk", 1, 0.30),
        Q(5.40, "hands_hips", 1, 0.30, "io", 0.05),
        Q(6.30, "smirk", 1, 0.30),
        Q(7.04, "wag_finger", 1, 0.22, "back2", 0.08),
        Q(7.78, "wag_down", 1, 0.14, "back"),
        Q(8.20, "wag_finger", 1, 0.14, "back"),
        Q(8.93, "wag_point", 1, 0.18, "back", 0.05),
        Q(9.65, "wag_finger", 1, 0.20),
        Q(10.02, "count_up", 1, 0.20, "back", 0.05),
        Q(10.60, "count_down", 1, 0.22, "in"),
        Q(10.95, "count_up", 1, 0.16, "back"),
        Q(11.22, "present", 1, 0.22, "back", 0.05),
        Q(11.85, "present_up", 1, 0.20, "back"),
        Q(12.45, "hands_hips", 1, 0.20, "back"),
        Q(12.62, "count_up", 1, 0.16, "back"),
        Q(13.00, "point_shelf", 1, 0.20, "back", 0.05),
        Q(13.55, "smirk", 1, 0.30),
        Q(14.15, "deadpan", 1, 0.25),
        Q(15.20, "smirk", 1, 0.30),
        Q(16.30, "deadpan", 1, 0.30),
        Q(17.85, "listen", 1, 0.30),
        Q(18.55, "smirk", 1, 0.25),
        Q(19.45, "deadpan", 1, 0.25),
        Q(20.25, "listen", 1, 0.30),
        Q(21.40, "smirk", 1, 0.25),
        Q(22.02, "deadpan", 1, 0.20),
        Q(22.32, "facepalm", 1, 0.20, "back", 0.06),
        Q(23.30, "facepalm2", 1, 0.10),
        Q(23.52, "facepalm", 1, 0.10),
        Q(23.74, "facepalm2", 1, 0.10),
        Q(23.90, "point_clock", 1, 0.20, "back2", 0.08),
        Q(24.45, "point_clock_b", 1, 0.22, "back"),
        Q(24.82, "point_clock", 1, 0.15, "back", 0.04),
        Q(25.50, "point_clock_b", 1, 0.18),
        Q(26.12, "point_clock", 1, 0.15, "back", 0.04),
        Q(26.60, "point_clock_b", 1, 0.18),
        Q(26.98, "tense", 1, 0.20, "back", 0.06),
        Q(27.45, "tense2", 1, 0.18, "back"),
        Q(28.05, "look_up", 1, 0.32),
        Q(28.65, "listen", 1, 0.32),
        Q(30.25, "smirk", 1, 0.30),
        Q(31.45, "pray", 1, 0.32, "io", 0.05),
        Q(34.10, "antic_crouch", 1, 0.22, "out"),
        Q(34.40, "cheer", 1, 0.18, "back2"),
        Q(35.00, "pray", 1, 0.30, "io", 0.05),
        Q(36.68, "cheer_small", 1, 0.20, "back", 0.05),
        Q(37.25, "pray", 1, 0.25),
        Q(38.34, "antic_crouch", 1, 0.16, "out"),
        Q(38.50, "pray_loud", 1, 0.16, "back2"),
        Q(38.90, "pray_loud2", 1, 0.15, "back"),
        Q(39.25, "pray_loud", 1, 0.15, "back"),
        Q(39.88, "hands_hips", 1, 0.30, "io", 0.04),
        Q(40.62, "idle", 1, 0.30),
        Q(40.80, "listen", 1, 0.25),
        Q(41.10, "lean_look", 1, 0.30),
        Q(42.15, "lean_look2", 1, 0.30),
        Q(43.10, "listen", 1, 0.30),
        Q(44.00, "ask", 1, 0.22, "back", 0.06),
        Q(44.50, "ask2", 1, 0.16, "back"),
        Q(45.24, "ask", 1, 0.18, "back", 0.04),
        Q(45.85, "lean_look", 1, 0.30),
        Q(46.90, "lean_look2", 1, 0.30),
        Q(47.55, "lean_look", 1, 0.22),
        Q(48.06, "shock", 1, 0.16, "back2", 0.05),
        Q(50.15, "shock_small", 1, 0.30),
        Q(50.75, "deadpan", 1, 0.40),
        Q(51.45, "hands_hips", 1, 0.30),
        Q(51.95, "smirk", 1, 0.28),
        Q(52.55, "deadpan", 1, 0.28),
        Q(52.72, "hands_hips_fwd", 1, 0.22, "back", 0.06),
        Q(53.36, "lean_accuse", 1, 0.20, "back", 0.05),
        Q(54.26, "lean_accuse2", 1, 0.16, "back"),
        Q(54.85, "hands_hips", 1, 0.28, "io", 0.04),
        Q(55.40, "deadpan", 1, 0.30),
        Q(56.05, "facepalm", 1, 0.20, "back", 0.06),
        Q(56.60, "antic_laugh", 1, 0.22, "out"),
        Q(tamat, "laughA", 1, 0.14, "back"),
    ]
    bagus = [
        Q(0.00, "relaxed", -1, 0),
        Q(1.50, "relaxed2", -1, 0.60),
        Q(2.60, "relaxed", -1, 0.60),
        Q(3.20, "listen", -1, 0.35),
        Q(4.50, "smirk", -1, 0.35),
        Q(5.70, "listen", -1, 0.35),
        Q(6.60, "smile", -1, 0.35),
        Q(7.30, "listen", -1, 0.35),
        Q(8.50, "smile", -1, 0.40),
        Q(9.60, "relaxed", -1, 0.50),
        Q(11.00, "listen", -1, 0.40),
        Q(12.70, "smirk", -1, 0.40),
        Q(13.30, "relaxed", -1, 0.40),
        Q(14.10, "listen", -1, 0.30),
        Q(14.25, "explainR", -1, 0.26, "back", 0.07),
        Q(14.95, "explainL", -1, 0.22, "back", 0.05),
        Q(15.45, "present", -1, 0.22, "back", 0.05),
        Q(16.05, "shrug", -1, 0.20, "back", 0.04),
        Q(16.75, "present_up", -1, 0.22, "back", 0.05),
        Q(17.50, "relaxed", -1, 0.40),
        Q(18.10, "listen", -1, 0.35),
        Q(19.20, "smile", -1, 0.30),
        Q(20.15, "explainR", -1, 0.28, "io", 0.05),
        Q(20.62, "sweep_a", -1, 0.20, "io", 0.04),
        Q(21.02, "sweep_b", -1, 0.20, "back"),
        Q(21.42, "shift_sore", -1, 0.24, "back", 0.06),
        Q(21.84, "shift_sore2", -1, 0.16, "io"),
        Q(22.06, "shift_malam", -1, 0.20, "back", 0.07),
        Q(22.42, "thumb_up", -1, 0.18, "back2", 0.05),
        Q(22.95, "relaxed", -1, 0.35),
        Q(24.15, "listen", -1, 0.40),
        Q(24.95, "look_up", -1, 0.30),
        Q(25.90, "smile", -1, 0.40),
        Q(26.60, "look_up", -1, 0.30),
        Q(27.65, "listen", -1, 0.35),
        Q(28.30, "smile", -1, 0.35),
        Q(29.30, "listen", -1, 0.40),
        Q(30.30, "smile", -1, 0.35),
        Q(31.50, "listen", -1, 0.35),
        Q(32.40, "smile", -1, 0.35),
        Q(33.35, "pray", -1, 0.28, "io", 0.05),
        Q(34.10, "antic_crouch", -1, 0.22, "out"),
        Q(34.40, "cheer", -1, 0.18, "back2"),
        Q(34.98, "pray", -1, 0.30, "io", 0.05),
        Q(35.45, "pray_open", -1, 0.22),
        Q(35.70, "fist_up", -1, 0.20, "back", 0.05),
        Q(36.30, "both_up", -1, 0.20, "back", 0.05),
        Q(36.62, "both_wide", -1, 0.18, "back"),
        Q(37.15, "present", -1, 0.20, "back", 0.04),
        Q(37.42, "present_stretch", -1, 0.22, "back", 0.05),
        Q(38.20, "pray", -1, 0.28, "io", 0.04),
        Q(39.80, "relaxed", -1, 0.35),
        Q(40.80, "listen", -1, 0.30),
        Q(41.45, "peek", -1, 0.30, "io", 0.04),
        Q(42.40, "peek2", -1, 0.30),
        Q(43.30, "listen", -1, 0.30),
        Q(44.20, "peek", -1, 0.30),
        Q(45.20, "peek2", -1, 0.30),
        Q(45.95, "listen", -1, 0.32),
        Q(46.60, "peek", -1, 0.30),
        Q(47.35, "peek2", -1, 0.30),
        Q(48.10, "shock_small", -1, 0.18, "back2", 0.05),
        Q(48.90, "blank", -1, 0.60),
        Q(49.16, "scratch1", -1, 0.16, "back", 0.05),
        Q(49.42, "scratch2", -1, 0.16),
        Q(49.66, "scratch1", -1, 0.14),
        Q(49.74, "ding", -1, 0.16, "back2", 0.04),
        Q(50.10, "explainR", -1, 0.24, "back", 0.05),
        Q(50.62, "present", -1, 0.22, "back", 0.04),
        Q(51.14, "thumb_up2", -1, 0.20, "back2", 0.07),
        Q(51.95, "thumb_up", -1, 0.16, "back"),
        Q(52.52, "relaxed", -1, 0.30),
        Q(53.10, "smile", -1, 0.30),
        Q(53.45, "shrug", -1, 0.24, "io", 0.04),
        Q(54.35, "shrug2", -1, 0.20),
        Q(54.95, "smile", -1, 0.30),
        Q(55.60, "listen", -1, 0.30),
        Q(56.20, "smirk", -1, 0.30),
        Q(56.66, "antic_laugh", -1, 0.22, "out"),
        Q(tamat, "laughA", -1, 0.14, "back"),
    ]

    steps = {
        "Acil": [dict(t0=3.00, dx=8, n=1, dur=0.22, lift=6),
                 dict(t0=17.72, dx=6, n=1, dur=0.20, lift=5),
                 dict(t0=40.72, dx=-14, n=2, dur=0.24, lift=9),
                 dict(t0=41.08, dx=10, n=1, dur=0.20, lift=6),
                 dict(t0=55.12, dx=8, n=1, dur=0.20, lift=6)],
        "Neng": [dict(t0=7.04, dx=6, n=1, dur=0.20, lift=5),
                 dict(t0=23.88, dx=8, n=1, dur=0.20, lift=6),
                 dict(t0=42.10, dx=6, n=1, dur=0.20, lift=5),
                 dict(t0=48.06, dx=-16, n=2, dur=0.22, lift=10),
                 dict(t0=52.54, dx=12, n=1, dur=0.20, lift=6)],
        "Bagus": [dict(t0=22.04, dx=6, n=1, dur=0.20, lift=5),
                  dict(t0=48.10, dx=-10, n=1, dur=0.18, lift=7),
                  dict(t0=51.12, dx=6, n=1, dur=0.20, lift=5)],
    }
    hops = {
        "Acil": [dict(t0=34.40, dur=0.44, h=26)],
        "Neng": [dict(t0=34.42, dur=0.42, h=30), dict(t0=38.50, dur=0.28, h=12)],
        "Bagus": [dict(t0=34.40, dur=0.44, h=24), dict(t0=51.14, dur=0.26, h=9)],
    }
    for who in steps:
        for ev in steps[who]:
            ev["first"] = 1 if ev["dx"] > 0 else 0

    raw = {"Acil": acil, "Neng": neng, "Bagus": bagus}
    shifts = {"Acil": 0.0, "Neng": 0.06, "Bagus": 0.12}
    meta = {"Acil": (0.0, 0.10, 0.055, 0.075), "Neng": (1.9, 0.07, 0.060, 0.085), "Bagus": (3.3, 0.055, 0.050, 0.070)}
    tracks = {}
    for who, cu in raw.items():
        items = list(cu)
        # tawa berlanjut: ganti laughA/laughB (badan terguncang) staggered per karakter
        sh = shifts[who]
        t = tamat + 0.30 + sh
        i = 0
        d = items[-1][2]
        while t < total:
            items.append(Q(round(t, 3), "laughB" if i % 2 == 0 else "laughA", d, 0.24, "io"))
            t += 0.30
            i += 1
        ph, lh, la, lf = meta[who]
        cues = []
        for (tt, name, dd, dur, ease, antic) in sorted(items, key=lambda x: x[0]):
            p = POSES[name]
            cues.append(dict(t=float(tt), v=_vec(p), expr=p["expr"], phone=p["phone"], dir=int(dd),
                             dur=float(dur), ease=ease, antic=float(antic), ag=0.10))
        mouth, env = _lip_arrays(tl, who, total)
        tracks[who] = dict(who=who, phase=ph, lag_head=lh, lag_arm=la, lag_far=lf, cues=cues,
                           steps=steps[who], hops=hops[who], mouth=mouth, env=env, tamat=tamat)
    return tracks
