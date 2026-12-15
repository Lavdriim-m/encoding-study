#!/usr/bin/env python3
"""
Step 2: run every encode and measure it.

For each clip:  3 software encoders (5 or 6 CRF levels each, see config.py), then the
4 hardware configurations (VideoToolbox H.264/H.265, with and without B-frames) x 5 bitrates.
For each encode we record: file size, bitrate, encoding time (wall clock), encoding speed (fps),
VMAF, PSNR (luma) and the share of B-frames.

Resumable: finished encodes are skipped, so you can stop with Ctrl+C and run again later.
Results are appended to results/results.csv after every single encode.

Options:
  --clips crowd_run,screen_1   only these clips
  --no-hardware                skip VideoToolbox (e.g. when testing on a non-Mac)
"""
import argparse
import csv
import json
import math
import platform
import re
import subprocess
import time
from datetime import datetime

import config
from common import (CLIPS_DIR, ENC_DIR, FFMPEG, RESULTS_CSV, RESULTS_DIR, VMAF_DIR,
                    ensure_dirs, frame_types, probe_video, run)

FIELDS = ["clip", "category", "encoder", "family", "kind", "rc", "level",
          "bytes", "bitrate_kbps", "frames", "fps", "encode_s", "encode_fps",
          "vmaf", "psnr_y", "pct_b_frames", "timestamp"]


# ---------------------------------------------------------------- bookkeeping
def load_results():
    if not RESULTS_CSV.exists():
        return []
    with open(RESULTS_CSV) as f:
        return list(csv.DictReader(f))


