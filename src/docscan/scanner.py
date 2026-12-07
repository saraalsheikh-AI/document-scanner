"""
High-level API: detect -> warp -> enhance -> save (PNG or multi-page PDF).

    from docscan.scanner import scan
    result = scan(cv2.imread("photo.jpg"), mode="bw")
    save_pdf([result.page], "out.pdf")
"""
import time
from dataclasses import dataclass, field

import cv2
import numpy as np
from PIL import Image

from .detect import detect_document, baseline_detect
from .enhance import enhance
from .geometry import four_point_warp, order_corners, full_frame_quad


@dataclass
class ScanResult:
    page: np.ndarray            # final enhanced page
    warped: np.ndarray          # flattened colour page before enhancement
    quad: np.ndarray            # corners in the input photo (TL, TR, BR, BL)
    source: str                 # which cue produced the quad
    seconds: float
    info: dict = field(default_factory=dict)


def scan(img, mode="bw", quad=None, detector="ours", max_side=2200):
    """Scan one photo. Pass `quad` to skip detection (e.g. corners adjusted by hand)."""
    t0 = time.time()
    source = "manual"
    if quad is None:
        if detector == "baseline":
            quad = baseline_detect(img)
            source = "baseline" if quad is not None else "full-frame fallback"
            if quad is None:
                quad = full_frame_quad(img.shape)
        else:
            quad, dbg = detect_document(img, return_debug=True)
            source = dbg["source"]
    quad = order_corners(quad)
    warped, H = four_point_warp(img, quad)
    s = max_side / max(warped.shape[:2])
    if s < 1:                                   # keep output size reasonable
        warped = cv2.resize(warped, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    page = enhance(warped, mode)
    return ScanResult(page, warped, quad, source, time.time() - t0, dict(H=H))


def draw_quad(img, quad, colour=(0, 200, 0), thickness=None):
    vis = img.copy()
    t = thickness or max(2, img.shape[0] // 250)
    cv2.polylines(vis, [np.round(quad).astype(np.int32)], True, colour, t)
    for i, p in enumerate(order_corners(quad)):
        cv2.circle(vis, tuple(np.round(p).astype(int)), 3 * t, (0, 0, 255), -1)
    return vis


def save_pdf(pages, path, dpi=200):
    """Save one or more pages (numpy images) as a multi-page PDF."""
    ims = []
    for p in pages:
        if p.ndim == 2:
            ims.append(Image.fromarray(p).convert("L"))
        else:
            ims.append(Image.fromarray(cv2.cvtColor(p, cv2.COLOR_BGR2RGB)))
    ims[0].save(path, "PDF", resolution=dpi, save_all=True, append_images=ims[1:])
