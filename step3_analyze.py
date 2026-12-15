#!/usr/bin/env python3
"""
Step 3: turn results/results.csv into the numbers and figures for the paper.

Outputs (in results/):
  summary.md                 all tables, ready to paste into notes / slides
  bd_rates_per_clip.csv      BD-rate for every comparison and clip
  speed.csv                  encoding speed per encoder and clip
  figures/rd_curves.(png|pdf)          quality vs. bitrate, one panel per clip   (main figure)
  figures/bd_rate_by_category.(png|pdf) RQ1-RQ3 savings by content type
  figures/speed.(png|pdf)              encoding speed per encoder               (RQ2)
  figures/tradeoff.(png|pdf)           compression vs. speed                     (RQ2)

BD-rate follows Bjøntegaard [13]: the mean gap in log(bitrate) between two curves over their
overlapping quality range, converted into a % bitrate change. Main method: straight lines between
the measured points, because VMAF saturates near 100 and the original cubic fit then overshoots
(after run 2 it gave +7% for SVT-AV1 vs x264 on screen_2 where every measured point favours AV1).
The cubic fit is still computed and reported as a cross-check (bd_cubic_pct).
Negative = the tested encoder needs FEWER bits than the reference for the same quality.
Works on partial results too.
"""
import math

import matplotlib
import matplotlib.ticker
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import config  # noqa: E402
from common import FIG_DIR, RESULTS_CSV, RESULTS_DIR  # noqa: E402

LABEL = {"x264": "x264 (H.264, SW)", "x265": "x265 (H.265, SW)", "svtav1": "SVT-AV1 (AV1, SW)",
         "vt_h264": "VideoToolbox H.264 (HW)", "vt_hevc": "VideoToolbox H.265 (HW)",
         "vt_h264_bf": "VideoToolbox H.264 + B-frames (HW)",
         "vt_hevc_bf": "VideoToolbox H.265 + B-frames (HW)"}
SHORT = {"x264": "x264", "x265": "x265", "svtav1": "SVT-AV1", "vt_h264": "VT H.264",
         "vt_hevc": "VT H.265", "vt_h264_bf": "VT H.264 +B", "vt_hevc_bf": "VT H.265 +B"}
ORDER = ["x264", "x265", "svtav1", "vt_h264", "vt_hevc", "vt_h264_bf", "vt_hevc_bf"]
# Validated categorical palette (slots 1-7), fixed order; markers + line style carry identity too.
COLOR = {"x264": "#2a78d6", "x265": "#eb6834", "svtav1": "#1baf7a",
         "vt_h264": "#eda100", "vt_hevc": "#e87ba4", "vt_h264_bf": "#008300", "vt_hevc_bf": "#6250d6"}
MARKER = {"x264": "o", "x265": "s", "svtav1": "^", "vt_h264": "D", "vt_hevc": "v",
          "vt_h264_bf": "P", "vt_hevc_bf": "X"}
STYLE = {"x264": "-", "x265": "-", "svtav1": "-", "vt_h264": "--", "vt_hevc": "--",
         "vt_h264_bf": ":", "vt_hevc_bf": ":"}
CAT_LABEL = {"fast_motion": "Daylight fast motion", "screen": "Screen recording",
             "night": "Night / low light", "talking_head": "Talking head"}
CAT_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]

# (test, reference, research question)
PAIRS = [("x265", "x264", "RQ1"), ("svtav1", "x264", "RQ1"), ("svtav1", "x265", "RQ1"),
         ("vt_h264", "x264", "RQ2"), ("vt_hevc", "x265", "RQ2"), ("vt_hevc", "x264", "RQ2"),
         ("vt_h264_bf", "x264", "RQ2"), ("vt_hevc_bf", "x265", "RQ2"), ("vt_hevc_bf", "x264", "RQ2"),
         ("vt_h264_bf", "vt_h264", "RQ2 B-frames"), ("vt_hevc_bf", "vt_hevc", "RQ2 B-frames")]
