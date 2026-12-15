#!/usr/bin/env python3
"""
Build the figures and LaTeX tables used in the paper from the experiment results.

Reads   results/results.csv and results/bd_rates_per_clip.csv (written by step3_analyze.py)
Writes  <out>/figures/*.pdf   (vector figures sized for a 16 cm text width)
        <out>/tables/*.tex    (booktabs tables, \\input{} from main.tex)

Usage:  ./.venv/bin/python make_paper_assets.py --results results --out ../paper
All numbers in the paper's tables come from this script, so re-running it after a new
analysis updates the paper without copying numbers by hand.
"""
import argparse
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

# ---------------------------------------------------------------- shared look
# One style for every figure (lecture "Visualizing the data": consistent style, colorblind-safe
# Okabe-Ito palette, text readable when printed, lines not too thin). Each encoder keeps the same
# colour, marker and line style in every figure: solid = software, dashed = hardware,
# dotted = hardware with B-frames.
LABEL = {"x264": "x264 (H.264, SW)", "x265": "x265 (H.265, SW)", "svtav1": "SVT-AV1 (AV1, SW)",
         "vt_h264": "VideoToolbox H.264 (HW)", "vt_hevc": "VideoToolbox H.265 (HW)",
         "vt_h264_bf": "VideoToolbox H.264 + B-frames (HW)",
         "vt_hevc_bf": "VideoToolbox H.265 + B-frames (HW)"}
SHORT = {"x264": "x264", "x265": "x265", "svtav1": "SVT-AV1", "vt_h264": "VT H.264",
         "vt_hevc": "VT H.265", "vt_h264_bf": "VT H.264+B", "vt_hevc_bf": "VT H.265+B"}
ORDER = ["x264", "x265", "svtav1", "vt_h264", "vt_hevc", "vt_h264_bf", "vt_hevc_bf"]
RD_ORDER = ["x264", "x265", "svtav1", "vt_h264", "vt_hevc"]   # 5 lines per panel, not 7
COLOR = {"x264": "#0072B2", "x265": "#D55E00", "svtav1": "#009E73",          # Okabe-Ito
         "vt_h264": "#E69F00", "vt_hevc": "#CC79A7", "vt_h264_bf": "#56B4E9", "vt_hevc_bf": "#000000"}
MARKER = {"x264": "o", "x265": "s", "svtav1": "^", "vt_h264": "D", "vt_hevc": "v",
          "vt_h264_bf": "P", "vt_hevc_bf": "X"}
STYLE = {"x264": "-", "x265": "-", "svtav1": "-", "vt_h264": "--", "vt_hevc": "--",
         "vt_h264_bf": ":", "vt_hevc_bf": ":"}
CLIPS = ["crowd_run", "park_joy", "screen_1", "screen_2", "night_fast", "night_slow"]
CAT = {"crowd_run": "fast_motion", "park_joy": "fast_motion", "screen_1": "screen",
       "screen_2": "screen", "night_fast": "night", "night_slow": "night"}
CAT_LABEL = {"fast_motion": "Daylight fast motion", "screen": "Screen recording",
             "night": "Night / low light"}
# content types are not encoders, so they get greys + hatching (also readable in black and white)
CAT_FILL = {"fast_motion": "#d9d9d9", "screen": "#969696", "night": "#404040"}
CAT_HATCH = {"fast_motion": "", "screen": "////", "night": ""}
INK, MUTED, GRID = "#1f1f1e", "#4d4d4d", "#e0e0e0"
TEXTWIDTH_IN = 6.3  # 16 cm: A4 with 2.5 cm margins
FS, FS_SMALL = 8.5, 7.5  # font sizes at printed size (pt)

plt.rcParams.update({"pdf.fonttype": 42, "font.size": FS, "font.family": "DejaVu Sans",
                     "hatch.color": "white", "hatch.linewidth": 0.8})

