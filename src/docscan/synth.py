"""
Synthetic document photos with EXACT corner ground truth.

A rendered page (receipt or A4-style letter) is projected into a 1200 x 900
"camera" image by a random homography that models the phone's position:
in-plane rotation, perspective tilt, scale and offset. The background is one
of four types, then light falloff, a cast shadow, blur, sensor noise and JPEG
compression are applied. Because we choose the homography, the true corners
are known exactly. Generation is deterministic for a given seed.

Backgrounds: dark (dark desk), wood (stripy texture), cluttered (random objects
and printed text), light (light-grey desk: low contrast with the paper).
"""
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "fonts")
H, W = 900, 1200
BACKGROUNDS = ("dark", "wood", "cluttered", "light")

WORDS = ("TOTAL SUBTOTAL TAX CASH CARD CHANGE COFFEE BURGER SALAD PASTA WATER TABLE SERVER "
         "GUEST THANK YOU VISIT AGAIN DATE TIME INVOICE ORDER ITEM QTY PRICE AMOUNT").split()


def _font(name, size):
    return ImageFont.truetype(os.path.join(FONT_DIR, name), size)


def render_page(rng, kind="receipt"):
    """Return (page image BGR, list of text lines)."""
    if kind == "receipt":
        w, h, size, n = 520, int(rng.integers(900, 1300)), 22, int(rng.integers(18, 30))
        font = _font("DejaVuSansMono.ttf", size)
    else:
        w, h, size, n = 850, 1100, 24, 28
        font = _font("DejaVuSerif.ttf", size)
    page = Image.new("L", (w, h), int(rng.integers(235, 255)))
    d = ImageDraw.Draw(page)
    lines, y = [], 40
    d.text((40, y), "CITY CAFE  #" + str(rng.integers(100, 999)), font=_font("DejaVuSans-Bold.ttf", size + 6), fill=20)
    y += size + 30
    for _ in range(n):
        if y > h - 60:
            break
        k = int(rng.integers(1, 4))
        txt = " ".join(rng.choice(WORDS, k))
        if kind == "receipt":
            txt = f"{txt:<22}{rng.integers(1, 99)}.{rng.integers(0, 99):02d}"
        lines.append(txt)
        d.text((40, y), txt, font=font, fill=int(rng.integers(10, 60)))
        y += int(size * 1.6)
    return cv2.cvtColor(np.array(page), cv2.COLOR_GRAY2BGR), lines


def make_background(rng, kind):
    if kind == "dark":
        base = np.full((H, W, 3), rng.integers(25, 70, 3), np.uint8)
        bg = cv2.add(base, rng.integers(0, 20, (H, W, 3)).astype(np.uint8))
    elif kind == "wood":
        x = np.linspace(0, 1, W)[None, :]
        y = np.linspace(0, 1, H)[:, None]
        grain = np.sin(40 * x + 6 * np.sin(5 * y) + rng.uniform(0, 6)) * 0.5 + 0.5
        tone = np.array([60, 110, 165]) * (0.75 + 0.35 * grain[..., None])
        bg = np.clip(tone + rng.normal(0, 6, (H, W, 3)), 0, 255).astype(np.uint8)
    elif kind == "cluttered":
        bg = np.full((H, W, 3), rng.integers(80, 160, 3), np.uint8)
        for _ in range(25):
            c = tuple(int(v) for v in rng.integers(0, 255, 3))
            p = (int(rng.integers(0, W)), int(rng.integers(0, H)))
            if rng.random() < 0.5:
                cv2.circle(bg, p, int(rng.integers(20, 120)), c, -1)
            else:
                cv2.rectangle(bg, p, (p[0] + int(rng.integers(30, 250)), p[1] + int(rng.integers(30, 250))), c, -1)
        for _ in range(6):
            cv2.putText(bg, " ".join(rng.choice(WORDS, 2)), (int(rng.integers(0, W - 200)), int(rng.integers(20, H))),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 20), 2)
    elif kind == "light":
        bg = np.full((H, W, 3), rng.integers(185, 215), np.uint8)
        bg = np.clip(bg + rng.normal(0, 4, (H, W, 3)), 0, 255).astype(np.uint8)
    else:
        raise ValueError(kind)
    return bg


def random_quad(rng, page_shape, tilt_deg):
    """Corners of the page in the photo.
    The page is scaled to fit, rotated in-plane, and its far edge is shrunk
    to mimic a camera tilted by `tilt_deg` (perspective foreshortening)."""
    ph, pw = page_shape[:2]
    s = rng.uniform(0.55, 0.85) * min(H / ph, W / pw)
    w, h = pw * s, ph * s
    t = np.tan(np.radians(tilt_deg)) * 0.6                     # 0 = top-down
    shrink = 1 / (1 + t)
    q = np.array([[-w / 2 * shrink, -h / 2 * (1 - 0.3 * t)], [w / 2 * shrink, -h / 2 * (1 - 0.3 * t)],
                  [w / 2, h / 2], [-w / 2, h / 2]], np.float32)
    a = np.radians(rng.uniform(-25, 25))
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]], np.float32)
    q = q @ R.T
    c = np.array([W / 2 + rng.uniform(-0.12, 0.12) * W, H / 2 + rng.uniform(-0.1, 0.1) * H], np.float32)
    return q + c


def make_sample(seed, background="wood", tilt_deg=None, kind=None):
    """Return dict(image, quad (TL, TR, BR, BL), page, lines, background, tilt)."""
    rng = np.random.default_rng(seed)
    kind = kind or ("receipt" if rng.random() < 0.6 else "letter")
    tilt = float(rng.uniform(0, 35)) if tilt_deg is None else float(tilt_deg)
    page, lines = render_page(rng, kind)
    bg = make_background(rng, background)
    ph, pw = page.shape[:2]
    quad = random_quad(rng, page.shape, tilt)
    src = np.array([[0, 0], [pw - 1, 0], [pw - 1, ph - 1], [0, ph - 1]], np.float32)
    Hm = cv2.getPerspectiveTransform(src, quad)
    warped = cv2.warpPerspective(page, Hm, (W, H), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(np.full((ph, pw), 255, np.uint8), Hm, (W, H))
    img = np.where(mask[..., None] > 0, warped, bg).astype(np.float32)
    # lighting: smooth falloff + a soft cast shadow
    X, Y = np.meshgrid(np.linspace(0, 1, W), np.linspace(0, 1, H))
    cx, cy = rng.uniform(0, 1, 2)
    light = 1 - 0.35 * ((X - cx) ** 2 + (Y - cy) ** 2)
    if rng.random() < 0.5:
        sx = rng.uniform(0.2, 0.8)
        light *= 1 - 0.35 / (1 + np.exp(-(X - sx) * 25))
    img = np.clip(img * light[..., None], 0, 255)
    img = cv2.GaussianBlur(img, (0, 0), rng.uniform(0.3, 1.5))
    img = np.clip(img + rng.normal(0, rng.uniform(2, 8), img.shape), 0, 255).astype(np.uint8)
    ok, enc = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(60, 92))])
    img = cv2.imdecode(enc, cv2.IMREAD_COLOR)
    return dict(image=img, quad=quad.astype(np.float32), page=page, lines=lines,
                background=background, tilt=tilt, kind=kind)