# Comparisons shown in the BD-rate bar chart (one group each)
CHART_PAIRS = [("x265", "x264"), ("svtav1", "x264"), ("svtav1", "x265"),
               ("vt_h264", "x264"), ("vt_h264_bf", "x264"), ("vt_hevc", "x265"), ("vt_hevc_bf", "x265")]
MIN_OVERLAP = getattr(config, "MIN_OVERLAP", 0.3)

INK, MUTED, GRID = "#1f1f1e", "#5f5e58", "#e4e3de"


def plain_log_x(ax):
    """Log x-axis with plain numbers (100, 1000) instead of 10^2."""
    fmt = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}")
    ax.xaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=(1.0, 2.0, 5.0)))
    ax.xaxis.set_major_formatter(fmt)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())


def style_axes(ax):
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelsize=9)


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(FIG_DIR / f"{name}.{ext}", dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- BD-rate (Bjøntegaard)
def bd_rate(rate_ref, q_ref, rate_test, q_test):
    """% bitrate change of test vs. reference at equal quality, plus overlap info."""
    rate_ref, q_ref = np.asarray(rate_ref, float), np.asarray(q_ref, float)
    rate_test, q_test = np.asarray(rate_test, float), np.asarray(q_test, float)
    if len(q_ref) < 4 or len(q_test) < 4:
        return math.nan, 0.0
    lo, hi = max(q_ref.min(), q_test.min()), min(q_ref.max(), q_test.max())
    if hi <= lo:
        return math.nan, 0.0
    p_ref = np.polyfit(q_ref, np.log(rate_ref), 3)
    p_test = np.polyfit(q_test, np.log(rate_test), 3)
    i_ref, i_test = np.polyint(p_ref), np.polyint(p_test)
    avg_ref = (np.polyval(i_ref, hi) - np.polyval(i_ref, lo)) / (hi - lo)
    avg_test = (np.polyval(i_test, hi) - np.polyval(i_test, lo)) / (hi - lo)
    overlap = (hi - lo) / (max(q_ref.max(), q_test.max()) - min(q_ref.min(), q_test.min()))
    return (math.exp(avg_test - avg_ref) - 1) * 100, overlap


def bd_rate_linear(rate_ref, q_ref, rate_test, q_test):
    """Robustness check: same idea as bd_rate, but straight lines between the measured points
    instead of one fitted cubic curve. It cannot overshoot when points bunch up near VMAF 100."""
    q_ref, r_ref = np.asarray(q_ref, float), np.log(np.asarray(rate_ref, float))
    q_test, r_test = np.asarray(q_test, float), np.log(np.asarray(rate_test, float))
    o1, o2 = np.argsort(q_ref), np.argsort(q_test)
    q_ref, r_ref, q_test, r_test = q_ref[o1], r_ref[o1], q_test[o2], r_test[o2]
    lo, hi = max(q_ref.min(), q_test.min()), min(q_ref.max(), q_test.max())
    if hi <= lo:
        return math.nan
    grid = np.linspace(lo, hi, 500)
    gap = np.interp(grid, q_test, r_test) - np.interp(grid, q_ref, r_ref)
    return (math.exp(gap.mean()) - 1) * 100


def compute_bd(df, metric):
    rows = []
    for clip, g in df.groupby("clip"):
        cat = g["category"].iloc[0]
        for test, ref, rq in PAIRS:
            a, b = g[g.encoder == ref].sort_values(metric), g[g.encoder == test].sort_values(metric)
            if len(a) < 4 or len(b) < 4:
                continue
            cubic, ov = bd_rate(a.bitrate_kbps, a[metric], b.bitrate_kbps, b[metric])
            bd = bd_rate_linear(a.bitrate_kbps, a[metric], b.bitrate_kbps, b[metric])   # main method
            rows.append({"rq": rq, "clip": clip, "category": cat, "test": test, "reference": ref,
                         "metric": metric, "bd_rate_pct": round(bd, 2), "bd_cubic_pct": round(cubic, 2),
                         "overlap": round(ov, 2),
                         "used": bool(ov >= MIN_OVERLAP and not math.isnan(bd))})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- figures
def fig_rd(df):
    clips = [c["name"] for c in config.CLIPS if c["name"] in set(df["clip"])]
    n = len(clips)
    cols = 3 if n > 2 else n
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(4.2 * cols, 3.4 * rows), squeeze=False)
    for ax, clip in zip(axes.flat, clips):
        g = df[df["clip"] == clip]
        for enc in ORDER:
            e = g[g.encoder == enc].sort_values("bitrate_kbps")
            if e.empty:
                continue
            ax.plot(e.bitrate_kbps, e.vmaf, STYLE[enc], color=COLOR[enc], marker=MARKER[enc],
                    markersize=5, linewidth=1.8, label=LABEL[enc])
        ax.set_xscale("log")
        plain_log_x(ax)
        ax.set_title(f"{clip}  ·  {CAT_LABEL.get(g.category.iloc[0], g.category.iloc[0])}",
                     fontsize=10, color=INK, loc="left")
        ax.set_xlabel("Bitrate (kbps, log scale)", fontsize=9, color=MUTED)
        ax.set_ylabel("VMAF", fontsize=9, color=MUTED)
        style_axes(ax)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    handles, labels = axes.flat[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=min(4, len(labels)), frameon=False,
               fontsize=9, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, "rd_curves")


