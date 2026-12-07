#!/usr/bin/env python3
"""
Download the real test data: 191 hand-held smartphone photos of restaurant
receipts (Express Expense SRD) with MANUAL four-corner annotations and manual
text transcriptions, published with:

  M. Auad et al., "A filtering and image preparation approach to enhance OCR for
  fiscal receipts," SIBGRAPI 2024.  Data: https://zenodo.org/records/13688441
  Code/data repository: https://github.com/MaVILab-UFV/Filtering-Preparation-for-OCR_SIBGRAPI-2024

Only the needed folders are fetched (git sparse checkout, about 20 MB) into data/receipts/:
    images/<id>-receipt.jpg     receipt photos
    corners.csv                 manual corners  Image;P1;P2;P3;P4  (TL;TR;BL;BR, x,y)
    text/<id>-receipt.txt       manual transcription of the receipt text

    python scripts/download_data.py

The course brief also links the Kaggle "Invoice and Receipt Images" dataset. Those
images have no corner labels, but the scanner runs on them directly:
    python scripts/scan.py path/to/kaggle_images/ --out results/kaggle_scans
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "https://github.com/MaVILab-UFV/Filtering-Preparation-for-OCR_SIBGRAPI-2024"
BASE = "sibgrapi24-main/data/01_raw"
DEST = os.path.join(ROOT, "data", "receipts")
TMP = os.path.join(ROOT, "data", "_tmp_download")


def run(cmd, cwd=None):
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


if __name__ == "__main__":
    if os.path.isfile(os.path.join(DEST, "corners.csv")):
        print("Data already present in", DEST)
        sys.exit(0)
    if shutil.which("git") is None:
        sys.exit("git is required: https://git-scm.com/downloads")
    shutil.rmtree(TMP, ignore_errors=True)
    run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", REPO, TMP])
    run(["git", "sparse-checkout", "set", "--no-cone", f"/{BASE}/express_expense/", f"/{BASE}/Labels/",
         f"/{BASE}/homography.csv"], cwd=TMP)
    os.makedirs(DEST, exist_ok=True)
    src = os.path.join(TMP, BASE)
    shutil.rmtree(os.path.join(DEST, "images"), ignore_errors=True)
    shutil.rmtree(os.path.join(DEST, "text"), ignore_errors=True)
    shutil.move(os.path.join(src, "express_expense"), os.path.join(DEST, "images"))
    shutil.move(os.path.join(src, "Labels"), os.path.join(DEST, "text"))
    shutil.move(os.path.join(src, "homography.csv"), os.path.join(DEST, "corners.csv"))
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"Done: {len(os.listdir(os.path.join(DEST, 'images')))} photos in {DEST}")
