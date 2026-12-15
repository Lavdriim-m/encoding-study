#!/usr/bin/env python3
"""
Step 1: build the six 10-second, 1080p, uncompressed test clips in clips/.

- Xiph clips (daylight fast motion) are downloaded (about 1.5 GB each) and converted.
- UVG clips (night) are downloaded as 4K raw video in a .7z archive (about 3.5 GB each),
  unpacked (about 7.5 GB each, temporarily), scaled to 1080p and the big files deleted.
- Your own clips (screen recordings) are cut from own_footage/ at the "start" second given
  in config.py, scaled to 1080p if needed, and forced to a constant frame rate.
Clips that already exist are skipped. Interrupted downloads resume. Run again any time.
"""
import shutil
import subprocess
import sys

import config
from common import CLIPS_DIR, FFMPEG, ROOT, ensure_dirs, probe_video, run

RAW_DIR = CLIPS_DIR / "raw"
XIPH_BASE = "https://media.xiph.org/video/derf/y4m/"
XIPH_NAMES = ["{n}_1080p50.y4m", "{n}_1080p.y4m"]      # both spellings have been used over the years
UVG_URL = "https://tie-ultravideo.rd.tuni.fi/video/{n}_3840x2160_50fps_420_8bit_YUV_RAW.7z"


def download(url, dest):
    """Resumable download; a .done marker records that the file is complete."""
    marker = dest.with_name(dest.name + ".done")
    if dest.exists() and marker.exists():
        return
    print(f"  downloading {url}")
    r = subprocess.run(["curl", "-fL", "-C", "-", "--retry", "3", "-o", str(dest), url])
    if r.returncode != 0:
        sys.exit(f"Download failed: {url}\nRun this step again to resume.")
    marker.touch()


def url_exists(url):
    return subprocess.run(["curl", "-sfIL", url], capture_output=True).returncode == 0


def find_7z():
    for c in ("7zz", "7z", "7za"):
        if shutil.which(c):
            return c
    sys.exit("7-Zip not found. Install it with:  brew install sevenzip")


def convert(src, dest, start, fps=None, input_args=()):
    vf = (f"scale={config.WIDTH}:{config.HEIGHT}:force_original_aspect_ratio=decrease:flags=lanczos,"
          f"pad={config.WIDTH}:{config.HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p")
    cmd = [FFMPEG, "-hide_banner", "-nostdin", "-y", *input_args, "-ss", str(start), "-i", src,
           "-t", str(config.DURATION_S), "-an", "-vf", vf]
    if fps:
        cmd += ["-fps_mode", "cfr", "-r", f"{fps:g}"]
    cmd += ["-f", "yuv4mpegpipe", "-strict", "-1", str(dest)]
    tmp = dest.with_suffix(".part.y4m")
    cmd[-1] = str(tmp)
    run(cmd)
    tmp.rename(dest)


def prepare_xiph(clip, dest):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for pattern in XIPH_NAMES:
        fname = pattern.format(n=clip["xiph"])
        raw = RAW_DIR / fname
        if (raw.with_name(raw.name + ".done")).exists() or url_exists(XIPH_BASE + fname):
            download(XIPH_BASE + fname, raw)
            convert(raw, dest, start=clip.get("start", 0))
            raw.unlink()
            raw.with_name(raw.name + ".done").unlink(missing_ok=True)
            return
    sys.exit(f"Could not find Xiph clip '{clip['xiph']}'. Download it from "
             f"https://media.xiph.org/video/derf/ into clips/raw/ and run again.")


def prepare_uvg(clip, dest):
    name = clip["uvg"]
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    archive = RAW_DIR / f"{name}.7z"
    unpack_dir = RAW_DIR / name
    download(UVG_URL.format(n=name), archive)
    yuv = sorted(unpack_dir.rglob("*.yuv")) if unpack_dir.exists() else []
    if not yuv:
        print(f"  unpacking {archive.name} (about 7.5 GB) ...")
        unpack_dir.mkdir(parents=True, exist_ok=True)
        run([find_7z(), "x", "-y", f"-o{unpack_dir}", archive])
        yuv = sorted(unpack_dir.rglob("*.yuv"))
    if not yuv:
        sys.exit(f"No .yuv file found inside {archive.name}")
    raw_input = ["-f", "rawvideo", "-pixel_format", "yuv420p", "-video_size", "3840x2160",
                 "-framerate", "50"]
    convert(yuv[0], dest, start=clip.get("start", 0), input_args=raw_input)
    shutil.rmtree(unpack_dir)                         # free ~7.5 GB
    archive.unlink()
    archive.with_name(archive.name + ".done").unlink(missing_ok=True)


def prepare_own(clip, dest, missing):
    src = ROOT / clip["file"]
    if not src.exists():
        missing.append(str(src.relative_to(ROOT)))
        print(f"  ! source not found: {src.relative_to(ROOT)} (skipped)")
        return False
    info = probe_video(src)
    fps = round(info["fps"]) if info["fps"] > 0 else 30   # force a constant frame rate
    convert(src, dest, start=clip.get("start", 0), fps=fps)
    return True


def main():
    ensure_dirs()
    (ROOT / "own_footage").mkdir(exist_ok=True)
    missing = []
    for clip in config.CLIPS:
        dest = CLIPS_DIR / f"{clip['name']}.y4m"
        if dest.exists():
            print(f"[skip] {dest.name} already exists")
            continue
        print(f"[clip] {clip['name']} ({clip['category']})")
        if "xiph" in clip:
            prepare_xiph(clip, dest)
        elif "uvg" in clip:
            prepare_uvg(clip, dest)
        elif not prepare_own(clip, dest, missing):
            continue
        info = probe_video(dest)
        print(f"  -> {dest.name}: {info['width']}x{info['height']}, {info['fps']:g} fps, "
              f"{info['frames']} frames")

    if RAW_DIR.exists() and not any(RAW_DIR.iterdir()):
        RAW_DIR.rmdir()
    if missing:
        print("\nAdd these files (or edit config.py) and run this step again:")
        for m in missing:
            print("  -", m)
    print("\nDone. Clips are in clips/. Watch one with:  ffplay clips/<name>.y4m")


if __name__ == "__main__":
    main()
