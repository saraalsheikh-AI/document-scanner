#!/usr/bin/env python3
"""Draws docs/figures/fig_pipeline.png (system diagram for the report and slides)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
fig, ax = plt.subplots(figsize=(15, 5.6))
ax.set_xlim(0, 15)
ax.set_ylim(0, 5.6)
ax.axis("off")
E = "#33415c"


def box(x, y, w, h, t, fc, fs=9.5, b=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.1", fc=fc, ec=E, lw=1.2))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, weight="bold" if b else "normal")


def arr(x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=E, lw=1.4))


box(0.1, 2.3, 1.5, 1.0, "Phone photo\nor webcam\nframe", "#e8eef9", b=True)
arr(1.6, 2.8, 2.0, 2.8)
box(2.0, 2.3, 1.6, 1.0, "Resize to 600 px\nerase text\n(closing 9×9)", "#dff1e6", fs=9)
arr(3.6, 2.8, 4.0, 2.8)
ax.add_patch(FancyBboxPatch((4.0, 0.35), 3.2, 4.9, boxstyle="round,pad=0.05,rounding_size=0.15", fc="#f6fbf8", ec="#6aa57f", ls="--"))
ax.text(5.6, 4.95, "Candidate outlines from 4 cues", ha="center", fontsize=9.5, weight="bold", color="#2d6b45")
for i, (t, c) in enumerate([("Edges: auto-Canny\n(+ photo border)", ""), ("Brightness:\nOtsu on L (Lab)", ""),
                            ("Low saturation:\nOtsu on 255 − S", ""), ("Paper: Otsu on L − S", "")]):
    box(4.2, 3.85 - i * 1.0, 2.8, 0.8, t, "#dff1e6", fs=8.8)
arr(7.2, 2.8, 7.6, 2.8)
box(7.6, 2.05, 1.9, 1.5, "Contour → quad\n(Douglas–Peucker)\n+ refined copy:\nHuber line fits", "#dff1e6", fs=8.8)
arr(9.5, 2.8, 9.9, 2.8)
box(9.9, 2.0, 1.8, 1.6, "Score & pick best\n0.40 edge support\n0.30 contrast\n0.30 area", "#ffe1c2", fs=8.8, b=False)
ax.text(10.8, 1.7, "reject angles ∉ [40°,140°]\nor area < 8 %", ha="center", fontsize=8, color="#7a4a12")
arr(11.7, 2.8, 12.1, 2.8)
box(12.1, 2.15, 1.35, 1.3, "Order corners\nhomography H\nwarpPerspective", "#fdf1d8", fs=8.6)
arr(13.45, 2.8, 13.75, 3.55)
box(13.75, 3.2, 1.2, 1.1, "Enhance:\nI / background\n→ adaptive thr.", "#f3e6f7", fs=8.2)
box(13.75, 1.4, 1.2, 1.1, "PNG / PDF\nOCR (Tesseract)", "#f3e6f7", fs=8.2)
arr(14.35, 3.2, 14.35, 2.5)
ax.text(12.8, 4.6, "manual corner editing (GUI)", ha="center", fontsize=8.5, color="#555")
arr(12.8, 4.45, 12.8, 3.5)
plt.tight_layout()
plt.savefig("docs/figures/fig_pipeline.png", dpi=170, bbox_inches="tight")
