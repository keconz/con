# -*- coding: utf-8 -*-
"""timeline.py — susun timeline.json dari vo_meta.json + jeda struktural.

Total dikunci tepat 60.000 s (1800 frame @30fps). Gap antar-baris dihitung
otomatis supaya total pas; kalau gap terlalu sempit/lebar script memberi tahu.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
META = os.path.join(HERE, "vo_meta.json")
OUT = os.path.join(HERE, "timeline.json")

FPS = 30
TOTAL = 60.0

SCENE_LABELS = {
    1: ("ADEGAN 1", "DI DALAM INDOMARET, MALAM TAHUN BARU"),
    2: ("ADEGAN 2", "MENJELANG TENGAH MALAM"),
    3: ("ADEGAN 3", "PLOT TWIST"),
}

# durasi struktural (detik)
INTRO = 2.60
START_PAD = 0.42          # dari awal scene 1 ke baris pertama
TRANS_12 = 0.95           # dari akhir l05 ke awal l06 (termasuk label adegan 2)
TRANS_23 = 0.62           # dari akhir l09 ke label adegan 3
PHONE_BEAT = 1.55         # label adegan 3 -> baris l10 (SFX HP di dalamnya)
BAGUS_PAUSE = 1.25        # "terdiam sebentar" sebelum l13
AFTER_L15 = 0.30
LAUGH_WIN = 2.55          # jendela TAMAT + tawa
TAIL = 0.45

# bobot gap antar baris berurutan (indeks = nomor l: gap setelah l)
GAP_WEIGHT = {"l01": 1.0, "l02": 1.0, "l03": 1.0, "l04": 1.0,
              "l06": 1.0, "l07": 1.0, "l08": 1.0,
              "l10": 1.0, "l11": 1.0,
              "l13": 1.0, "l14": 1.25}


def main():
    meta = json.load(open(META, encoding="utf-8"))
    lines = meta["lines"]
    durs = {l["id"]: l["dur"] for l in lines}
    vo_total = sum(durs.values())

    # gap yang tidak termasuk struktural
    gap_ids = []
    for i in range(len(lines) - 1):
        a, b = lines[i]["id"], lines[i + 1]["id"]
        if (a, b) in (("l05", "l06"), ("l09", "l10"), ("l12", "l13")):
            continue
        gap_ids.append(a)
    wsum = sum(GAP_WEIGHT[g] for g in gap_ids)

    fixed = INTRO + START_PAD + TRANS_12 + TRANS_23 + PHONE_BEAT + BAGUS_PAUSE + AFTER_L15 + LAUGH_WIN + TAIL
    gaps_total = TOTAL - fixed - vo_total
    base_gap = gaps_total / wsum
    print(f"VO total {vo_total:.3f}s | fixed {fixed:.3f}s | gap budget {gaps_total:.3f}s -> base gap {base_gap:.3f}s")
    if not (0.20 <= base_gap <= 0.75):
        raise SystemExit(f"gap di luar rentang wajar: {base_gap:.3f}s (atur rate VO)")

    beats = []
    t = INTRO + START_PAD
    scene_start = {1: INTRO}
    scenes = [{"id": 1, "t0": INTRO, "t1": None}]

    def gap_after(lid):
        return base_gap * GAP_WEIGHT[lid]

    for i, l in enumerate(lines):
        lid, who = l["id"], l["who"]
        if lid == "l06":
            cut = beats[-1]["t1"] + 0.40
            scenes[-1]["t1"] = cut
            scene_start[2] = cut
            scenes.append({"id": 2, "t0": cut, "t1": None})
        if lid == "l10":
            cut = t - PHONE_BEAT
            scenes[-1]["t1"] = cut
            scene_start[3] = cut
            scenes.append({"id": 3, "t0": cut, "t1": None})
        beat = {
            "id": lid, "who": who, "text": l["text"], "file": l["file"],
            "t0": round(t, 3), "dur": round(durs[lid], 3), "t1": round(t + durs[lid], 3),
            "vo_t0": round(t, 3),
            "words": [{"w": w["w"], "t": round(t + w["t"], 3), "d": round(w["d"], 3)} for w in l["words"]],
        }
        beats.append(beat)
        t = beat["t1"]
        if i < len(lines) - 1:
            nxt = lines[i + 1]["id"]
            if lid == "l05":
                t += TRANS_12
            elif lid == "l09":
                t += TRANS_23 + PHONE_BEAT
            elif lid == "l12":
                t += BAGUS_PAUSE
            else:
                t += gap_after(lid)
    end_vo = beats[-1]["t1"]
    scenes[-1]["t1"] = round(t + AFTER_L15 - 0.02, 3)
    for s in scenes:
        s["t0"] = round(s["t0"], 3)

    tamat_t = end_vo + AFTER_L15
    laughs = []
    loff = {"laugh_acil": 0.06, "laugh_neng": 0.14, "laugh_bagus": 0.10}
    for lg in meta["laughs"]:
        laughs.append({"id": lg["id"], "who": lg["who"], "file": lg["file"],
                       "t0": round(tamat_t + loff.get(lg["id"], 0.1), 3), "dur": lg["dur"]})
    laugh_end = max(x["t0"] + x["dur"] for x in laughs)

    # timing turunan
    l07 = next(b for b in beats if b["id"] == "l07")
    l08 = next(b for b in beats if b["id"] == "l08")
    l09 = next(b for b in beats if b["id"] == "l09")
    l10 = next(b for b in beats if b["id"] == "l10")
    l12 = next(b for b in beats if b["id"] == "l12")
    l13 = next(b for b in beats if b["id"] == "l13")
    midnight_t = round(l08["t0"] + 0.95, 3)   # pas "Aamiin!" -> tengah malam
    scene3_t0 = [s for s in scenes if s["id"] == 3][0]["t0"]
    scene2_t0 = [s for s in scenes if s["id"] == 2][0]["t0"]

    sfx = []
    def add(name, tt, vol=1.0, dur=None):
        e = {"name": name, "t": round(tt, 3), "vol": vol}
        if dur is not None:
            e["dur"] = round(dur, 3)
        sfx.append(e)

    # intro
    add("whoosh", 0.02, 0.8, 0.45)
    add("slam", 0.22, 0.9); add("slam", 0.52, 0.9); add("slam", 0.80, 1.0)
    add("pop", 1.02, 0.8); add("sparkle", 1.05, 0.6)
    add("whoosh", INTRO - 0.28, 0.7, 0.4)
    # scene 1 fireworks (jauh, pelan)
    for tt in (4.3, 10.6, 15.9, 20.9):
        add("firework_far", tt, 0.55)
    # scene 2: tik-tok jam + firework
    tt = scene2_t0 + 0.1
    k = 0
    while tt < midnight_t - 0.05:
        add("tick", tt, 0.55 + 0.03 * k); k += 1; tt += 0.5
    add("whoosh", scene2_t0 - 0.15, 0.6, 0.35)
    add("firework_far", scene2_t0 + 0.6, 0.5)
    # tengah malam
    add("firework_big", midnight_t, 1.0)
    add("firework_big", midnight_t + 0.18, 0.85)
    add("firework_big", midnight_t + 0.42, 0.8)
    add("sparkle", midnight_t + 0.05, 0.85)
    add("cheer", midnight_t + 0.05, 0.5, 1.6)
    # scene 3
    add("whoosh", [s for s in scenes if s["id"] == 3][0]["t0"] - 0.12, 0.65, 0.35)
    add("phone_buzz", scene3_t0 + 0.28, 0.95, 0.55)
    add("phone_ding", scene3_t0 + 0.92, 0.95)
    add("pop", l10["t0"] - 0.05, 0.45)
    add("firework_far", scene3_t0 + 3.8, 0.45)
    add("pop", l13["t0"] - 0.34, 0.6)
    add("sparkle", l13["t0"] - 0.30, 0.55)
    add("firework_far", l13["t0"] + 0.8, 0.45)
    add("whoosh", tamat_t - 0.22, 0.7, 0.35)
    add("slam", tamat_t, 1.0)
    add("sparkle", tamat_t + 0.35, 0.6)
    add("firework_far", tamat_t + 0.9, 0.5)

    tl = {
        "title": "MALAM TAHUN BARU, MALAH DISURUH LEMBUR!",
        "fps": FPS, "w": 720, "h": 1280, "total": TOTAL, "frames": int(round(TOTAL * FPS)),
        "vo_base_rate": meta["base_rate"], "vo_total": round(vo_total, 3), "gap": round(base_gap, 3),
        "intro": {"t0": 0.0, "t1": INTRO},
        "scenes": [{"id": s["id"], "t0": round(s["t0"], 3), "t1": round(s["t1"], 3),
                    "tag": SCENE_LABELS[s["id"]][0], "label": SCENE_LABELS[s["id"]][1]} for s in scenes],
        "beats": beats,
        "midnight_t": midnight_t,
        "tamat_t": round(tamat_t, 3),
        "laughs": laughs,
        "laugh_end": round(laugh_end, 3),
        "scene3_t0": scene3_t0,
        "phone_pop_t": round(scene3_t0 + 0.92, 3),
        "sfx": sorted(sfx, key=lambda e: e["t"]),
    }
    assert laugh_end < TOTAL - 0.3, (laugh_end, TOTAL)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=1)
    print(f"total {TOTAL}s | intro 0-{INTRO} | scenes " + ", ".join(
        f"{s['id']}:{s['t0']:.2f}-{s['t1']:.2f}" for s in tl["scenes"]))
    print(f"midnight {midnight_t:.2f} | tamat {tamat_t:.2f} | laugh_end {laugh_end:.2f}")
    for b in beats:
        print(f"  {b['id']} {b['who']:5s} {b['t0']:6.2f}-{b['t1']:6.2f} ({b['dur']:.2f}s) {b['text'][:50]}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