# (test, reference, row label in the tables)
MAIN_ROWS = [
    ("RQ1", "x265", "x264", "x265 vs.\\ x264"),
    ("RQ1", "svtav1", "x264", "SVT-AV1 vs.\\ x264"),
    ("RQ1", "svtav1", "x265", "SVT-AV1 vs.\\ x265"),
    ("RQ2", "vt_h264", "x264", "VT H.264 vs.\\ x264"),
    ("RQ2", "vt_h264_bf", "x264", "VT H.264+B vs.\\ x264"),
    ("RQ2", "vt_hevc", "x265", "VT H.265 vs.\\ x265"),
    ("RQ2", "vt_hevc_bf", "x265", "VT H.265+B vs.\\ x265"),
    ("B", "vt_h264_bf", "vt_h264", "VT H.264+B vs.\\ VT H.264"),
    ("B", "vt_hevc_bf", "vt_hevc", "VT H.265+B vs.\\ VT H.265"),
]
CHART_PAIRS = [("x265", "x264"), ("svtav1", "x264"), ("svtav1", "x265"),
               ("vt_h264", "x264"), ("vt_h264_bf", "x264"), ("vt_hevc", "x265"), ("vt_hevc_bf", "x265")]


def style_axes(ax):
    ax.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(MUTED)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=MUTED, labelsize=FS_SMALL, width=0.8, length=3)


def plain_log_x(ax):
    ax.xaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())


def minus(text):
    return text.replace("-", "\u2212")


def save(fig, out, name):
    fig.savefig(out / f"{name}.pdf", bbox_inches="tight", pad_inches=0.02)
    fig.savefig(out / f"{name}.png", dpi=200, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


# ---------------------------------------------------------------- figures
def fig_rd(df, out):
    """Small multiples: one panel per clip, the five main encoders (B-frame variants are in the tables)."""
    fig, axes = plt.subplots(3, 2, figsize=(TEXTWIDTH_IN, 7.0))
    for ax, clip in zip(axes.flat, CLIPS):
        g = df[df["clip"] == clip]
        for enc in RD_ORDER:
            e = g[g.encoder == enc].sort_values("bitrate_kbps")
            ax.plot(e.bitrate_kbps / 1000, e.vmaf, STYLE[enc], color=COLOR[enc], marker=MARKER[enc],
                    markersize=4.5, linewidth=1.5, label=LABEL[enc])
        ax.set_xscale("log")
        plain_log_x(ax)
        ax.set_ylim(30, 102)
        ax.set_title(f"{clip}  ({CAT_LABEL[CAT[clip]].lower()})", fontsize=FS, color=INK, loc="left")
        style_axes(ax)
    for ax in axes[-1]:
        ax.set_xlabel("Bitrate (Mbit/s, log scale)", fontsize=FS, color=INK)
    for ax in axes[:, 0]:
        ax.set_ylabel("VMAF (0\u2013100)", fontsize=FS, color=INK)
    h, lab = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, frameon=False, fontsize=FS_SMALL,
               bbox_to_anchor=(0.5, -0.005), handlelength=2.8, columnspacing=1.4)
    fig.tight_layout(rect=(0, 0.06, 1, 1), h_pad=1.2, w_pad=1.0)
    save(fig, out, "rd_curves")


def fig_bd_by_category(bd, out):
    """Grouped bars = mean of the two clips of a content type; whiskers = the two clip values."""
    used = bd[bd.used]
    cats = ["fast_motion", "screen", "night"]
    fig, ax = plt.subplots(figsize=(TEXTWIDTH_IN, 3.4))
    width = 0.8 / len(cats)
    for i, cat in enumerate(cats):
        x = np.arange(len(CHART_PAIRS)) + (i - 1) * width
        means, lo, hi = [], [], []
        for t, r in CHART_PAIRS:
            v = used[(used.test == t) & (used.reference == r) & (used.category == cat)].bd_rate_pct
            means.append(v.mean())
            lo.append(v.mean() - v.min() if len(v) else np.nan)
            hi.append(v.max() - v.mean() if len(v) else np.nan)
        bars = ax.bar(x, means, width * 0.9, color=CAT_FILL[cat], hatch=CAT_HATCH[cat],
                      edgecolor="white", linewidth=0.5, label=CAT_LABEL[cat], zorder=2)
        ax.errorbar(x, means, yerr=[lo, hi], fmt="none", ecolor=INK, elinewidth=0.9, capsize=2,
                    zorder=3)
        for b, v, down, up in zip(bars, means, lo, hi):
            if math.isnan(v):
                continue
            # label sits beyond the end of the whisker, so it never overlaps the bar or whisker
            end = v + (0 if math.isnan(up) else up) if v >= 0 else v - (0 if math.isnan(down) else down)
            ax.annotate(minus(f"{v:+.0f}"), (b.get_x() + b.get_width() / 2, end),
                        xytext=(0, 2 if v >= 0 else -9), textcoords="offset points",
                        ha="center", fontsize=6.3, color=INK)
    ax.axhline(0, color=INK, linewidth=0.9)
    ax.set_xticks(np.arange(len(CHART_PAIRS)))
    ax.set_xticklabels([f"{SHORT[t]}\nvs. {SHORT[r]}" for t, r in CHART_PAIRS], fontsize=FS_SMALL)
    ax.set_ylabel("BD-rate on VMAF (%)\n(< 0: fewer bits than reference)", fontsize=FS, color=INK)
    ax.set_ylim(-125, 520)
    style_axes(ax)
    ax.legend(frameon=False, fontsize=FS_SMALL, loc="upper left")
    fig.tight_layout()
    save(fig, out, "bd_rate_by_category")


