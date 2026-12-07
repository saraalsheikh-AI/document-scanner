#!/usr/bin/env python3
"""
Command-line document scanner.

    python scripts/scan.py photo.jpg                       # -> results/scans/photo_scan.png + .pdf
    python scripts/scan.py photos_folder/ --pdf all.pdf    # every photo -> one multi-page PDF
    python scripts/scan.py photo.jpg --mode color --debug  # colour scan + image showing the detected outline

Modes: bw (black-and-white, default), gray, color.
"""
import argparse
import glob
import os
import sys

import cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from docscan.scanner import scan, draw_quad, save_pdf  # noqa: E402

EXT = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp")


def main():
    ap = argparse.ArgumentParser(description="Scan document photos into flat, clean pages")
    ap.add_argument("inputs", nargs="+", help="image files and/or folders")
    ap.add_argument("--mode", default="bw", choices=["bw", "gray", "color"])
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "scans"), help="output folder")
    ap.add_argument("--pdf", help="also write all pages into this single PDF")
    ap.add_argument("--detector", default="ours", choices=["ours", "baseline"])
    ap.add_argument("--debug", action="store_true", help="save the photo with the detected outline")
    args = ap.parse_args()

    paths = []
    for p in args.inputs:
        paths += sorted(f for f in glob.glob(os.path.join(p, "*")) if f.lower().endswith(EXT)) if os.path.isdir(p) else [p]
    os.makedirs(args.out, exist_ok=True)
    pages = []
    for p in paths:
        img = cv2.imread(p)
        if img is None:
            print("cannot read", p)
            continue
        r = scan(img, mode=args.mode, detector=args.detector)
        stem = os.path.splitext(os.path.basename(p))[0]
        cv2.imwrite(os.path.join(args.out, f"{stem}_scan.png"), r.page)
        save_pdf([r.page], os.path.join(args.out, f"{stem}_scan.pdf"))
        if args.debug:
            cv2.imwrite(os.path.join(args.out, f"{stem}_outline.jpg"), draw_quad(img, r.quad))
        pages.append(r.page)
        print(f"{p}: {r.page.shape[1]}x{r.page.shape[0]} px, outline from '{r.source}', {r.seconds:.2f} s")
    if args.pdf and pages:
        save_pdf(pages, args.pdf)
        print(f"{len(pages)} page(s) -> {args.pdf}")


if __name__ == "__main__":
    main()
