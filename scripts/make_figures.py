#!/usr/bin/env python3
"""Illustration figures for the report and slides (needs data/receipts and results/real_detection.csv).

    python scripts/make_figures.py
Writes results/fig_steps.png, results/fig_modes.png, results/fig_examples.png
"""
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from docscan import data  # noqa: E402
from docscan.detect import detect_document, baseline_detect, auto_canny, WORK_H  # noqa: E402
from docscan.scanner import scan, draw_quad  # noqa: E402
from docscan.enhance import enhance  # noqa: E402

OUT = os.path.join(ROOT, "results")
rgb = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if im.ndim == 3 else im


def panel_row(imgs, titles, path, h=4.6):
    fig, axes = plt.subplots(1, len(imgs), figsize=(3.3 * len(imgs), h))
    for ax, im, t in zip(axes, imgs, titles):
        ax.imshow(rgb(im), cmap="gray")
        ax.set_title(t, fontsize=11)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    ann = data.load_annotations()
    # 1) pipeline stages on one real photo
    rid = "1134"
    img = data.load_image(rid)
    s = WORK_H / img.shape[0]
    small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    tut = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 75, 200)
    no_text = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    S = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1]
    q, dbg = detect_document(img, return_debug=True)
    cand = small.copy()
    for sc, c, cue, p in dbg["candidates"][:6]:
        cv2.polylines(cand, [np.round(c).astype(np.int32)], True, (0, 160, 255), 2)
    cv2.polylines(cand, [np.round(q * s).astype(np.int32)], True, (0, 0, 255), 3)
    r = scan(img, mode="bw")
    panel_row([small, tut, no_text, 255 - S, cand, r.warped, r.page],
              ["1. photo", "tutorial Canny:\ntext dominates", "2. text erased\n(closing 9×9)", "3. low-saturation\ncue",
               "4. candidates (orange),\nchosen (red)", "5. perspective\nwarp", "6. black-and-white\nscan"],
              os.path.join(OUT, "fig_steps.png"))
    # 2) enhancement modes
    w = scan(data.load_image("1040"), mode="color").warped
    panel_row([w, enhance(w, "color"), enhance(w, "gray"), enhance(w, "bw")],
              ["warped (uneven light)", "color mode", "gray mode", "bw mode (adaptive)"], os.path.join(OUT, "fig_modes.png"), h=5.2)
    # 3) success / failure examples from the test set
    R = pd.read_csv(os.path.join(OUT, "real_detection.csv"), dtype={"id": str})
    O = R[R.method == "ours (all cues)"].set_index("id").iou.sort_values()
    pick = list(O.index[-3:]) + list(O.index[:3])
    fig, axes = plt.subplots(1, 6, figsize=(20, 5.6))
    for ax, i in zip(axes, pick):
        im = data.load_image(i).copy()
        cv2.polylines(im, [np.round(ann[i]).astype(np.int32)], True, (0, 200, 0), max(3, im.shape[0] // 150))
        cv2.polylines(im, [np.round(detect_document(im)).astype(np.int32)], True, (0, 0, 255), max(2, im.shape[0] // 220))
        ax.imshow(rgb(im))
        ax.set_title(("success" if O[i] > 0.9 else "failure") + f"  IoU {O[i]:.2f}", fontsize=12,
                     color="#1f7a3a" if O[i] > 0.9 else "#b3261e")
        ax.axis("off")
    fig.suptitle("Test photos: green = manual corners, red = our detection", fontsize=13, y=1.06)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig_examples.png"), dpi=130, bbox_inches="tight")
    print("figures written")