def fig_tradeoff(bd, speed, out):
    """x = mean encoding speed (whiskers: slowest to fastest clip), y = median BD-rate vs. x264."""
    used = bd[bd.used & (bd.reference == "x264")]
    sp = speed.groupby("encoder").encode_fps.agg(["mean", "min", "max"])
    pts = {"x264": 0.0}
    for enc in ORDER[1:]:
        v = used[used.test == enc].bd_rate_pct.median()
        if not math.isnan(v):
            pts[enc] = v
    # label offsets (points) chosen by hand so the four hardware labels do not collide
    off = {"x264": (8, -14), "x265": (6, 7), "svtav1": (6, 7), "vt_h264": (8, -14),
           "vt_hevc": (-74, 8), "vt_h264_bf": (10, 8), "vt_hevc_bf": (-30, 9)}
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for enc, v in pts.items():
        m, a, b = sp.loc[enc, "mean"], sp.loc[enc, "min"], sp.loc[enc, "max"]
        ax.errorbar(m, v, xerr=[[m - a], [b - m]], fmt="none", ecolor=COLOR[enc], elinewidth=1.2,
                    capsize=2.5, zorder=2)
        ax.scatter(m, v, s=45, color=COLOR[enc], marker=MARKER[enc], zorder=3,
                   edgecolor="white", linewidth=0.8)
        text = "x264 (reference)" if enc == "x264" else SHORT[enc] + " (" + minus(f"{v:+.0f}") + "%)"
        ax.annotate(text, (m, v), xytext=off[enc], textcoords="offset points", fontsize=FS_SMALL,
                    color=INK)
    ax.axhline(0, color=MUTED, linewidth=0.8)
    ax.set_xlim(0, 215)
    ax.set_ylim(-50, 110)
    ax.set_xlabel("Encoding speed (frames per second)  \u2192  faster", fontsize=FS, color=INK)
    ax.set_ylabel("Median BD-rate vs. x264 (%)\n\u2193 smaller files at equal VMAF", fontsize=FS,
                  color=INK)
    style_axes(ax)
    fig.tight_layout()
    save(fig, out, "tradeoff")
    return pts, sp["mean"]


# ---------------------------------------------------------------- tables
def fmt(v, plus=True, nd=1):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "--"
    s = f"{v:+.{nd}f}" if plus else f"{v:.{nd}f}"
    return s.replace("-", "$-$") if s.startswith("-") else s


def table_main(bd_v, bd_p, out):
    lines = [r"\begin{tabular}{@{}llrrrrc@{}}", r"\toprule",
             r" & & \multicolumn{3}{c}{BD-rate on VMAF (\%)} & PSNR (\%) & \\",
             r"\cmidrule(lr){3-5}\cmidrule(lr){6-6}",
             r"RQ & Comparison (test vs.\ reference) & Median & Mean & Cubic fit & Median & Clips \\",
             r"\midrule"]
    prev = None
    for rq, t, r, lab in MAIN_ROWS:
        v = bd_v[(bd_v.test == t) & (bd_v.reference == r)]
        p = bd_p[(bd_p.test == t) & (bd_p.reference == r)]
        vu, pu = v[v.used], p[p.used]
        if prev is not None and rq != prev:
            lines.append(r"\addlinespace")
        rq_lab = {"RQ1": "RQ1", "RQ2": "RQ2", "B": "B-fr."}[rq] if rq != prev else ""
        lines.append(f"{rq_lab} & {lab} & {fmt(vu.bd_rate_pct.median())} & {fmt(vu.bd_rate_pct.mean())} & "
                     f"{fmt(vu.bd_cubic_pct.median())} & {fmt(pu.bd_rate_pct.median())} & "
                     f"{len(vu)}/{len(v)} \\\\")
        prev = rq
    lines += [r"\bottomrule", r"\end{tabular}"]
    (out / "bd_main.tex").write_text("\n".join(lines) + "\n")


