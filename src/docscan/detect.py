"""
Document boundary detection.

baseline_detect():   the classic tutorial pipeline
                     grayscale -> Gaussian blur -> Canny(75, 200) -> largest contour
                     whose polygon approximation (2 % of perimeter) has 4 points.

detect_document():   our multi-hypothesis detector
    1. Work on a copy resized to WORK_H pixels high (speed, stable kernel sizes).
    2. Generate candidate outlines from four independent cues:
         edges       text erased by a morphological closing, then Canny with
                     automatic (median-based) thresholds
         brightness  paper is lighter than most backgrounds: Otsu on the L
                     channel of Lab
         saturation  paper is nearly colourless: Otsu on (255 - S) of HSV
         paper       bright AND colourless: Otsu on L - S
       The image border is treated as an edge, so a receipt that runs off the
       photo still yields a closed outline.
    3. Turn every large contour into a quadrilateral (polygon approximation
       with a growing tolerance; the convex hull's minimum-area rectangle as a
       last resort), and add a refined copy whose sides are robust (Huber)
       line fits to the contour points near each side.
    4. Score each quadrilateral and keep the best:
         score = 0.40 * edge support   (share of its border lying on an image edge;
                                        border that only follows the photo frame counts 0.25)
               + 0.30 * contrast       (paper inside brighter/less saturated than outside)
               + 0.30 * area           (larger documents preferred)
       Quads with implausible geometry (angles outside 40-140 deg, area < 8 %)
       are rejected. If nothing survives, the whole frame is returned
       (the image is assumed to be a scan already).
"""
import cv2
import numpy as np

from .geometry import order_corners, full_frame_quad

WORK_H = 600
# Tuned by grid search on the 40 development photos only (see notebook Section 6)
FRAME_CREDIT = 0.25
W_EDGE, W_CONTRAST, W_AREA = 0.40, 0.30, 0.30


# --------------------------------------------------------------------------- baseline
def baseline_detect(img):
    """Classic tutorial approach. Returns (quad in original pixels or None)."""
    scale = WORK_H / img.shape[0]
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    edges = cv2.Canny(gray, 75, 200)
    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:5]:
        approx = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if len(approx) == 4:
            return order_corners(approx.reshape(4, 2) / scale)
    return None


# --------------------------------------------------------------------------- helpers
def auto_canny(gray, sigma=0.33):
    """Canny thresholds from the median intensity: [(1 - s) * m, (1 + s) * m]."""
    m = float(np.median(gray))
    return cv2.Canny(gray, int(max(0, (1 - sigma) * m)), int(min(255, (1 + sigma) * m)))


def _close_open(mask, k):
    ker = cv2.getStructuringElement(cv2.MORPH_RECT, (k, k))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, ker)
    return cv2.morphologyEx(mask, cv2.MORPH_OPEN, ker)


def _frame(mask):
    """Draw a 1-px frame so regions touching the image border become closed."""
    mask = mask.copy()
    mask[0, :] = mask[-1, :] = mask[:, 0] = mask[:, -1] = 255
    return mask


def contour_to_quad(c):
    """Best 4-point approximation of a contour (None if impossible)."""
    peri = cv2.arcLength(c, True)
    hull = cv2.convexHull(c)
    for eps in (0.01, 0.02, 0.03, 0.04, 0.05, 0.07, 0.09):
        approx = cv2.approxPolyDP(hull, eps * peri, True)
        if len(approx) == 4:
            return approx.reshape(4, 2).astype(np.float32)
        if len(approx) < 4:
            break
    rect = cv2.minAreaRect(hull)                     # last resort: rotated bounding box
    return cv2.boxPoints(rect).astype(np.float32)


def _line_intersection(l1, l2):
    """Intersect two lines given as (vx, vy, x0, y0) from cv2.fitLine."""
    (vx1, vy1, x1, y1), (vx2, vy2, x2, y2) = l1, l2
    A = np.array([[vx1, -vx2], [vy1, -vy2]], np.float64)
    if abs(np.linalg.det(A)) < 1e-6:
        return None
    t = np.linalg.solve(A, np.array([x2 - x1, y2 - y1], np.float64))[0]
    return np.array([x1 + t * vx1, y1 + t * vy1], np.float32)


def refine_quad(q, points, band_frac=0.06):
    """Snap each side of a rough quad to the boundary points near it.

    Every contour point within a band of a side is assigned to that side, a
    straight line is fitted with a robust Huber loss (cv2.fitLine, so small
    protrusions such as shadows or a torn edge are down-weighted), and the new
    corners are the intersections of neighbouring lines."""
    q = order_corners(q)
    pts = points.reshape(-1, 2).astype(np.float32)
    band = band_frac * np.sqrt(cv2.contourArea(q))
    lines = []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        ab = b - a
        L = np.linalg.norm(ab) + 1e-9
        t = ((pts - a) @ ab) / (L * L)
        d = np.abs((pts[:, 0] - a[0]) * ab[1] - (pts[:, 1] - a[1]) * ab[0]) / L
        sel = pts[(d < band) & (t > 0.1) & (t < 0.9)]   # middle 80 % of the side only
        if len(sel) < 8:
            return q
        lines.append(cv2.fitLine(sel, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel())
    corners = [_line_intersection(lines[i - 1], lines[i]) for i in range(4)]
    if any(c is None for c in corners):
        return q
    new = order_corners(np.array(corners))
    # reject a refinement that moved a corner implausibly far
    if np.max(np.linalg.norm(new - q, axis=1)) > 0.25 * np.sqrt(cv2.contourArea(q)):
        return q
    return new


def interior_angles(q):
    q = order_corners(q)
    out = []
    for i in range(4):
        a, b, c = q[i - 1], q[i], q[(i + 1) % 4]
        v1, v2 = a - b, c - b
        cosang = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9)
        out.append(np.degrees(np.arccos(np.clip(cosang, -1, 1))))
    return np.array(out)


