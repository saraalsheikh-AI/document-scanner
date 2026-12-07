"""
Quadrilateral geometry: corner ordering, output-size estimation, the
four-point perspective warp, and overlap metrics.

A document page is a plane, so a photo of it is related to a flat scan by a
homography H (3x3, 8 degrees of freedom):

        [x']     [h11 h12 h13] [x]
     s  [y']  =  [h21 h22 h23] [y]
        [1 ]     [h31 h32 h33] [1]

Four point correspondences (the page corners) give eight equations, exactly
enough to solve for H (cv2.getPerspectiveTransform).
"""
import cv2
import numpy as np


def order_corners(pts):
    """Return the 4 points as [top-left, top-right, bottom-right, bottom-left].

    Robust to any input order and to strong tilt: sort by angle around the
    centroid, then rotate the list so it starts at the point with the smallest
    x + y (top-left)."""
    pts = np.asarray(pts, dtype=np.float32).reshape(4, 2)
    c = pts.mean(axis=0)
    ang = np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0])
    pts = pts[np.argsort(ang)]                      # clockwise in image coords (y down)
    start = np.argmin(pts.sum(axis=1))
    return np.roll(pts, -start, axis=0)


def output_size(quad):
    """Width and height of the flattened page: the longer of each pair of
    opposite sides (keeps the document's aspect ratio without a camera model)."""
    tl, tr, br, bl = quad
    w = max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))
    h = max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))
    return int(round(w)), int(round(h))


def four_point_warp(img, quad, size=None):
    """Warp the region inside `quad` (any order) to a top-down rectangle."""
    quad = order_corners(quad)
    w, h = size or output_size(quad)
    w, h = max(w, 2), max(h, 2)
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], dtype=np.float32)
    H = cv2.getPerspectiveTransform(quad, dst)
    return cv2.warpPerspective(img, H, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), H


def quad_mask(quad, shape):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.round(order_corners(quad)).astype(np.int32)], 1)
    return m


def quad_iou(q1, q2, shape):
    """Intersection over union (Jaccard index) of two quadrilaterals, computed
    on pixel masks of the image size (handles non-convex quads)."""
    a, b = quad_mask(q1, shape), quad_mask(q2, shape)
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    return float(inter / union) if union else 0.0


def corner_error(q_pred, q_true, shape):
    """Mean distance between corresponding corners, as % of the image diagonal."""
    d = np.linalg.norm(order_corners(q_pred) - order_corners(q_true), axis=1).mean()
    return float(100 * d / np.hypot(shape[0], shape[1]))


def full_frame_quad(shape, inset=0):
    h, w = shape[:2]
    return np.array([[inset, inset], [w - 1 - inset, inset], [w - 1 - inset, h - 1 - inset],
                     [inset, h - 1 - inset]], dtype=np.float32)
