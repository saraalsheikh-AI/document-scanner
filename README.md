# Interactive Document Scanner and Perspective Corrector

**Computer Vision course project 1 (Category 1: Fundamental Image Processing & Color Analysis)**

This project turns a smartphone photo of a receipt or page into a clean, top-down, black-and-white scan (PNG or PDF).
It finds the paper in a cluttered photo, flattens it with a four-point perspective warp, and removes uneven lighting.
There is a command-line tool, an interactive GUI with draggable corners and live webcam detection, and a full
evaluation on **real hand-held receipt photos with manual corner annotations**.

![Pipeline](docs/figures/fig_pipeline.png)

## Key results

Test set: 151 real photos never used for tuning. IoU is the overlap between the detected outline and the manual corners.

| Detection on real photos | Mean IoU | IoU ≥ 0.9 | Median corner error |
|---|---|---|---|
| No detection (whole photo) | 0.677 | 10.6% | 9.8 % of diagonal |
| Tutorial baseline (Canny + largest 4-point contour) | 0.602 | 14.6% | 10.1 % |
| **Ours (multi-cue candidates + scoring + refinement)** | **0.865** | **58.9%** | **1.8 %** |

| OCR on real receipts (Tesseract, vs manual transcription) | Words found | Character error |
|---|---|---|
| Raw photo | 55.8% | 39.0% |
| Our scan, grey mode | 64.4% | 29.7% |
| Our scan, black-and-white | 57.7% | 34.5% |
| Scan with the manual corners (upper bound) | 73.2% | 20.7% |

Synthetic photos with exact corners: mean IoU 0.771 for ours vs 0.624 for the baseline. Ours stays at or above
0.86 up to 45° camera tilt. **The failure case is a light-grey desk** (0.20 IoU), where paper and background look alike.

## Repository structure

```
├── README.md, requirements.txt, LICENSE
├── src/docscan/            the scanner package (modular, commented)
│   ├── detect.py           tutorial baseline + our multi-cue detector, scoring, Huber side refinement
│   ├── geometry.py         corner ordering, output size, four-point homography warp, IoU / corner error
│   ├── enhance.py          illumination normalisation; colour / grey / black-and-white modes
│   ├── scanner.py          scan() = detect -> warp -> enhance; multi-page PDF export
│   ├── ocr_eval.py         Tesseract OCR, CER, word recall
│   ├── synth.py            synthetic photos with exact corners (4 backgrounds, tilt, light, blur, noise)
│   └── data.py             loader for the real receipt photos + fixed dev/test split
├── scripts/
│   ├── download_data.py    fetch the real photos + manual corners + transcriptions -> data/receipts/
│   ├── scan.py             command-line scanner (files or folders -> PNG / PDF)
│   ├── scan_gui.py         interactive GUI: drag corners, live preview, webcam mode
│   ├── evaluate.py         all experiments -> results/
│   └── make_diagram.py     system diagram
├── notebooks/Document_Scanner.ipynb   step-by-step walk-through, every cell executed with outputs
├── data/samples/           demo photos (synthetic, ours to share); data/receipts/ is downloaded
├── results/                CSVs, summary.json and figures of every experiment
├── assets/fonts/           bundled fonts for the synthetic generator (identical output on every OS)
└── docs/                   figures, presentation speaker notes
```

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```
The scanner needs only OpenCV, NumPy and Pillow. **Tesseract** is needed for the OCR experiment only:
Windows: https://github.com/UB-Mannheim/tesseract/wiki · Ubuntu: `sudo apt install tesseract-ocr` · macOS: `brew install tesseract`
(we used Tesseract 5.3.4, Python 3.13, OpenCV 5.0).

## Dataset

```bash
python scripts/download_data.py        # ~20 MB, needs git
```
This downloads **191 smartphone photos of restaurant receipts** (Express Expense SRD) with the **manual four-corner
annotations and manual text transcriptions** published by Auad et al., *SIBGRAPI 2024*
(https://zenodo.org/records/13688441, https://github.com/MaVILab-UFV/Filtering-Preparation-for-OCR_SIBGRAPI-2024),
into `data/receipts/` (`images/`, `corners.csv`, `text/`).

**Why not only the Kaggle dataset in the brief?** The Kaggle *Invoice and Receipt Images* set has no corner labels, so
detection accuracy cannot be measured on it, and it needs a Kaggle login. The scanner runs on it directly:
```bash
python scripts/scan.py path/to/kaggle_images/ --out results/kaggle_scans --pdf results/kaggle_scans/all.pdf
```

## Reproduce all results

```bash
python scripts/download_data.py
python scripts/evaluate.py                                # all 3 experiments, ~5-15 min (all CPU cores)
jupyter notebook notebooks/Document_Scanner.ipynb         # Run All (~1 min): every figure and table
```
`python scripts/evaluate.py --quick` checks the setup in about a minute. The development/test split is fixed (seed 7), and the
synthetic photos are deterministic, so results match up to small differences between Tesseract versions in the OCR numbers.

## Use the scanner

```bash
python scripts/scan.py photo.jpg                        # -> results/scans/photo_scan.png and .pdf (black-and-white)
python scripts/scan.py photo.jpg --mode gray --debug    # grey scan + image of the detected outline
python scripts/scan.py folder/ --pdf all_pages.pdf      # many photos -> one multi-page PDF
python scripts/scan_gui.py photo.jpg                    # GUI: drag the red corners, m = mode, s = save, q = quit
python scripts/scan_gui.py --webcam                     # live outline on the camera feed, SPACE = capture and edit
```

## How it works (short)

1. **Erase the text** with a 9×9 grey closing, so the strongest remaining edges belong to the paper boundary.
2. **Four cues** produce candidate outlines: auto-Canny edges (median-based thresholds; the photo border counts as an edge,
   so cut-off receipts close), brightness (Otsu on Lab L), low saturation (Otsu on 255 − S), and paper (Otsu on L − S).
3. Each contour becomes a **quadrilateral** (Douglas–Peucker with growing ε). A **refined copy** fits a robust Huber
   line to each side and intersects the lines.
4. **Score** = 0.40 · edge support + 0.30 · inside/outside contrast + 0.30 · area. Implausible angles or tiny areas are rejected.
   The weights were tuned on the 40 development photos only.
5. **Warp**: corners are ordered TL, TR, BR, BL, the output size comes from the side lengths, then
   `getPerspectiveTransform` + `warpPerspective`.
6. **Enhance**: divide by an estimated illumination background, then an adaptive mean threshold (C = 20) for black-and-white.

## Acknowledgements

* Real photos and annotations: M. Auad et al., "A filtering and image preparation approach to enhance OCR for fiscal
  receipts," SIBGRAPI 2024; images from the Express Expense free receipt dataset.
* The tutorial baseline follows the widely used OpenCV "document scanner" recipe (Canny + 4-point contour + warp).
  It is implemented here only for comparison. All other code was written for this project.
* Fonts: DejaVu (Bitstream Vera licence), Liberation (SIL OFL); licences in `assets/fonts/`.

## Team

|## Team

| Member | Student ID | Main responsibility |
|---|---|---|
| Amal Albaiji | 202201382 | Interactive GUI, manual corner adjustment, webcam mode, command-line tool, and PNG/PDF export. |
| Sara Alsheikh | 202301364 | Document detection, text-erasing closing, colour cues, candidate scoring, Huber refinement, corner ordering, and perspective correction. |
| Haya Alessa | 202201232 | Dataset preparation, synthetic data generation, enhancement modes, evaluation scripts, OCR performance, and error analysis. |

Licence: MIT (see `LICENSE`).
