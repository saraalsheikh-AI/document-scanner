"""Loader for the real receipt photos (Express Expense SRD, SIBGRAPI 2024 annotations)."""
import csv
import os
import random

import cv2
import numpy as np

from .geometry import order_corners

DEFAULT_ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "data", "receipts")


def load_annotations(root=DEFAULT_ROOT):
    """{id: quad (TL, TR, BR, BL) as float32 array} for every annotated photo that exists.
    corners.csv columns: Image;P1;P2;P3;P4 = top-left; top-right; bottom-left; bottom-right."""
    out = {}
    with open(os.path.join(root, "corners.csv"), encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            rid = row["Image"].strip()
            if not os.path.exists(image_path(rid, root)):
                continue
            p = [tuple(float(v) for v in row[f"P{i}"].split(",")) for i in range(1, 5)]
            out[rid] = order_corners(np.array([p[0], p[1], p[3], p[2]], np.float32))
    return out


def image_path(rid, root=DEFAULT_ROOT):
    return os.path.join(root, "images", f"{rid}-receipt.jpg")


def load_image(rid, root=DEFAULT_ROOT):
    return cv2.imread(image_path(rid, root))


def load_text(rid, root=DEFAULT_ROOT):
    p = os.path.join(root, "text", f"{rid}-receipt.txt")
    if not os.path.exists(p):
        return None
    return open(p, encoding="utf-8", errors="ignore").read()


def split_ids(ids, n_dev=40, seed=7):
    """Fixed development / test split. Parameters were only tuned on the dev ids."""
    ids = sorted(ids)
    dev = set(random.Random(seed).sample(ids, n_dev))
    return sorted(dev), sorted(i for i in ids if i not in dev)