def fig_bd_by_category(bd):
    if bd.empty:
        return
    bd = bd[bd.used]
    if bd.empty:
        return
    agg = bd.groupby(["test", "reference", "category"]).bd_rate_pct.mean().reset_index()
    cats = [c for c in CAT_LABEL if c in set(agg.category)] + \
        sorted(c for c in set(agg.category) if c not in CAT_LABEL)
    pairs = [(t, r) for t, r in CHART_PAIRS if ((agg.test == t) & (agg.reference == r)).any()]
    fig, ax = plt.subplots(figsize=(1.6 * len(pairs) + 2.5, 3.8))
    width = 0.8 / max(1, len(cats))
    for i, cat in enumerate(cats):
        vals = [agg[(agg.test == t) & (agg.reference == r) & (agg.category == cat)].bd_rate_pct.mean()
                for t, r in pairs]
        x = np.arange(len(pairs)) + (i - (len(cats) - 1) / 2) * width
        bars = ax.bar(x, vals, width * 0.92, color=CAT_COLORS[i % len(CAT_COLORS)],
                      label=CAT_LABEL.get(cat, cat))
        for b, v in zip(bars, vals):
            if not math.isnan(v):
                ax.annotate(f"{v:+.0f}%", (b.get_x() + b.get_width() / 2, v),
                            xytext=(0, 3 if v >= 0 else -11), textcoords="offset points",
                            ha="center", fontsize=8, color=INK)
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.set_xticks(np.arange(len(pairs)))
    ax.set_xticklabels([f"{SHORT[t]}\nvs {SHORT[r]}" for t, r in pairs], fontsize=8.5)
    ax.set_ylabel("BD-rate (%)  ·  below 0 = fewer bits", fontsize=9, color=MUTED)
    style_axes(ax)
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    save(fig, "bd_rate_by_category")