def table_per_clip(bd_v, out):
    head = " & ".join(c.replace("_", r"\_") for c in CLIPS)
    lines = [r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
             r" & \multicolumn{2}{c}{Daylight fast motion} & \multicolumn{2}{c}{Screen recording} & "
             r"\multicolumn{2}{c}{Night / low light} \\",
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
             f"Comparison & {head} \\\\", r"\midrule"]
    prev = None
    for rq, t, r, lab in MAIN_ROWS:
        if prev is not None and rq != prev:
            lines.append(r"\addlinespace")
        cells = []
        for c in CLIPS:
            row = bd_v[(bd_v.test == t) & (bd_v.reference == r) & (bd_v["clip"] == c)]
            if row.empty:
                cells.append("--")
                continue
            row = row.iloc[0]
            cells.append(fmt(row.bd_rate_pct) + ("" if row.used else r"$^\dagger$"))
        lines.append(f"{lab} & " + " & ".join(cells) + r" \\")
        prev = rq
    lines += [r"\bottomrule", r"\end{tabular}"]
    (out / "bd_per_clip.tex").write_text("\n".join(lines) + "\n")


def table_speed(df, speed, out):
    sp = speed.groupby("encoder").encode_fps.agg(["mean", "min", "max"])
    bf = df.groupby("encoder").pct_b_frames.mean()
    partner = {"vt_h264": "x264", "vt_hevc": "x265", "vt_h264_bf": "x264", "vt_hevc_bf": "x265"}
    lines = [r"\begin{tabular}{@{}llrrrr@{}}", r"\toprule",
             r"Encoder & Type & Mean fps & Range (fps) & Speed-up & B-frames (\%) \\", r"\midrule"]
    fastest = {sp.loc[[e for e in ORDER if not e.startswith("vt")], "mean"].idxmax(),
               sp.loc[[e for e in ORDER if e.startswith("vt")], "mean"].idxmax()}
    for enc in ORDER:
        kind = "HW" if enc.startswith("vt") else "SW"
        su = f"{sp.loc[enc, 'mean'] / sp.loc[partner[enc], 'mean']:.1f}$\\times$ {partner[enc]}" \
            if enc in partner else "--"
        b = "n/a" if enc == "svtav1" else f"{bf[enc]:.1f}"
        mean = f"{sp.loc[enc, 'mean']:.1f}"
        mean = f"\\textbf{{{mean}}}" if enc in fastest else mean
        lines.append(f"{SHORT[enc]} & {kind} & {mean} & "
                     f"{sp.loc[enc, 'min']:.0f}--{sp.loc[enc, 'max']:.0f} & {su} & {b} \\\\")
        if enc == "svtav1":
            lines.append(r"\addlinespace")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (out / "speed.tex").write_text("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="../paper")
    a = ap.parse_args()
    res, out = Path(a.results), Path(a.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    (out / "tables").mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(res / "results.csv").drop_duplicates(subset=["clip", "encoder", "level"], keep="last")
    df = df[df["clip"].isin(CLIPS)]
    bd = pd.read_csv(res / "bd_rates_per_clip.csv")
    bd = bd[bd["clip"].isin(CLIPS)]
    bd["used"] = bd["used"].astype(str) == "True"
    bd_v, bd_p = bd[bd.metric == "vmaf"], bd[bd.metric == "psnr_y"]
    speed = df.groupby(["clip", "encoder"]).encode_fps.mean().reset_index()

    fig_rd(df, out / "figures")
    fig_bd_by_category(bd_v, out / "figures")
    pts, sp = fig_tradeoff(bd_v, speed, out / "figures")
    table_main(bd_v, bd_p, out / "tables")
    table_per_clip(bd_v, out / "tables")
    table_speed(df, speed, out / "tables")

    print("Trade-off points (median BD-rate vs x264, mean fps):")
    for e, v in pts.items():
        print(f"  {e:<11} {v:+7.1f}%  {sp[e]:6.1f} fps")
    print(f"Encodes: {len(df)}; figures and tables written to {out.resolve()}")


if __name__ == "__main__":
    main()
