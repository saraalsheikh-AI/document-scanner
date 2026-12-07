#!/usr/bin/env python3
"""
Reproduce every number and figure of the report.

  Experiment 1  synthetic photos, exact corners: 4 backgrounds x 40 photos, plus a
                perspective-tilt sweep (0-45 deg, 20 photos per level)
  Experiment 2  REAL receipt photos, manual corners: the 151 test photos
                (the 40 development photos used for tuning are excluded).
                Methods: full frame (no detection), tutorial baseline (+ full-frame
                fallback), ours, and ablations of ours.
  Experiment 3  OCR readability on the real test photos that have a transcription:
                raw photo vs scanned (ours) in colour / grey / black-and-white, and
                scanned with the MANUAL corners (upper bound).

    python scripts/evaluate.py            # all experiments (~10-15 min on 2 cores)
    python scripts/evaluate.py --quick    # small run to check the setup (~1 min)
Outputs: results/*.csv, results/summary.json, results/fig_*.png
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from docscan import data, synth  # noqa: E402
from docscan.detect import detect_document, baseline_detect  # noqa: E402
from docscan.geometry import quad_iou, corner_error, full_frame_quad  # noqa: E402
from docscan.scanner import scan  # noqa: E402
from docscan.ocr_eval import ocr, cer, word_recall  # noqa: E402

OUT = os.path.join(ROOT, "results")
ABLATIONS = {
    "ours (all cues)": dict(cues=("edges", "brightness", "saturation", "paper")),
    "edges only": dict(cues=("edges",)),
    "colour cues only": dict(cues=("brightness", "saturation", "paper")),
}


def evaluate_quad(img, gt, method):
    t0 = time.time()
    if method == "full frame":
        q = full_frame_quad(img.shape)
    elif method == "baseline":
        q = baseline_detect(img)
        if q is None:                       # tutorial code would scan the whole photo
            q = full_frame_quad(img.shape)
    else:
        q = detect_document(img, **ABLATIONS[method])
    return dict(iou=quad_iou(q, gt, img.shape), corner_err=corner_error(q, gt, img.shape),
                ms=1000 * (time.time() - t0))


# --------------------------------------------------------------------------- experiment 1
def synth_job(args):
    seed, bg, tilt = args
    s = synth.make_sample(seed, bg, tilt_deg=tilt)
    rows = []
    for m in ["baseline", "ours (all cues)"]:
        r = evaluate_quad(s["image"], s["quad"], m)
        rows.append(dict(seed=seed, background=bg, tilt=round(s["tilt"], 1), method=m, **r))
    return rows


# --------------------------------------------------------------------------- experiment 2
def real_job(rid):
    img, gt = data.load_image(rid), ANN[rid]
    return [dict(id=rid, method=m, **evaluate_quad(img, gt, m))
            for m in ["full frame", "baseline"] + list(ABLATIONS)]


# --------------------------------------------------------------------------- experiment 3
def ocr_job(rid):
    truth = data.load_text(rid)
    img = data.load_image(rid)
    texts = {"raw photo": ocr(img)}
    for mode in ["color", "gray", "bw"]:
        texts[f"ours: {mode}"] = ocr(scan(img, mode=mode).page)
    texts["manual corners: gray"] = ocr(scan(img, mode="gray", quad=ANN[rid]).page)
    return [dict(id=rid, version=k, cer=cer(t, truth), word_recall=word_recall(t, truth),
                 chars=len(t.strip())) for k, t in texts.items()]


ANN = {}


def init_worker():
    global ANN
    ANN = data.load_annotations()


def run(pool, fn, jobs, label):
    rows, t0 = [], time.time()
    for k, r in enumerate(pool.imap_unordered(fn, jobs), 1):
        rows += r
        if k % 20 == 0 or k == len(jobs):
            print(f"  {label}: {k}/{len(jobs)}  ({time.time() - t0:.0f}s)", flush=True)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- figures
def figures(S, T, R, O):
    plt.rcParams.update({"font.size": 11})
    blue, grey, orange = "#2f6fdf", "#9aa3b2", "#d9822b"

    # Fig A: real data IoU by method + distribution
    order = ["full frame", "baseline", "edges only", "colour cues only", "ours (all cues)"]
    g = R.groupby("method")["iou"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.3))
    means = [g.mean()[m] for m in order]
    ax[0].barh(order, means, color=[grey, grey, "#a9c1ef", "#a9c1ef", blue])
    for i, v in enumerate(means):
        ax[0].text(v + .01, i, f"{v:.3f}", va="center")
    ax[0].set_xlim(0, 1.08)
    ax[0].set_xlabel("mean IoU with manual corners (higher is better)")
    ax[0].set_title("Real receipt photos: detection accuracy")
    th = np.linspace(0.5, 1.0, 51)
    for m, c in [("full frame", grey), ("baseline", "#5b6475"), ("ours (all cues)", blue)]:
        v = R[R.method == m].iou.values
        ax[1].plot(th, [(v >= t).mean() * 100 for t in th], color=c, lw=2.2, label=m)
    ax[1].set_xlabel("IoU threshold")
    ax[1].set_ylabel("% of photos at or above threshold")
    ax[1].set_title("Success rate vs. strictness")
    ax[1].grid(alpha=.3)
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_real_detection.png"), dpi=150)

    # Fig B: synthetic by background + tilt sweep
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    piv = S.groupby(["background", "method"]).iou.mean().unstack()
    piv = piv.loc[list(synth.BACKGROUNDS)]
    x = np.arange(len(piv))
    ax[0].bar(x - .2, piv["baseline"], .4, color=grey, label="baseline")
    ax[0].bar(x + .2, piv["ours (all cues)"], .4, color=blue, label="ours")
    for i, v in enumerate(piv["ours (all cues)"]):
        ax[0].text(i + .2, v + .02, f"{v:.2f}", ha="center", fontsize=9)
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(piv.index)
    ax[0].set_ylim(0, 1.1)
    ax[0].set_ylabel("mean IoU")
    ax[0].set_title("Synthetic photos by background")
    ax[0].legend()
    for m, c in [("baseline", grey), ("ours (all cues)", blue)]:
        t = T[T.method == m].groupby("tilt").iou.mean()
        ax[1].plot(t.index, t.values, "o-", color=c, lw=2, label=m)
    ax[1].set_xlabel("camera tilt (degrees)")
    ax[1].set_ylabel("mean IoU")
    ax[1].set_ylim(0, 1.05)
    ax[1].set_title("Robustness to perspective tilt")
    ax[1].grid(alpha=.3)
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_synthetic_detection.png"), dpi=150)

    # Fig C: OCR readability
    order = ["raw photo", "ours: color", "ours: gray", "ours: bw", "manual corners: gray"]
    m = O.groupby("version")[["word_recall", "cer"]].mean().loc[order]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    cols = [grey, blue, blue, blue, orange]
    ax[0].bar(order, m.word_recall * 100, color=cols)
    for i, v in enumerate(m.word_recall * 100):
        ax[0].text(i, v + 1, f"{v:.1f}", ha="center")
    ax[0].set_ylim(0, m.word_recall.max() * 112)
    ax[0].set_ylabel("% of transcription words found")
    ax[0].set_title("OCR word recall (higher is better)")
    ax[0].tick_params(axis="x", rotation=15)
    ax[1].bar(order, m.cer * 100, color=cols)
    for i, v in enumerate(m.cer * 100):
        ax[1].text(i, v + 1, f"{v:.1f}", ha="center")
    ax[1].set_ylim(0, m.cer.max() * 112)
    ax[1].set_ylabel("CER (%)")
    ax[1].set_title("OCR character error rate (lower is better)")
    ax[1].tick_params(axis="x", rotation=15)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_ocr.png"), dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--figures-only", action="store_true", help="redraw figures from the saved CSVs")
    args = ap.parse_args()
    if args.figures_only:
        rd = lambda n: pd.read_csv(os.path.join(OUT, f"{n}.csv"))
        figures(rd("synthetic_backgrounds"), rd("synthetic_tilt"), rd("real_detection"), rd("real_ocr"))
        print("figures redrawn")
        return
    os.makedirs(OUT, exist_ok=True)
    ann = data.load_annotations()
    if not ann:
        sys.exit("No data - run: python scripts/download_data.py")
    dev, test = data.split_ids(list(ann))
    n_syn, n_tilt = (4, 3) if args.quick else (40, 20)
    test_run = test[:8] if args.quick else test
    ocr_ids = [i for i in test_run if data.load_text(i)]
    t_all = time.time()
    with Pool(args.workers, initializer=init_worker) as pool:
        S = run(pool, synth_job, [(5000 + i * 10 + k, bg, None) for k, bg in enumerate(synth.BACKGROUNDS)
                                  for i in range(n_syn)], "synthetic backgrounds")
        T = run(pool, synth_job, [(9000 + i * 100 + int(t), "wood" if i % 2 else "cluttered", t)
                                  for t in [0, 10, 20, 30, 40, 45] for i in range(n_tilt)], "tilt sweep")
        R = run(pool, real_job, test_run, "real detection")
        O = run(pool, ocr_job, ocr_ids, "real OCR")
    for name, df in [("synthetic_backgrounds", S), ("synthetic_tilt", T), ("real_detection", R), ("real_ocr", O)]:
        df.to_csv(os.path.join(OUT, f"{name}.csv"), index=False)
    figures(S, T, R, O)

    rd = R.groupby("method")
    summary = dict(
        n_real_test=len(test_run), n_real_dev=len(dev), n_ocr=len(ocr_ids), seconds=round(time.time() - t_all),
        real={m: dict(mean_iou=float(g.iou.mean()), median_iou=float(g.iou.median()),
                      success_90=float((g.iou >= 0.9).mean()), success_80=float((g.iou >= 0.8).mean()),
                      corner_err_pct=float(g.corner_err.median()), ms=float(g.ms.mean())) for m, g in rd},
        synthetic={m: {bg: float(v) for bg, v in g.groupby("background").iou.mean().items()} for m, g in S.groupby("method")},
        synthetic_overall={m: float(g.iou.mean()) for m, g in S.groupby("method")},
        tilt={m: {str(t): float(v) for t, v in g.groupby("tilt").iou.mean().items()} for m, g in T.groupby("method")},
        ocr={v: dict(word_recall=float(g.word_recall.mean()), cer=float(g.cer.mean()), cer_median=float(g.cer.median()))
             for v, g in O.groupby("version")},
    )
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
