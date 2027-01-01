# Malam Tahun Baru, Malah Disuruh Lembur! — Stickman 2D (60 detik)

Animasi stickman **2D datar** vertikal 9:16 (720x1280, 30 fps, H.264 + AAC) dari naskah 15 baris dialog. Karakter digambar flat (warna solid, outline tegas, tanpa gradasi/rim light/bayangan volume); latar tetap berlapis dengan parallax + DOF.
Modul ini terpisah dari pipeline Persib (`render.py`, `scenes.py`, `mix_audio.py` di root) dan tidak menyentuhnya.

## Isi
- `timeline.py` / `timeline.json` — beat dialog, waktu kata (untuk caption karaoke), SFX, kamera.
- `gen_vo.py` — generate VO per baris via edge-tts (id-ID-ArdiNeural untuk Acil & Bagus, id-ID-GadisNeural untuk Neng; pitch/rate beda per karakter). Output `vo/*.wav` + `vo_meta.json`.
- `mix_audio.py` — rakit VO + SFX sintetis (notifikasi HP, kembang api, jam, stempel) + ambience + pad numpy → `out/audio.wav` (stereo 48 kHz, ± -16.6 LUFS, true peak -1.5 dBFS).
- `gfx.py` — helper Cairo (gradien, teks, IK, rounded rect).
- `figure.py` — rig stickman 2D datar: pose, ekspresi, bicara, tawa, aksesori (topi Bagus, headband Neng, celemek, HP). Kepala satu warna solid (`SKIN_L`), anggota badan dua nada datar (`main` / `dark`), celemek `light`, bayangan lantai elips solid, tanpa gradien.
- `world.py` — latar Indomaret malam tahun baru berlapis (dinding, jendela + kembang api, rak, kasir, jam, poster, lantai perspektif), layer depan blur (efek DOF).
- `overlays.py` — judul, label adegan, caption karaoke, kartu notifikasi grup kerja, momen tengah malam "2027", TAMAT, konfeti, grain.
- `render.py` — render 1800 frame → pipe raw RGB ke ffmpeg.
- `fonts/` — Anton, Bebas Neue, Poppins (OFL).
- `vo/` — 15 baris VO + 3 tawa.

## Render lokal
```bash
pip install cairocffi numpy pillow   # butuh ffmpeg, libcairo2, fontconfig
cd tahunbaru
python3 mix_audio.py out/audio.wav
python3 render.py --out out/malam-tahun-baru-stickman-60s.mp4 --crf 23 --preset medium
```
Still uji + contact sheet:
```bash
python3 render.py --stills "1.0,4.0,15.5,34.6,48.4,57.4" --stills-dir qa/stills
```
Atau jalankan workflow GitHub Actions **Render Malam Tahun Baru Stickman** (artifact `tahunbaru-render-<run>`).
