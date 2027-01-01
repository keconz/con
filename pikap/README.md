# pikap/ — prototipe hook "Pikap TB Kecon Makmur"

Modul terpisah untuk meniru gaya video `Video_pikap_TB_Kecon_Makmur_dengan_VO.mp4`
(lihat laporan bedah `bedah-video-pikap-kecon-makmur.md`). **Tidak menyentuh**
pipeline Persib (`render.py`, `scenes.py`, `sticklib.py`, `ui.py`, `render.yml`).

## Isi
| file | fungsi |
|---|---|
| `lowpoly.py` | renderer software 3D low-poly (numpy + cairocffi): kamera perspektif, painter's algorithm, flat shading, teks di atas quad |
| `diorama.py` | builder scene: ruko + papan nama, pohon, jalan basah, pikap bak terbuka + muatan, glow, kamera dolly |
| `hook.py` | overlay 2D (caption karaoke, badge pill "DARI KODE?", maskot pixel), hujan, vignette; CLI `stills` / `sheet` / `video` |
| `gen_vo.py` | VO bahasa Indonesia via edge-tts (`id-ID-GadisNeural`) → `vo/*.wav` + `vo_meta.json` (waktu kata untuk sinkron caption) |
| `mix_hook.py` | campur VO + ambience hujan + pop badge → `out/audio.wav` (48 kHz mono) |
| `verify.py` | QA otomatis: ffprobe, cek frame tidak kosong, tulis `out/verify.md` |
| `hook_timeline.json` | timeline fallback (posisi teks, waktu kata) bila VO tidak ada |
| `vo_meta.json`, `vo/*.wav` | hasil VO terakhir (di-commit sebagai fallback; `gen_vo.py` menimpa saat `with_vo=true`) |

## Jalankan lokal
```bash
cd pikap
python3 gen_vo.py                 # opsional; butuh internet + edge-tts
python3 mix_hook.py out/audio.wav
python3 hook.py video out/hook.mp4 out/audio.wav
python3 hook.py sheet 0.30,1.00,1.90,2.90,4.20 out/kontak-sheet-hook.jpg
python3 verify.py out/hook.mp4 out/frames
```
Butuh: `ffmpeg`, `libcairo2`, font Montserrat ExtraBold terpasang (`fonts/Montserrat-ExtraBold.ttf`, OFL).

## GitHub Actions
Workflow `Pikap Hook Prototype` (`.github/workflows/pikap-hook.yml`), `workflow_dispatch`
dengan input `with_vo`. Artifact `pikap-hook` (retensi 14 hari) berisi mp4, audio, kontak sheet,
frame QA, ffprobe, dan `verify.md`.

## Catatan
- Ini **bukan** 3D real-time (Three.js) — plate low-poly digambar software (raster) per frame;
  kamera dolly + fog + flat shading dihitung di numpy, digambar cairocffi. Murni CPU, ±25 dtk/135 frame.
- Durasi prototipe 4.5 dtk (135 frame), sedikit lebih panjang dari hook asli (3.64 dtk) karena tempo
  TTS; total durasi mengikuti `vo_meta.json`.
