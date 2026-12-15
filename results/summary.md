# Results summary

Encodes analysed: 216  ·  clips: 6  ·  encoders: x264, x265, svtav1, vt_h264, vt_hevc, vt_h264_bf, vt_hevc_bf

## BD-rate on VMAF over clips (negative = fewer bits than the reference)

Only comparisons whose curves overlap on at least 30% of the combined quality range are averaged; the others are listed further down. BD-rate = mean log-bitrate gap at equal quality, with straight lines between the measured points. median_cubic_check = the same median with Bjøntegaard's original cubic fit [13] (cross-check; it overshoots when points bunch up near VMAF 100).

| rq | test | reference | mean_bd_rate_pct | median_bd_rate_pct | median_cubic_check | clips_used | clips_total |
|---|---|---|---|---|---|---|---|
| RQ1 | SVT-AV1 (AV1, SW) | x264 (H.264, SW) | -43.32 | -35.9 | -15.53 | 5 | 6 |
| RQ1 | SVT-AV1 (AV1, SW) | x265 (H.265, SW) | -31.36 | -29.72 | -17.51 | 5 | 6 |
| RQ1 | x265 (H.265, SW) | x264 (H.264, SW) | -12.16 | -1.4 | -0.48 | 6 | 6 |
| RQ2 | VideoToolbox H.264 (HW) | x264 (H.264, SW) | 111.7 | 86.48 | 85.06 | 6 | 6 |
| RQ2 | VideoToolbox H.264 + B-frames (HW) | x264 (H.264, SW) | 119.44 | 90.26 | 89.28 | 6 | 6 |
| RQ2 | VideoToolbox H.265 (HW) | x264 (H.264, SW) | 96.8 | 92.32 | 85.77 | 5 | 6 |
| RQ2 | VideoToolbox H.265 (HW) | x265 (H.265, SW) | 144.74 | 78.93 | 72.68 | 6 | 6 |
| RQ2 | VideoToolbox H.265 + B-frames (HW) | x264 (H.264, SW) | 79.29 | 57.09 | 55.4 | 5 | 6 |
| RQ2 | VideoToolbox H.265 + B-frames (HW) | x265 (H.265, SW) | 132.4 | 57.41 | 55.52 | 6 | 6 |
| RQ2 B-frames | VideoToolbox H.264 + B-frames (HW) | VideoToolbox H.264 (HW) | 9.98 | 3.06 | 3.46 | 6 | 6 |
| RQ2 B-frames | VideoToolbox H.265 + B-frames (HW) | VideoToolbox H.265 (HW) | -3.75 | -7.86 | -5.96 | 6 | 6 |

## BD-rate on VMAF per clip (%; * = too little overlap, not averaged)

| comparison | crowd_run | park_joy | screen_1 | screen_2 | night_fast | night_slow |
|---|---|---|---|---|---|---|
| SVT-AV1 vs x264 | -23.9 | -29.9 | -83.7 * | -35.9 | -45.6 | -81.3 |
| SVT-AV1 vs x265 | -22.9 | -29.7 | -86.6 * | -32.4 | -20.8 | -51.0 |
| VT H.264 +B vs VT H.264 | +3.7 | +1.6 | +44.9 | -1.0 | +2.4 | +8.3 |
| VT H.264 +B vs x264 | +72.5 | +108.0 | +50.2 | +244.2 | +44.8 | +196.9 |
| VT H.264 vs x264 | +66.6 | +106.4 | +3.6 | +271.1 | +41.6 | +180.9 |
| VT H.265 +B vs VT H.265 | -8.3 | -17.3 | +20.6 | -9.1 | -7.4 | -1.0 |
| VT H.265 +B vs x264 | +52.7 | +57.1 | +6.8 * | +151.7 | +18.5 | +116.5 |
| VT H.265 +B vs x265 | +49.8 | +48.6 | -11.3 | +156.6 | +65.1 | +485.6 |
| VT H.265 vs x264 | +69.6 | +92.3 | -10.9 * | +176.9 | +26.6 | +118.6 |
| VT H.265 vs x265 | +63.4 | +80.1 | -27.0 | +182.7 | +77.8 | +491.5 |
| x265 vs x264 | +1.0 | +4.4 | +16.1 | -3.8 | -28.8 | -62.0 |

## BD-rate on VMAF by content type (RQ3)

| test | reference | fast_motion | night | screen |
|---|---|---|---|---|
| SVT-AV1 (AV1, SW) | x264 (H.264, SW) | -26.9 | -63.4 | -35.9 |
| SVT-AV1 (AV1, SW) | x265 (H.265, SW) | -26.3 | -35.9 | -32.4 |
| VideoToolbox H.264 (HW) | x264 (H.264, SW) | 86.5 | 111.3 | 137.4 |
| VideoToolbox H.264 + B-frames (HW) | VideoToolbox H.264 (HW) | 2.6 | 5.4 | 21.9 |
| VideoToolbox H.264 + B-frames (HW) | x264 (H.264, SW) | 90.3 | 120.8 | 147.2 |
| VideoToolbox H.265 (HW) | x264 (H.264, SW) | 80.9 | 72.6 | 177.0 |
| VideoToolbox H.265 (HW) | x265 (H.265, SW) | 71.7 | 284.6 | 77.9 |
| VideoToolbox H.265 + B-frames (HW) | VideoToolbox H.265 (HW) | -12.8 | -4.2 | 5.7 |
| VideoToolbox H.265 + B-frames (HW) | x264 (H.264, SW) | 54.9 | 67.5 | 151.7 |
| VideoToolbox H.265 + B-frames (HW) | x265 (H.265, SW) | 49.2 | 275.4 | 72.7 |
| x265 (H.265, SW) | x264 (H.264, SW) | 2.7 | -45.4 | 6.2 |

