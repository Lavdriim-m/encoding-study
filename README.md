# Hardware vs. software video encoding on an Apple M1

Code and data for the paper *"Hardware vs. Software Video Encoding with H.264, H.265 and AV1 on an
Apple M1"* (Lavdrim Mustafi, Seminar: Scientific Writing, University of Basel, HS 2026).

The experiment compares three software encoders (x264, x265, SVT-AV1) with the hardware encoders of
the Apple M1 media engine (VideoToolbox H.264 and H.265, each with and without B-frames). Every
encoder is run on six 10-second 1080p clips from three content types, and every encode is measured
for file size, encoding speed, quality (VMAF and PSNR) and share of B-frames. The encoders are then
compared by BD-rate: the difference in bitrate needed for the same quality.

**6 clips × (5 + 5 + 6 CRF levels + 4 hardware configurations × 5 bitrates) = 216 encodes.**

The measured results used in the paper are included in [`results/`](results/), so the analysis and
all figures can be reproduced without re-running the encodes.

---

## Contents

| File | Purpose |
|---|---|
| `config.py` | All experiment settings: clips, encoders, quality levels, BD-rate overlap rule |
| `common.py` | Shared helpers: folder paths, running FFmpeg/ffprobe, logging every command |
| `step1_prepare_clips.py` | Downloads the Xiph.org and UVG clips and converts every clip to 10 s, 1920×1080, 8-bit 4:2:0 Y4M |
| `step2_run_encodes.py` | Runs every encode and measures it (size, time, VMAF, PSNR, frame types); resumable |
| `step3_analyze.py` | BD-rates (per clip, per content type, over all clips), speed tables, summary and figures |
| `make_paper_assets.py` | Builds the figures and LaTeX tables used in the paper from `results/` |
| `setup.sh` | One-time setup on macOS: FFmpeg, 7-Zip, Python environment, hardware-encoder test |
| `run_all.sh` | Runs steps 1–3 in a row |
| `results/` | The measured data and analysis behind the paper (see below) |
| `own_footage/` | Place for the two screen recordings (`screen_1.mov`, `screen_2.mov`) |

## Requirements

- A Mac with Apple Silicon (the hardware encoders need the M1 media engine; the paper used a
  MacBook Pro 13" with M1, macOS 15.5)
- [Homebrew](https://brew.sh)
- About 25 GB of free disk space while the clips are prepared (the raw UVG downloads are deleted
  after conversion)

Versions used in the paper (from `results/environment.txt`): FFmpeg 9.0.2, x264 r3222, x265 4.3,
SVT-AV1 4.2.0, libvmaf 3.2.1.

## How to reproduce

```bash
git clone <this repository's URL>
cd encoding-study
chmod +x setup.sh run_all.sh
./setup.sh                 # installs FFmpeg + Python packages and tests the hardware encoders
```

Every line of the setup check should end in `ok`.

**Screen recordings.** The two screen clips are own recordings made with the macOS screen-recording
tool (Cmd+Shift+5): `screen_1` is a fast scroll through a Wikipedia article, `screen_2` a zoom out of
Basel and back in on North Macedonia in the satellite view of Google Maps. Save two such recordings
as `own_footage/screen_1.mov` and `own_footage/screen_2.mov`.

**Run the experiment** (2–4 hours on an M1; keep the charger plugged in and the Mac otherwise idle,
because encoding speed is measured):

```bash
./run_all.sh
```

Everything is resumable: stop with Ctrl+C and run the same command again to continue.
To run a single clip first as a test: `./run_all.sh --clips crowd_run`.

**Re-run only the analysis** on the included results:

```bash
./.venv/bin/python step3_analyze.py
./.venv/bin/python make_paper_assets.py --results results --out paper_assets
```

## Test clips

| Clip | Content type | Source |
|---|---|---|
| `crowd_run`, `park_joy` | Daylight fast motion | [Xiph.org test media (derf's collection)](https://media.xiph.org/video/derf/), uncompressed 1080p50 |
| `screen_1`, `screen_2` | Screen recording | Own recordings, 60 fps |
| `night_fast` (RaceNight), `night_slow` (Twilight) | Night / low light | [UVG dataset](https://tie-ultravideo.rd.tuni.fi/dataset.html), uncompressed 4K 50 fps, downscaled to 1080p |

The clips themselves are not included in this repository; `step1_prepare_clips.py` downloads them.
The UVG sequences are licensed CC BY-NC 3.0. If you use them, cite:
A. Mercat, M. Viitanen, and J. Vanne, "UVG dataset: 50/120fps 4K sequences for video codec analysis
and development," in *Proc. 11th ACM Multimedia Syst. Conf. (MMSys)*, Istanbul, Turkey, 2020,
pp. 297–302, doi: [10.1145/3339825.3394937](https://doi.org/10.1145/3339825.3394937).

## Method in brief

- **Software encoders:** quality set by CRF. x264 and x265 at preset `medium`, CRF 20/24/28/32/36;
  SVT-AV1 at preset 8, CRF 24/32/40/48/56/63.
- **Hardware encoders:** quality set by target bitrate. Five bitrates per clip, spaced evenly on a log
  scale from 0.8× the lowest to 1.6× the highest bitrate of the matching software encoder (x264 for
  H.264, x265 for H.265), so the curves overlap. `-allow_sw 0` makes FFmpeg fail instead of falling
  back to software. Each hardware encoder is run twice: with FFmpeg's default (no B-frames) and with
  `-bf 2`.
- **Quality:** VMAF (libvmaf, default model, mean over all frames) and luma PSNR against the
  uncompressed clip.
- **Speed:** frames divided by the wall-clock time of the FFmpeg command; one encode at a time.
- **BD-rate:** average gap in log-bitrate at equal quality over the range both curves cover, with
  straight lines between the measured points (Bjøntegaard's cubic fit is reported as a check).
  A comparison is only averaged if the two curves share at least 30 % of their combined quality
  range. Results over clips are summarised by the median (the mean is reported as well).

## Results folder

| File | Content |
|---|---|
| `results/results.csv` | One row per encode: clip, encoder, setting, bitrate, speed, VMAF, PSNR, share of B-frames |
| `results/bd_rates_per_clip.csv` | BD-rate for every comparison and clip, on VMAF and PSNR, with overlap |
| `results/speed.csv` | Mean encoding speed per clip and encoder |
| `results/summary.md` | All summary tables (BD-rates per research question and content type, speed, B-frames) |
| `results/figures/` | Figures produced by `step3_analyze.py` (PDF and PNG) |
| `results/environment.txt` | Hardware, macOS and software versions of the run |
| `results/commands.log` | Every FFmpeg command that was executed |
