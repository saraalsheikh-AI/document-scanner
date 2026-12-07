#!/usr/bin/env python3
"""
Interactive document scanner (graphical interface, OpenCV windows).

    python scripts/scan_gui.py photo.jpg            # one photo
    python scripts/scan_gui.py photos_folder/       # step through a folder
    python scripts/scan_gui.py --webcam             # live camera: outline shown in real time

Window "Scanner" shows the photo with the detected outline. Drag any of the four
red corners with the mouse to correct it; the "Scan" window updates live.

Keys
    m      cycle mode: bw -> gray -> color
    r      re-run automatic detection
    s      save this page (PNG + PDF) and add it to the session PDF
    n / p  next / previous photo
    SPACE  (webcam) freeze the current frame for editing
    q/Esc  quit; all saved pages are written to results/scans/session.pdf
"""
import argparse
import glob
import os
import sys
import time

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from docscan.detect import detect_document  # noqa: E402
from docscan.scanner import scan, draw_quad, save_pdf  # noqa: E402
from docscan.geometry import order_corners  # noqa: E402

EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")
MODES = ["bw", "gray", "color"]
OUT = os.path.join(ROOT, "results", "scans")
VIEW_H = 760                       # display height of the photo window


class Editor:
    """Holds one photo, its corners (in photo pixels) and the mouse-drag state."""

    def __init__(self, img):
        self.img = img
        self.s = VIEW_H / img.shape[0]
        self.quad = detect_document(img)
        self.drag = None

    def on_mouse(self, event, x, y, flags, _):
        p = np.array([x, y], np.float32) / self.s
        if event == cv2.EVENT_LBUTTONDOWN:
            d = np.linalg.norm(self.quad - p, axis=1)
            self.drag = int(np.argmin(d)) if d.min() < 40 / self.s else None
        elif event == cv2.EVENT_MOUSEMOVE and self.drag is not None:
            self.quad[self.drag] = np.clip(p, 0, [self.img.shape[1] - 1, self.img.shape[0] - 1])
        elif event == cv2.EVENT_LBUTTONUP and self.drag is not None:
            self.quad = order_corners(self.quad)
            self.drag = None

    def view(self, mode):
        vis = cv2.resize(draw_quad(self.img, self.quad), None, fx=self.s, fy=self.s)
        cv2.putText(vis, f"mode: {mode}  |  drag corners  m: mode  r: redetect  s: save  n/p: next/prev  q: quit",
                    (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 255), 2)
        return vis


def show_scan(editor, mode):
    page = scan(editor.img, mode=mode, quad=editor.quad.copy()).page
    s = VIEW_H / page.shape[0]
    cv2.imshow("Scan", cv2.resize(page, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
    return page


def edit_loop(images, names):
    os.makedirs(OUT, exist_ok=True)
    saved, i, mode_i = [], 0, 0
    cv2.namedWindow("Scanner")
    while 0 <= i < len(images):
        ed = Editor(images[i])
        cv2.setMouseCallback("Scanner", ed.on_mouse)
        last = None
        while True:
            cv2.imshow("Scanner", ed.view(MODES[mode_i]))
            state = (ed.quad.tobytes(), mode_i)
            if state != last and ed.drag is None:          # refresh the scan after each change
                page = show_scan(ed, MODES[mode_i])
                last = state
            k = cv2.waitKey(20) & 0xFF
            if k == ord("m"):
                mode_i = (mode_i + 1) % len(MODES)
            elif k == ord("r"):
                ed.quad = detect_document(ed.img)
            elif k == ord("s"):
                stem = f"{os.path.splitext(os.path.basename(names[i]))[0]}_{time.strftime('%H%M%S')}"
                cv2.imwrite(os.path.join(OUT, stem + ".png"), page)
                save_pdf([page], os.path.join(OUT, stem + ".pdf"))
                saved.append(page)
                print("saved", stem, f"({len(saved)} page(s) in session)")
            elif k == ord("n"):
                i += 1
                break
            elif k == ord("p"):
                i = max(0, i - 1)
                break
            elif k in (ord("q"), 27):
                i = -1
                break
    cv2.destroyAllWindows()
    if saved:
        save_pdf(saved, os.path.join(OUT, "session.pdf"))
        print(f"{len(saved)} page(s) -> {os.path.join(OUT, 'session.pdf')}")


def webcam(camera):
    cap = cv2.VideoCapture(camera)
    if not cap.isOpened():
        sys.exit("cannot open the camera")
    print("Hold a document in view. SPACE = freeze and edit, q = quit")
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        q = detect_document(frame)                       # ~20-40 ms per frame
        cv2.imshow("Camera", draw_quad(frame, q))
        k = cv2.waitKey(1) & 0xFF
        if k == ord(" "):
            frames.append(frame.copy())
            break
        if k in (ord("q"), 27):
            break
    cap.release()
    cv2.destroyAllWindows()
    if frames:
        edit_loop(frames, ["webcam.png"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="*")
    ap.add_argument("--webcam", action="store_true")
    ap.add_argument("--camera", type=int, default=0)
    args = ap.parse_args()
    if args.webcam:
        webcam(args.camera)
        return
    paths = []
    for p in args.inputs:
        paths += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(EXT)) if os.path.isdir(p) else [p]
    if not paths:
        ap.error("give a photo, a folder, or --webcam")
    imgs = [cv2.imread(p) for p in paths]
    edit_loop([im for im in imgs if im is not None], [p for p, im in zip(paths, imgs) if im is not None])


if __name__ == "__main__":
    main()