# --------------------------------------------------------------------------- candidates
def generate_candidates(small, cues=("edges", "brightness", "saturation", "paper")):
    """Return list of (quad, cue_name) in working-image pixels."""
    h, w = small.shape[:2]
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    masks = []
    if "edges" in cues:
        # closing with a large kernel erases dark text on the light paper, so the
        # strongest remaining edges are the paper boundary
        no_text = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        blur = cv2.GaussianBlur(no_text, (5, 5), 0)
        edges = cv2.dilate(auto_canny(blur), np.ones((3, 3), np.uint8))
        masks.append(("edges", _frame(edges), cv2.RETR_LIST))
    if "brightness" in cues:
        L = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)[..., 0]
        _, m = cv2.threshold(cv2.GaussianBlur(L, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        masks.append(("brightness", _close_open(m, 15), cv2.RETR_EXTERNAL))
    if "saturation" in cues:
        S = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1]
        _, m = cv2.threshold(cv2.GaussianBlur(255 - S, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        masks.append(("saturation", _close_open(m, 15), cv2.RETR_EXTERNAL))

    if "paper" in cues:
        # paper is bright AND colourless: Otsu on L - S
        L = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
        S = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1].astype(np.float32)
        paper = cv2.normalize(L - S, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        _, m = cv2.threshold(cv2.GaussianBlur(paper, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        masks.append(("paper", _close_open(m, 15), cv2.RETR_EXTERNAL))

    cands = []
    for name, m, mode in masks:
        if mode == cv2.RETR_EXTERNAL:
            # a wide opening detaches thin attachments (table highlights, shadows)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
        cnts, _ = cv2.findContours(m, mode, cv2.CHAIN_APPROX_NONE)
        for c in sorted(cnts, key=cv2.contourArea, reverse=True)[:6]:
            if cv2.contourArea(c) < 0.08 * h * w:
                continue
            q = contour_to_quad(c)
            if q is None:
                continue
            cands.append((order_corners(q), name))
            r = refine_quad(q, c)
            if not np.allclose(r, order_corners(q)):
                cands.append((r, name + "+refined"))
    return cands


# --------------------------------------------------------------------------- scoring
def edge_support(q, edges, band=4):
    """Share of the quad's border pixels that lie on an image edge (frame-only pixels get partial credit)."""
    h, w = edges.shape
    border = np.zeros_like(edges)
    cv2.polylines(border, [np.round(q).astype(np.int32)], True, 255, 1)
    ys, xs = np.nonzero(border)
    if len(xs) == 0:
        return 0.0
    near = cv2.dilate(edges, np.ones((2 * band + 1, 2 * band + 1), np.uint8))
    on_edge = near[ys, xs] > 0
    on_frame = (xs <= band) | (ys <= band) | (xs >= w - 1 - band) | (ys >= h - 1 - band)
    # A border that merely follows the photo frame is weak evidence (FRAME_CREDIT):
    # otherwise the "whole photo" outline would always win.
    return float(np.mean(np.where(on_frame & ~on_edge, FRAME_CREDIT, on_edge.astype(float))))


def contrast(q, lab, sat):
    """How much brighter and less saturated the inside is than the outside, in [0, 1]."""
    h, w = lab.shape[:2]
    inside = np.zeros((h, w), np.uint8)
    cv2.fillPoly(inside, [np.round(q).astype(np.int32)], 1)
    ring = cv2.dilate(inside, np.ones((31, 31), np.uint8)) - inside
    if inside.sum() == 0 or ring.sum() == 0:
        return 0.5                                     # quad fills the frame: no outside to compare
    L = lab[..., 0].astype(np.float32)
    dl = (L[inside > 0].mean() - L[ring > 0].mean()) / 255
    ds = (sat[ring > 0].mean() - sat[inside > 0].mean()) / 255
    return float(np.clip(0.5 + dl + 0.5 * ds, 0, 1))


def score_quad(q, edges, lab, sat):
    h, w = edges.shape
    area = cv2.contourArea(np.round(q).astype(np.int32)) / (h * w)
    ang = interior_angles(q)
    if area < 0.08 or ang.min() < 40 or ang.max() > 140:
        return -1.0, {}
    parts = dict(edge=edge_support(q, edges), contrast=contrast(q, lab, sat), area=min(area / 0.6, 1.0))
    return W_EDGE * parts["edge"] + W_CONTRAST * parts["contrast"] + W_AREA * parts["area"], parts


def detect_document(img, cues=("edges", "brightness", "saturation", "paper"), return_debug=False):
    """Detect the page. Returns quad (TL, TR, BR, BL) in original pixels.
    With return_debug=True also returns a dict with candidates and scores."""
    scale = WORK_H / img.shape[0]
    small = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    no_text = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    edges = auto_canny(cv2.GaussianBlur(no_text, (5, 5), 0))
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
    sat = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1].astype(np.float32)

    scored = []
    for q, cue in generate_candidates(small, cues):
        s, parts = score_quad(q, edges, lab, sat)
        if s > 0:
            scored.append((s, q, cue, parts))
    scored.sort(key=lambda t: -t[0])
    if scored:
        best_q, source = scored[0][1] / scale, scored[0][2]
    else:
        best_q, source = full_frame_quad(img.shape), "full-frame fallback"
    if return_debug:
        return order_corners(best_q), dict(candidates=scored, source=source, scale=scale,
                                           edges=edges, small=small)
    return order_corners(best_q)