def append_result(row):
    new = not RESULTS_CSV.exists()
    with open(RESULTS_CSV, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def key(clip, enc, level):
    return f"{clip}|{enc}|{level}"


def write_environment():
    """Save tool versions and hardware: you need these for the Methods section."""
    lines = [f"date: {datetime.now().isoformat(timespec='seconds')}",
             f"platform: {platform.platform()}", f"machine: {platform.machine()}"]
    for cmd in (["sysctl", "-n", "machdep.cpu.brand_string"], ["sysctl", "-n", "hw.ncpu"],
                ["sw_vers"], [FFMPEG, "-hide_banner", "-version"],
                ["brew", "list", "--versions", "ffmpeg", "x264", "x265", "svt-av1", "libvmaf"]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
            lines.append(f"$ {' '.join(cmd)}\n{out}")
        except Exception:
            pass
    (RESULTS_DIR / "environment.txt").write_text("\n\n".join(lines) + "\n")


def check_tools(use_hw):
    enc = run([FFMPEG, "-hide_banner", "-encoders"], log=False).stdout
    flt = run([FFMPEG, "-hide_banner", "-filters"], log=False).stdout
    needed = [e["codec"] for e in config.SOFTWARE_ENCODERS.values()]
    if use_hw:
        needed += [e["codec"] for e in config.HARDWARE_ENCODERS.values()]
    missing = [c for c in needed if c not in enc]
    if " libvmaf " not in flt:
        missing.append("libvmaf (filter)")
    if missing:
        raise SystemExit("Your ffmpeg is missing: " + ", ".join(missing) +
                         "\nInstall the Homebrew build:  brew install ffmpeg")


# ---------------------------------------------------------------- measuring
def encode(src, out, codec, args, rc_args):
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-y", "-i", src, "-an",
           "-c:v", codec, *args, *rc_args, "-pix_fmt", "yuv420p", out]
    t0 = time.perf_counter()
    run(cmd)
    return time.perf_counter() - t0


def measure_quality(dist, ref, log_name):
    """VMAF (libvmaf, default model) and luma PSNR in one ffmpeg pass. Distorted input goes first."""
    graph = ("[0:v]setpts=PTS-STARTPTS,format=yuv420p,split=2[d1][d2];"
             "[1:v]setpts=PTS-STARTPTS,format=yuv420p,split=2[r1][r2];"
             f"[d1][r1]libvmaf=log_fmt=json:log_path={log_name}:n_threads={config.VMAF_THREADS}[vo];"
             "[d2][r2]psnr[po]")
    p = run([FFMPEG, "-hide_banner", "-nostdin", "-y", "-i", dist, "-i", ref,
             "-filter_complex", graph, "-map", "[vo]", "-map", "[po]", "-f", "null", "-"],
            cwd=VMAF_DIR)
    data = json.loads((VMAF_DIR / log_name).read_text())
    vmaf = float(data["pooled_metrics"]["vmaf"]["mean"])
    m = re.search(r"PSNR y:([0-9.]+|inf)", p.stderr)
    psnr = float(m.group(1)) if m and m.group(1) != "inf" else float("nan")
    return vmaf, psnr


def do_one(clip, info, enc_name, enc, rc, level, rc_args, kind):
    src = CLIPS_DIR / f"{clip['name']}.y4m"
    out = ENC_DIR / f"{clip['name']}__{enc_name}__{level}.mp4"
    secs = encode(src, out, enc["codec"], enc["args"], rc_args)
    size = out.stat().st_size
    duration = info["frames"] / info["fps"]
    vmaf, psnr = measure_quality(out, src, f"{clip['name']}__{enc_name}__{level}.json")
    ft = frame_types(out)
    n = sum(ft.values()) or 1
    row = {"clip": clip["name"], "category": clip["category"], "encoder": enc_name,
           "family": enc["family"], "kind": kind, "rc": rc, "level": level,
           "bytes": size, "bitrate_kbps": round(size * 8 / duration / 1000, 2),
           "frames": info["frames"], "fps": round(info["fps"], 3),
           "encode_s": round(secs, 3), "encode_fps": round(info["frames"] / secs, 2),
           "vmaf": round(vmaf, 4), "psnr_y": round(psnr, 4),
           "pct_b_frames": round(100 * ft["B"] / n, 1),
           "timestamp": datetime.now().isoformat(timespec="seconds")}
    append_result(row)
    return row


def safe_one(clip, info, enc_name, enc, rc, level, rc_args, kind):
    """Run one encode; on failure log it to results/failed.log and carry on with the rest."""
    try:
        return do_one(clip, info, enc_name, enc, rc, level, rc_args, kind)
    except Exception as e:  # noqa: BLE001
        msg = f"{datetime.now().isoformat(timespec='seconds')} {clip['name']} {enc_name} {level}: {e}"
        with open(RESULTS_DIR / "failed.log", "a") as f:
            f.write(msg + "\n")
        print(f"  ! FAILED, skipped: {clip['name']} {enc_name} {level} (see results/failed.log)")
        return None


def hw_ladder(rows, clip_name, match):
    rates = [float(r["bitrate_kbps"]) for r in rows
             if r["clip"] == clip_name and r["encoder"] == match]
    lo, hi = min(rates) * config.HW_RANGE[0], max(rates) * config.HW_RANGE[1]
    n = config.HW_LEVELS
    return [int(round(lo * (hi / lo) ** (i / (n - 1)))) for i in range(n)]   # geometric spacing, kbps


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips", help="comma-separated clip names (default: all prepared clips)")
    ap.add_argument("--no-hardware", action="store_true")
    a = ap.parse_args()
    use_hw = not a.no_hardware

    ensure_dirs()
    check_tools(use_hw)
    write_environment()

    clips = [c for c in config.CLIPS if (CLIPS_DIR / f"{c['name']}.y4m").exists()]
    if a.clips:
        wanted = set(a.clips.split(","))
        clips = [c for c in clips if c["name"] in wanted]
    if not clips:
        raise SystemExit("No prepared clips found. Run step1_prepare_clips.py first.")

    rows = load_results()
    done = {key(r["clip"], r["encoder"], r["level"]) for r in rows}
    total = len(clips) * (sum(len(e["crf"]) for e in config.SOFTWARE_ENCODERS.values()) +
                          (len(config.HARDWARE_ENCODERS) * config.HW_LEVELS if use_hw else 0))
    count, t_start = 0, time.time()
    print(f"{len(clips)} clips, {total} encodes planned ({len(done)} already done).\n")

    def progress(label):
        nonlocal count
        count += 1
        el = time.time() - t_start
        print(f"[{count:3d}/{total}] {label}  (elapsed {el / 60:.1f} min)", flush=True)

    for clip in clips:
        info = probe_video(CLIPS_DIR / f"{clip['name']}.y4m")
        for name, enc in config.SOFTWARE_ENCODERS.items():
            for crf in enc["crf"]:
                if key(clip["name"], name, crf) in done:
                    count += 1
                    continue
                r = safe_one(clip, info, name, enc, "crf", crf, ["-crf", str(crf)], "software")
                if r is None:
                    count += 1
                    continue
                rows.append(r)
                progress(f"{clip['name']:<10} {name:<8} crf {crf:<3} -> {r['bitrate_kbps']:>8} kbps  "
                         f"VMAF {r['vmaf']:6.2f}  {r['encode_fps']:7.1f} fps")
        if not use_hw:
            continue
        for name, enc in config.HARDWARE_ENCODERS.items():
            ladder = hw_ladder(rows, clip["name"], enc["match"])
            for kbps in ladder:
                if key(clip["name"], name, kbps) in done:
                    count += 1
                    continue
                r = safe_one(clip, info, name, enc, "bitrate", kbps, ["-b:v", f"{kbps}k"], "hardware")
                if r is None:
                    count += 1
                    continue
                rows.append(r)
                progress(f"{clip['name']:<10} {name:<8} {kbps:>6}k -> {r['bitrate_kbps']:>8} kbps  "
                         f"VMAF {r['vmaf']:6.2f}  {r['encode_fps']:7.1f} fps")

    print(f"\nAll done in {(time.time() - t_start) / 60:.1f} min. Next: python3 step3_analyze.py")


if __name__ == "__main__":
    main()
