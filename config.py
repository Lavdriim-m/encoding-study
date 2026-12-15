"""
Experiment configuration: the ONLY file you normally edit.

Clips (3 content types x 2 clips)
---------------------------------
- Daylight fast motion: two uncompressed Xiph.org test clips (downloaded automatically).
- Night / low light:    two uncompressed UVG test clips (downloaded automatically):
                        RaceNight = horses racing at night, fast motion;
                        Twilight  = tram arriving at dusk, dark, slow motion.
                        (Alternative slow night clip: "CityAlley", a slow pan up a dark alley.)
- Screen recordings:    two 10-15 s recordings of your own Mac screen (Cmd+Shift+5),
                        saved in own_footage/ with the names below (or edit "file").
"start" = the second where the 10-second excerpt begins.
"""

DURATION_S = 10                 # length of every test clip, in seconds
WIDTH, HEIGHT = 1920, 1080      # every clip is converted to 1080p, 8-bit 4:2:0

CLIPS = [
    # name          category         source
    {"name": "crowd_run", "category": "fast_motion",  "xiph": "crowd_run"},
    {"name": "park_joy",  "category": "fast_motion",  "xiph": "park_joy"},
    # screen_1 = fast scroll through a Wikipedia article; screen_2 = Google Maps satellite zoom.
    # On screen_1, SVT-AV1 stays at VMAF >= 94 even at its lowest setting (AV1 screen-content tools),
    # so its curve covers only the top of the quality range: report that comparison separately.
    {"name": "screen_1",   "category": "screen",       "file": "own_footage/screen_1.mov",   "start": 0},
    {"name": "screen_2",   "category": "screen",       "file": "own_footage/screen_2.mov",   "start": 0},
    {"name": "night_fast", "category": "night",        "uvg": "RaceNight", "start": 0},
    {"name": "night_slow", "category": "night",        "uvg": "Twilight",  "start": 0},
]

# Software encoders: quality is set with CRF (Constant Rate Factor). Lower CRF = better quality, bigger file.
# Default presets, as stated in the Deliverable 1 scope.
SOFTWARE_ENCODERS = {
    "x264":   {"codec": "libx264",   "family": "H.264", "args": ["-preset", "medium"],
               "crf": [20, 24, 28, 32, 36]},
    "x265":   {"codec": "libx265",   "family": "H.265", "args": ["-preset", "medium", "-tag:v", "hvc1",
                                                                  "-x265-params", "log-level=error"],
               "crf": [20, 24, 28, 32, 36]},
    # CRF 63 (SVT-AV1's maximum) added after the first run: on easy clips CRF 56 still gave VMAF ~99,
    # so the AV1 curve barely overlapped the others in quality.
    "svtav1": {"codec": "libsvtav1", "family": "AV1",   "args": ["-preset", "8"],
               "crf": [24, 32, 40, 48, 56, 63]},
}

# Hardware encoders (Apple M1 media engine via VideoToolbox): quality is set with a target bitrate.
# The 5 target bitrates per clip are chosen automatically so they span the bitrates the matching
# software encoder produced on that clip ("match"); this guarantees the curves overlap for BD-rate.
# -allow_sw 0 makes ffmpeg fail instead of silently falling back to software.
HARDWARE_ENCODERS = {
    "vt_h264": {"codec": "h264_videotoolbox", "family": "H.264", "match": "x264",
                "args": ["-profile:v", "high", "-allow_sw", "0"]},
    "vt_hevc": {"codec": "hevc_videotoolbox", "family": "H.265", "match": "x265",
                "args": ["-profile:v", "main", "-allow_sw", "0", "-tag:v", "hvc1"]},
    # Same hardware encoders with B-frames switched on. ffmpeg's default for VideoToolbox is no
    # B-frames (0% measured in the first run), while x264/x265 use them by default.
    "vt_h264_bf": {"codec": "h264_videotoolbox", "family": "H.264", "match": "x264",
                   "args": ["-profile:v", "high", "-allow_sw", "0", "-bf", "2"]},
    "vt_hevc_bf": {"codec": "hevc_videotoolbox", "family": "H.265", "match": "x265",
                   "args": ["-profile:v", "main", "-allow_sw", "0", "-bf", "2", "-tag:v", "hvc1"]},
}
HW_LEVELS = 5
HW_RANGE = (0.8, 1.6)   # ladder spans [0.8 x lowest, 1.6 x highest] bitrate of the matching software encoder

VMAF_THREADS = 8        # the M1 has 8 CPU cores

# BD-rate is only meaningful where two curves overlap in quality. Comparisons whose overlap is
# below this share of the combined quality range are reported separately, not averaged.
MIN_OVERLAP = 0.3