## BD-rate on PSNR (robustness check: same comparisons, different metric)

| test | reference | bd_rate_pct |
|---|---|---|
| SVT-AV1 (AV1, SW) | x264 (H.264, SW) | -48.1 |
| SVT-AV1 (AV1, SW) | x265 (H.265, SW) | -32.65 |
| VideoToolbox H.264 (HW) | x264 (H.264, SW) | 97.76 |
| VideoToolbox H.264 + B-frames (HW) | VideoToolbox H.264 (HW) | 5.36 |
| VideoToolbox H.264 + B-frames (HW) | x264 (H.264, SW) | 98.08 |
| VideoToolbox H.265 (HW) | x264 (H.264, SW) | 60.6 |
| VideoToolbox H.265 (HW) | x265 (H.265, SW) | 128.1 |
| VideoToolbox H.265 + B-frames (HW) | VideoToolbox H.265 (HW) | -8.15 |
| VideoToolbox H.265 + B-frames (HW) | x264 (H.264, SW) | 44.5 |
| VideoToolbox H.265 + B-frames (HW) | x265 (H.265, SW) | 106.36 |
| x265 (H.265, SW) | x264 (H.264, SW) | -17.38 |

## Excluded from averages (quality overlap below 30%)

Usually one encoder stays near the top of the VMAF scale even at its lowest setting, so the curves share almost no quality range to compare on.

| clip | test | reference | metric | overlap | bd_rate_pct |
|---|---|---|---|---|---|
| screen_1 | svtav1 | x264 | vmaf | 0.15 | -83.7 |
| screen_1 | svtav1 | x265 | vmaf | 0.27 | -86.6 |
| screen_1 | vt_hevc | x264 | vmaf | 0.21 | -10.9 |
| screen_1 | vt_hevc_bf | x264 | vmaf | 0.29 | +6.8 |

## Encoding speed (fps, mean / min / max over all encodes)

| encoder | mean | min | max |
|---|---|---|---|
| x264 (H.264, SW) | 81.9 | 51.3 | 116.5 |
| x265 (H.265, SW) | 35.2 | 22.0 | 55.2 |
| SVT-AV1 (AV1, SW) | 72.7 | 48.3 | 100.2 |
| VideoToolbox H.264 (HW) | 176.8 | 175.5 | 177.9 |
| VideoToolbox H.265 (HW) | 164.2 | 160.8 | 167.5 |
| VideoToolbox H.264 + B-frames (HW) | 168.8 | 160.0 | 176.2 |
| VideoToolbox H.265 + B-frames (HW) | 162.2 | 159.3 | 166.8 |

### Hardware speed-up (RQ2)

- VideoToolbox H.264 (HW) is **2.2×** the speed of x264 (H.264, SW)
- VideoToolbox H.265 (HW) is **4.7×** the speed of x265 (H.265, SW)
- VideoToolbox H.264 + B-frames (HW) is **2.1×** the speed of x264 (H.264, SW)
- VideoToolbox H.265 + B-frames (HW) is **4.6×** the speed of x265 (H.265, SW)

## Share of B-frames (cf. [11]: missing B-frames hurt Qualcomm's hardware encoder)

| encoder | % B-frames |
|---|---|
| x264 (H.264, SW) | 66.9 |
| x265 (H.265, SW) | 71.3 |
| SVT-AV1 (AV1, SW) | n/a (AV1 has no B-frame type) |
| VideoToolbox H.264 (HW) | 0.0 |
| VideoToolbox H.265 (HW) | 0.0 |
| VideoToolbox H.264 + B-frames (HW) | 55.5 |
| VideoToolbox H.265 + B-frames (HW) | 74.8 |

## Range covered

| encoder | vmaf_min | vmaf_max | kbps_min | kbps_max |
|---|---|---|---|---|
| x264 (H.264, SW) | 50.7 | 99.3 | 448.1 | 47885.8 |
| x265 (H.265, SW) | 54.6 | 99.4 | 197.2 | 58773.3 |
| SVT-AV1 (AV1, SW) | 37.4 | 100.0 | 92.7 | 100918.0 |
| VideoToolbox H.264 (HW) | 45.4 | 99.1 | 657.2 | 78401.6 |
| VideoToolbox H.265 (HW) | 63.0 | 99.7 | 1197.4 | 95656.3 |
| VideoToolbox H.264 + B-frames (HW) | 44.4 | 98.8 | 716.6 | 78412.5 |
| VideoToolbox H.265 + B-frames (HW) | 57.7 | 99.7 | 1156.4 | 95780.5 |
