"""Shared helpers: paths, running ffmpeg/ffprobe, logging the exact commands for the Methods section."""
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CLIPS_DIR = ROOT / "clips"
ENC_DIR = ROOT / "encodes"
VMAF_DIR = ROOT / "vmaf_logs"
RESULTS_DIR = ROOT / "results"
FIG_DIR = RESULTS_DIR / "figures"
RESULTS_CSV = RESULTS_DIR / "results.csv"
COMMAND_LOG = RESULTS_DIR / "commands.log"

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def ensure_dirs():
    for d in (CLIPS_DIR, ENC_DIR, VMAF_DIR, RESULTS_DIR, FIG_DIR):
        d.mkdir(parents=True, exist_ok=True)


def run(cmd, cwd=None, log=True, check=True):
    """Run a command, append it to commands.log, return CompletedProcess (text mode)."""
    if log:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(COMMAND_LOG, "a") as f:
            f.write(" ".join(shlex.quote(str(c)) for c in cmd) + "\n")
    p = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True)
    if check and p.returncode != 0:
        sys.stderr.write("\nCommand failed:\n  " + " ".join(map(str, cmd)) + "\n")
        sys.stderr.write(p.stderr[-3000:] + "\n")
        raise RuntimeError(f"command failed with exit code {p.returncode}")
    return p


def probe_video(path):
    """Return dict with width, height, fps (float), frames (int), pix_fmt."""
    p = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_packets",
             "-show_entries", "stream=width,height,r_frame_rate,pix_fmt,nb_read_packets",
             "-of", "json", path], log=False)
    s = json.loads(p.stdout)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"width": int(s["width"]), "height": int(s["height"]),
            "fps": float(num) / float(den), "frames": int(s["nb_read_packets"]),
            "pix_fmt": s.get("pix_fmt", "")}


def frame_types(path):
    """Count I/P/B frames in an encoded file (decodes it once)."""
    p = run([FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "frame=pict_type", "-of", "csv=p=0", path], log=False)
    counts = {"I": 0, "P": 0, "B": 0}
    for line in p.stdout.split():
        t = line.strip().strip(",")
        if t in counts:
            counts[t] += 1
    return counts