def fig_speed(speed):
    s = speed.groupby("encoder").encode_fps.mean().reindex([e for e in ORDER if e in set(speed.encoder)])
    fig, ax = plt.subplots(figsize=(6.5, 3.4))
    bars = ax.barh([LABEL[e] for e in s.index], s.values, color=[COLOR[e] for e in s.index], height=0.6)
    for b, v in zip(bars, s.values):
        ax.annotate(f"{v:.0f} fps", (v, b.get_y() + b.get_height() / 2), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_xlim(0, s.max() * 1.18)
    ax.invert_yaxis()
    ax.set_xlabel("Mean encoding speed (frames per second)", fontsize=9, color=MUTED)
    style_axes(ax)
    fig.tight_layout()
    save(fig, "speed")


def fig_tradeoff(bd_all, speed):
    """x = speed, y = BD-rate vs x264 (mean over clips). Down-right is better."""
    ref_rows = []
    for enc in ORDER:
        if enc == "x264":
            ref_rows.append(("x264", 0.0))
            continue
        v = bd_all[(bd_all.test == enc) & (bd_all.reference == "x264") & bd_all.used].bd_rate_pct.mean()
        if not math.isnan(v):
            ref_rows.append((enc, v))
    if len(ref_rows) < 2:
        return
    sp = speed.groupby("encoder").encode_fps.mean()
    fig, ax = plt.subplots(figsize=(6.2, 4))
    for enc, v in ref_rows:
        if enc not in sp:
            continue
        ax.scatter(sp[enc], v, s=70, color=COLOR[enc], marker=MARKER[enc], zorder=3,
                   edgecolor="white", linewidth=1.5, label=LABEL[enc])
        ax.annotate(SHORT[enc], (sp[enc], v), xytext=(7, 4),
                    textcoords="offset points", fontsize=8.5, color=INK)
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.set_xscale("log")
    plain_log_x(ax)
    ax.margins(x=0.3, y=0.15)
    ax.set_xlabel("Mean encoding speed (fps, log scale)  →  faster", fontsize=9, color=MUTED)
    ax.set_ylabel("BD-rate vs. x264 (%)  ·  lower = smaller files", fontsize=9, color=MUTED)
    style_axes(ax)
    ax.legend(frameon=False, fontsize=8, loc="best")
    fig.tight_layout()
    save(fig, "tradeoff")


# ---------------------------------------------------------------- tables
def md_table(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def main():
    if not RESULTS_CSV.exists():
        raise SystemExit("No results yet. Run step2_run_encodes.py first.")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RESULTS_CSV)
    df = df.drop_duplicates(subset=["clip", "encoder", "level"], keep="last")
    active = [c["name"] for c in config.CLIPS]
    dropped = sorted(set(df["clip"]) - set(active))
    if dropped:
        print(f"Not analysed (kept in results.csv, not listed in config.py): {', '.join(dropped)}")
    df = df[df["clip"].isin(active)]

    bd_vmaf, bd_psnr = compute_bd(df, "vmaf"), compute_bd(df, "psnr_y")
    bd_all = pd.concat([bd_vmaf, bd_psnr])
    bd_all.to_csv(RESULTS_DIR / "bd_rates_per_clip.csv", index=False)

    speed = df.groupby(["clip", "encoder"]).encode_fps.mean().reset_index()
    speed.to_csv(RESULTS_DIR / "speed.csv", index=False)

    fig_rd(df)
    fig_bd_by_category(bd_vmaf)
    fig_speed(speed)
    fig_tradeoff(bd_vmaf, speed)

    # ---- summary.md
    parts = ["# Results summary\n",
             f"Encodes analysed: {len(df)}  ·  clips: {df['clip'].nunique()}  ·  encoders: "
             f"{', '.join(e for e in ORDER if e in set(df.encoder))}\n"]

    if not bd_vmaf.empty:
        used_v = bd_vmaf[bd_vmaf.used]
        t = (used_v.groupby(["rq", "test", "reference"])
             .agg(mean_bd_rate_pct=("bd_rate_pct", "mean"), median_bd_rate_pct=("bd_rate_pct", "median"),
                  median_cubic_check=("bd_cubic_pct", "median"),
                  clips_used=("clip", "nunique"))
             .round(2).reset_index())
        tot = bd_vmaf.groupby(["test", "reference"])["clip"].nunique().rename("clips_total").reset_index()
        t = t.merge(tot, on=["test", "reference"], how="left")
        t["test"] = t["test"].map(LABEL)
        t["reference"] = t["reference"].map(LABEL)
        parts += ["## BD-rate on VMAF over clips (negative = fewer bits than the reference)\n",
                  f"Only comparisons whose curves overlap on at least {MIN_OVERLAP:.0%} of the combined "
                  "quality range are averaged; the others are listed further down. "
                  "BD-rate = mean log-bitrate gap at equal quality, with straight lines between the measured points. "
                  "median_cubic_check = the same median with Bjøntegaard's original cubic fit [13] "
                  "(cross-check; it overshoots when points bunch up near VMAF 100).\n",
                  md_table(t), ""]
        pc = bd_vmaf.copy()
        pc["value"] = pc.apply(lambda r: (f"{r.bd_rate_pct:+.1f}" if r.used or abs(r.bd_rate_pct) < 1000
                                          else "n/a") + ("" if r.used else " *"), axis=1)
        pc["comparison"] = pc["test"].map(SHORT) + " vs " + pc["reference"].map(SHORT)
        order = [c["name"] for c in config.CLIPS if c["name"] in set(pc["clip"])]
        pct = pc.pivot_table(index="comparison", columns="clip", values="value", aggfunc="first")
        pct = pct.reindex(columns=order).reset_index()
        parts += ["## BD-rate on VMAF per clip (%; * = too little overlap, not averaged)\n",
                  md_table(pct.fillna("")), ""]
        c = used_v.pivot_table(index=["test", "reference"], columns="category",
                                values="bd_rate_pct", aggfunc="mean").round(1).reset_index()
        c["test"] = c["test"].map(LABEL)
        c["reference"] = c["reference"].map(LABEL)
        parts += ["## BD-rate on VMAF by content type (RQ3)\n", md_table(c.fillna("–")), ""]
        p = bd_psnr[bd_psnr.used].groupby(["test", "reference"]).bd_rate_pct.mean().round(2).reset_index()
        p["test"] = p["test"].map(LABEL)
        p["reference"] = p["reference"].map(LABEL)
        parts += ["## BD-rate on PSNR (robustness check: same comparisons, different metric)\n",
                  md_table(p), ""]
        low = bd_all[~bd_all.used]
        if not low.empty:
            parts += [f"## Excluded from averages (quality overlap below {MIN_OVERLAP:.0%})\n",
                      "Usually one encoder stays near the top of the VMAF scale even at its lowest "
                      "setting, so the curves share almost no quality range to compare on.\n",
                      md_table(low.assign(bd_rate_pct=low.bd_rate_pct.map(
                          lambda v: f"{v:+.1f}" if abs(v) < 1000 else "n/a (fit unstable)"))
                          [["clip", "test", "reference", "metric", "overlap", "bd_rate_pct"]]), ""]

    sp = speed.groupby("encoder").encode_fps.agg(["mean", "min", "max"]).round(1)
    sp = sp.reindex([e for e in ORDER if e in sp.index]).reset_index()
    sp["encoder"] = sp["encoder"].map(LABEL)
    parts += ["## Encoding speed (fps, mean / min / max over all encodes)\n", md_table(sp), ""]
    ratios = []
    for hw, sw in (("vt_h264", "x264"), ("vt_hevc", "x265"), ("vt_h264_bf", "x264"), ("vt_hevc_bf", "x265")):
        a, b = speed[speed.encoder == hw], speed[speed.encoder == sw]
        if not a.empty and not b.empty:
            ratios.append(f"- {LABEL[hw]} is **{a.encode_fps.mean() / b.encode_fps.mean():.1f}×** "
                          f"the speed of {LABEL[sw]}")
    if ratios:
        parts += ["### Hardware speed-up (RQ2)\n", *ratios, ""]

    bf = df.groupby("encoder").pct_b_frames.mean().round(1).astype(object)
    bf = bf.reindex([e for e in ORDER if e in bf.index])
    if "svtav1" in bf.index:
        bf["svtav1"] = "n/a (AV1 has no B-frame type)"
    bf = bf.reset_index()
    bf["encoder"] = bf["encoder"].map(LABEL)
    parts += ["## Share of B-frames (cf. [11]: missing B-frames hurt Qualcomm's hardware encoder)\n",
              md_table(bf.rename(columns={"pct_b_frames": "% B-frames"})), ""]

    q = df.groupby("encoder").agg(vmaf_min=("vmaf", "min"), vmaf_max=("vmaf", "max"),
                                  kbps_min=("bitrate_kbps", "min"), kbps_max=("bitrate_kbps", "max")).round(1)
    q = q.reindex([e for e in ORDER if e in q.index]).reset_index()
    q["encoder"] = q["encoder"].map(LABEL)
    parts += ["## Range covered\n", md_table(q), ""]

    (RESULTS_DIR / "summary.md").write_text("\n".join(parts))
    print("\n".join(parts))
    print(f"\nFigures written to {FIG_DIR}")


if __name__ == "__main__":
    main()
