# con — Render Pipeline (Persib Stickman)

Pipeline render video "PERSIB TALK" (Python + cairocffi + ffmpeg) yang jalan di GitHub Actions.
Sumber: hasil Phase 2 (`persib-stickman-phase2`) — logika render tidak diubah, hanya dibungkus workflow.

## Struktur repo

| Path | Isi |
|---|---|
| `render.py` | Render frame cairo → pipe ffmpeg. Mode: `video out.mp4 audio.wav` (full 1080×1920), `stills`, `sheet` |
| `render_test.py` | Render potongan pendek 720×1280 @30fps H.264 + AAC (default 0–10 s) |
| `scenes.py` | 6 beat + intro/outro, overlay, kamera, wipe |
| `sticklib.py` | Rig stickman + helper teks/bentuk (patch gstate leak dari Phase 2) |
| `ui.py` | Background, HUD, caption, kartu, transisi |
| `timeline.json` | Timing segmen, caption, word timings, path audio VO |
| `vo/` | 6 VO mp3 + metadata JSON |
| `fonts/` | Bebas Neue, Anton, Poppins (di-install ke fontconfig oleh workflow) |
| `mix_audio.py` | Rakit VO jadi `out/audio_full.wav` (48 kHz mono, normalisasi peak −1 dBFS) |
| `.github/workflows/render.yml` | Workflow: install deps → mix audio → render → ffprobe + 3 frame QA → upload artifact |
| `requirements.txt` | `cairocffi`, `numpy` |

## Jalanin lewat GitHub Actions

Repo → **Actions** → **Render Persib Stickman** → **Run workflow**:

- `mode`: `test` (default) = potongan `seconds` detik pertama, 720×1280 · `full` = video penuh 60,167 s, 1080×1920
- `seconds`: durasi potongan mode test (default `10`, maks 60.167)

Hasil tiap run diupload sebagai artifact **`persib-render-<run_number>`** (retensi 14 hari):
`out/*.mp4`, `qa/ffprobe.json`, `qa/ffprobe.txt`, dan 3 frame PNG (`qa/frame_<t>s.png` di 15% / 50% / 85% durasi).
Ringkasan ffprobe juga muncul di halaman Summary run.

## Jalanin lokal

Butuh: python3, ffmpeg/ffprobe, `libcairo2`, fontconfig.

```bash
pip install -r requirements.txt
mkdir -p ~/.local/share/fonts && cp fonts/*.ttf ~/.local/share/fonts && fc-cache -f
python3 mix_audio.py out/audio_full.wav
python3 render_test.py out/test_720x1280.mp4 out/audio_full.wav 0 10   # potongan 0–10 s, 720×1280
python3 render.py video out/full_1080x1920.mp4 out/audio_full.wav      # full 60,167 s, 1080×1920
```
