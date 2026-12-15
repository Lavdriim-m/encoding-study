#!/usr/bin/env bash
# One-time setup on the MacBook: installs ffmpeg (with x264, x265, SVT-AV1, libvmaf) and the
# Python packages for the analysis, then checks that the M1 hardware encoders respond.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew is not installed. Install it from https://brew.sh and run this script again."
  exit 1
fi

echo "==> Installing ffmpeg and 7-Zip via Homebrew (takes a few minutes the first time)"
brew install ffmpeg
brew install sevenzip || brew install p7zip

echo "==> Creating Python environment in .venv"
python3 -m venv .venv
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet numpy pandas matplotlib

echo "==> Checking encoders"
# read the full lists first: piping into "grep -q" can end early and trip "pipefail"
ENCODERS="$(ffmpeg -hide_banner -encoders 2>/dev/null || true)"
FILTERS="$(ffmpeg -hide_banner -filters 2>/dev/null || true)"
for enc in libx264 libx265 libsvtav1 h264_videotoolbox hevc_videotoolbox; do
  if grep -q " $enc " <<<"$ENCODERS"; then echo "   ok  $enc"; else echo "   MISSING  $enc"; fi
done
if grep -q " libvmaf " <<<"$FILTERS"; then echo "   ok  libvmaf"; else echo "   MISSING  libvmaf"; fi

echo "==> Testing the hardware encoders on a 2-second test pattern"
for enc in h264_videotoolbox hevc_videotoolbox; do
  if ffmpeg -hide_banner -loglevel error -nostdin -y -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 2 \
       -c:v "$enc" -b:v 4000k -allow_sw 0 -f null - ; then
    echo "   ok  $enc runs on the M1 media engine"
  else
    echo "   FAILED  $enc"
  fi
done

mkdir -p own_footage
echo
echo "Setup complete. Next:"
echo "  1. Put 2 screen recordings into own_footage/ (screen_1.mov, screen_2.mov)"
echo "  2. ./run_all.sh"
