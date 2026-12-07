"""Builds Document_Scanner.ipynb (run once; the notebook is then executed with nbconvert)."""
import nbformat as nbf

C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md(r"""
# Project 1 — Interactive Document Scanner and Perspective Corrector
**Computer Vision · Category 1: Fundamental Image Processing**

Goal: turn a smartphone photo of a receipt or page into a clean, top-down, black-and-white scan.

| Step | Technique | Section |
|---|---|---|
| Find the paper | Canny edge detection, contour approximation, **multi-cue candidates + scoring (ours)** | 4–5 |
| Flatten it | four-point **perspective warp** (homography) | 6 |
| Make it legible | illumination normalisation + adaptive thresholding | 7 |
| Measure it | IoU with manual corners on **real photos**, synthetic stress tests, OCR readability | 8–11 |
| Use it | CLI and GUI apps, PDF export | 12 |

All functions live in the package `src/docscan/`; this notebook explains and runs them.
""")

md("## 1. Setup")
code(r"""
import os, sys, json, time
ROOT = os.path.abspath('..') if os.path.basename(os.getcwd()) == 'notebooks' else os.getcwd()
os.chdir(ROOT); sys.path.insert(0, os.path.join(ROOT, 'src'))
import cv2, numpy as np, pandas as pd, matplotlib.pyplot as plt, pytesseract
plt.rcParams['figure.dpi'] = 80
from docscan import data, synth
from docscan.detect import (baseline_detect, detect_document, generate_candidates, auto_canny,
                            score_quad, refine_quad, contour_to_quad, WORK_H)
from docscan.geometry import order_corners, four_point_warp, quad_iou, corner_error, full_frame_quad, output_size
from docscan.enhance import enhance, enhance_gray, enhance_bw
from docscan.scanner import scan, draw_quad, save_pdf
from docscan.ocr_eval import ocr, cer, word_recall
print('OpenCV', cv2.__version__, '| Tesseract', pytesseract.get_tesseract_version(), '| NumPy', np.__version__)

def show(imgs, titles=None, cols=4, w=4.2, h=5.0):
    rows = int(np.ceil(len(imgs) / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(w * cols, h * rows))
    for i, ax in enumerate(np.atleast_1d(axes).ravel()):
        ax.axis('off')
        if i < len(imgs):
            im = imgs[i]
            ax.imshow(cv2.cvtColor(im, cv2.COLOR_BGR2RGB) if im.ndim == 3 else im, cmap='gray')
            if titles: ax.set_title(titles[i], fontsize=10)
    plt.tight_layout(); plt.show()
print('helpers ready')
""")

md(r"""
## 2. Data
**Real photos.** The Kaggle *Invoice and Receipt Images* set named in the brief has no corner labels (and needs a Kaggle login),
so detection accuracy could not be measured on it. We use **191 hand-held smartphone photos of restaurant receipts**
(Express Expense SRD) for which Auad et al. (SIBGRAPI 2024) published **manual four-corner annotations and manual text
transcriptions**. `python scripts/download_data.py` fetches them. The scanner itself runs on any photo, including the Kaggle images.

A fixed random split keeps **40 development photos** for design and tuning, and **151 test photos** that were never used
for any decision.
""")
code(r"""
ann = data.load_annotations()
dev, test = data.split_ids(list(ann))
sizes = pd.Series([data.load_image(i).shape[:2] for i in ann]).value_counts().head(5)
n_text = sum(data.load_text(i) is not None for i in ann)
print(f'{len(ann)} annotated photos  |  dev {len(dev)}  test {len(test)}  |  with transcription: {n_text}')
print('most common sizes (h, w):'); print(sizes.to_string())
ids = ['1000', '1002', '1022', '1040', '1134', '1197', '1078', '1014']
show([draw_quad(data.load_image(i), ann[i]) for i in ids], [f'{i} (manual corners)' for i in ids])
""")
code(r"""
print(open(os.path.join('data', 'receipts', 'text', '1001-receipt.txt'), encoding='utf-8', errors='ignore').read()[:400])
""")
md(r"""
**Synthetic photos** add what real data cannot: exact ground truth and control over one factor at a time.
A rendered page is projected by a random homography (rotation, perspective tilt, scale) onto one of four backgrounds,
then lighting falloff, shadow, blur, noise and JPEG compression are added.
""")
code(r"""
samples = [synth.make_sample(100 + k, bg, tilt_deg=25) for k, bg in enumerate(synth.BACKGROUNDS)]
show([draw_quad(s['image'], s['quad']) for s in samples], [f"{s['background']} (tilt {s['tilt']:.0f}°)" for s in samples], w=4.5, h=3.6)
""")

md(r"""
## 3. Theory in brief
* **Canny** edges: Gaussian smoothing, gradient magnitude and direction, non-maximum suppression, hysteresis between a low and a high threshold.
  We set them automatically from the median intensity *m*: low = (1−0.33)·m, high = (1+0.33)·m.
* **Contour approximation** (Douglas–Peucker, `approxPolyDP`): simplify a contour so no point is farther than ε from it.
  A page should simplify to **4 points** for ε ≈ 1–5 % of its perimeter.
* **Homography**: a plane seen from any viewpoint is related to its frontal view by a 3×3 matrix *H*,
  s·[x′ y′ 1]ᵀ = H·[x y 1]ᵀ, with 8 degrees of freedom, so **4 corner correspondences** determine it exactly.
* **Illumination model**: the photo is I = R·L (reflectance × light). Estimating L and dividing it out leaves flat paper.
""")

md("## 4. The classic tutorial pipeline (baseline), and why it fails on real photos")
code(r"""
img = data.load_image('1134'); gt = ann['1134']
s = WORK_H / img.shape[0]; small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
gray = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), (5, 5), 0)
edges_tutorial = cv2.Canny(gray, 75, 200)
cnts, _ = cv2.findContours(edges_tutorial, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
big = sorted(cnts, key=cv2.contourArea, reverse=True)[:5]
vis = small.copy(); cv2.drawContours(vis, big, -1, (0, 0, 255), 2)
print('vertices of the 5 largest contours after approxPolyDP(2 %):',
      [len(cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)) for c in big])
print('baseline result:', baseline_detect(img))
show([small, gray, edges_tutorial, vis], ['photo', 'grey + blur', 'Canny(75, 200)', '5 largest contours'], w=4, h=5)
""")
md(r"""
The text is full of strong edges, the paper edge is broken where it meets a similar-coloured table, and the receipt
runs off the photo. So **no contour simplifies to 4 points**, and the tutorial code finds nothing on this photo.
It failed this way on most of the real photos (Section 9).
""")

md(r"""
## 5. Our detector: several candidates, one score
1. **Erase the text first**: a 9×9 grey closing fills the thin dark strokes, so the edges left are mostly the paper boundary.
2. **Four cues**, each producing candidate outlines: edges (auto-Canny), brightness (Otsu on Lab L), low saturation
   (Otsu on 255 − S), and paper = bright AND colourless (Otsu on L − S). The photo border counts as an edge, so cut-off receipts still close.
3. **Contour → quadrilateral** with a growing ε, plus a **refined** copy: robust Huber line fits to the contour points along each side, intersected.
4. **Score** = 0.40·edge support + 0.30·contrast + 0.30·area; reject angles outside 40–140° or area < 8 %.
""")
code(r"""
no_text = cv2.morphologyEx(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
e_auto = auto_canny(cv2.GaussianBlur(no_text, (5, 5), 0))
L = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)[..., 0]; S = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1]
paper = cv2.normalize(L.astype(np.float32) - S.astype(np.float32), None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
_, m_paper = cv2.threshold(cv2.GaussianBlur(paper, (7, 7), 0), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
show([no_text, e_auto, 255 - S, m_paper], ['text erased (closing 9×9)', 'auto-Canny on it', '255 − saturation', 'paper cue: Otsu(L − S)'], w=4, h=5)
""")
code(r"""
quad, dbg = detect_document(img, return_debug=True)
rows = [dict(rank=k + 1, cue=cue, score=round(sc, 3), **{k2: round(v, 3) for k2, v in p.items()},
             IoU_with_truth=round(quad_iou(q / dbg['scale'], gt, img.shape), 3))
        for k, (sc, q, cue, p) in enumerate(dbg['candidates'][:8])]
display(pd.DataFrame(rows))
vis = small.copy()
for sc, q, cue, p in dbg['candidates'][:6]:
    cv2.polylines(vis, [np.round(q).astype(np.int32)], True, (0, 160, 255), 2)
cv2.polylines(vis, [np.round(quad * dbg['scale']).astype(np.int32)], True, (0, 0, 255), 3)
cv2.polylines(vis, [np.round(gt * dbg['scale']).astype(np.int32)], True, (0, 200, 0), 2)
print(f"chosen: {dbg['source']}  |  IoU with manual corners = {quad_iou(quad, gt, img.shape):.3f}")
show([vis], ['candidates (orange), chosen (red), manual truth (green)'], cols=1, w=6, h=7)
""")
md("**Refinement** fixes outlines pulled off by shadows or table highlights:")
code(r"""
m_open = cv2.morphologyEx(cv2.morphologyEx(m_paper, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)), cv2.MORPH_OPEN,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
c = max(cv2.findContours(m_open, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
q0 = order_corners(contour_to_quad(c)); q1 = refine_quad(q0, c)
v0, v1 = small.copy(), small.copy()
cv2.polylines(v0, [np.round(q0).astype(np.int32)], True, (0, 0, 255), 3); cv2.polylines(v1, [np.round(q1).astype(np.int32)], True, (0, 0, 255), 3)
print(f'IoU before refinement {quad_iou(q0 / s, gt, img.shape):.3f}  ->  after {quad_iou(q1 / s, gt, img.shape):.3f}')
show([v0, v1], ['polygon approximation', 'after robust side-line fits'], cols=2, w=4.5, h=5.5)
""")

md(r"""
## 6. Perspective correction
Corners are ordered TL, TR, BR, BL by angle around the centroid (robust to strong rotation). The output size is the longer
of each pair of opposite sides, and `getPerspectiveTransform` solves the 8 unknowns of *H* from the 4 correspondences.
""")
code(r"""
photo = data.load_image('1040'); q = detect_document(photo)
print('ordered corners (TL, TR, BR, BL):\n', np.round(q, 1))
print('output size (w, h):', output_size(order_corners(q)))
warped, H = four_point_warp(photo, q)
np.set_printoptions(precision=4, suppress=True); print('homography H =\n', H / H[2, 2])
src = np.hstack([q, np.ones((4, 1), np.float32)]).T; dst = H @ src; dst = (dst[:2] / dst[2]).T
print('corners mapped by H:\n', np.round(dst, 1))
show([draw_quad(photo, q), warped], ['detected outline', 'flattened (warped)'], cols=2, w=5, h=6.5)
""")

md(r"""
## 7. Making it legible: enhancement modes
The flattened page still has uneven light. Background L = median(dilate(I)) (dilation erases thin text) is divided out.
Then **bw** applies a threshold. On all 40 development photos we compared global Otsu with adaptive (local mean) thresholds
by how many transcription words Tesseract could read:
""")
code(r"""
items = [(scan(data.load_image(r), mode='color').warped, data.load_text(r)) for r in dev if data.load_text(r)]
variants = {'gray (no threshold)': lambda w: enhance_gray(w), 'bw: global Otsu': lambda w: enhance_bw(w, 'otsu'),
            'bw: adaptive mean, C=12': lambda w: enhance_bw(w, 'adaptive', C=12),
            'bw: adaptive mean, C=20 (chosen)': lambda w: enhance_bw(w, 'adaptive', C=20)}
res = {k: np.mean([word_recall(ocr(f(w)), t) for w, t in items]) for k, f in variants.items()}
display(pd.Series(res, name='word recall (dev photos)').map('{:.1%}'.format).to_frame())
w0 = items[3][0]
show([w0, enhance(w0, 'color'), enhance(w0, 'gray'), enhance(w0, 'bw')], ['warped', 'color', 'gray', 'bw'], w=3.8, h=5.5)
""")
md(r"""
After illumination is divided out, even global Otsu works reasonably. The **adaptive mean threshold with C = 20** reads the
most words, so it is the default for black-and-white. The constant matters: C = 12 keeps paper texture as noise specks.
Grey without any threshold reads best of all, because thresholding discards faint thermal print. So the apps offer all
three modes: **bw** for a crisp archive copy, **gray** for OCR.
""")

md(r"""
## 8. Tuning on the development set only
The score's weights and the partial credit for border pixels that only follow the photo frame were chosen by a grid search
on the 40 development photos. This cell repeats the frame-credit part:
""")
code(r"""
import docscan.detect as D
rows = []
for fc in [1.0, 0.5, 0.25]:
    D.FRAME_CREDIT = fc
    ious = [quad_iou(D.detect_document(data.load_image(r)), ann[r], data.load_image(r).shape) for r in dev]
    rows.append(dict(frame_credit=fc, mean_IoU_dev=np.mean(ious), IoU_over_0_9=np.mean(np.array(ious) >= 0.9)))
D.FRAME_CREDIT = 0.25
display(pd.DataFrame(rows).style.format({'mean_IoU_dev': '{:.3f}', 'IoU_over_0_9': '{:.0%}'}).hide(axis='index'))
""")
md("With full credit (1.0), the outline of the whole photo always wins, because its border lies entirely on the frame. Reducing the credit fixes this.")

md(r"""
## 9. Experiment 2: real photos (151 test photos, manual corners)
`python scripts/evaluate.py` runs all experiments and saves the results. Here we load and analyse them.
**IoU** = area(prediction ∩ truth) / area(prediction ∪ truth). Corner error is the mean corner distance as a % of the image diagonal.
""")
code(r"""
summ = json.load(open('results/summary.json'))
R = pd.read_csv('results/real_detection.csv', dtype={'id': str})
order = ['full frame', 'baseline', 'edges only', 'colour cues only', 'ours (all cues)']
tbl = pd.DataFrame(summ['real']).T.loc[order][['mean_iou', 'median_iou', 'success_90', 'success_80', 'corner_err_pct', 'ms']]
tbl.columns = ['mean IoU', 'median IoU', 'IoU ≥ 0.9', 'IoU ≥ 0.8', 'median corner err (% diag)', 'ms / photo']
display(tbl.style.format({'mean IoU': '{:.3f}', 'median IoU': '{:.3f}', 'IoU ≥ 0.9': '{:.1%}', 'IoU ≥ 0.8': '{:.1%}',
                          'median corner err (% diag)': '{:.2f}', 'ms / photo': '{:.0f}'}))
from IPython.display import Image as IPImage
display(IPImage('results/fig_real_detection.png', width=1000))
""")
code(r"""
B = R[R.method == 'baseline']
found = (B.iou > R[R.method == 'full frame'].set_index('id').loc[B.id].iou.values + 1e-6).mean()
print(f'Baseline produced its own 4-point outline (better than full frame) on only {found:.0%} of test photos;')
print('otherwise it falls back to scanning the whole photo.')
O = R[R.method == 'ours (all cues)'].set_index('id').iou
F = R[R.method == 'full frame'].set_index('id').iou
print(f'Ours beats the full frame on {(O > F + 0.01).mean():.0%} of photos, ties on {(abs(O - F) <= 0.01).mean():.0%}, loses on {(O < F - 0.01).mean():.0%}.')
""")

md("### Success and failure examples (test photos)")
code(r"""
ranked = O.sort_values()
def panel(rid):
    im = data.load_image(rid); q = detect_document(im)
    v = cv2.polylines(im.copy(), [np.round(ann[rid]).astype(np.int32)], True, (0, 200, 0), 6)
    return cv2.polylines(v, [np.round(q).astype(np.int32)], True, (0, 0, 255), 4)
best, worst = list(ranked.index[-4:]), list(ranked.index[:4])
show([panel(r) for r in best], [f'{r}: IoU {O[r]:.2f}' for r in best], w=4, h=5)
show([panel(r) for r in worst], [f'{r}: IoU {O[r]:.2f} (failure)' for r in worst], w=4, h=5)
print('green = manual corners, red = ours')
""")
md(r"""
**Why the failures happen.** (1) The receipt is on white or light paper or a light tray, so neither edges nor colour separate it.
(2) Long receipts that leave the photo: the annotators placed the bottom corners inside the frame, while our outline follows
the paper to the border (still a usable scan, but it is scored as an error). (3) Strong folds or curls make the paper
non-planar, so no single quadrilateral fits.
""")

md("## 10. Experiment 1: synthetic photos with exact corners")
code(r"""
display(pd.DataFrame(summ['synthetic']).T.style.format('{:.3f}'))
display(pd.DataFrame(summ['tilt']).T.style.format('{:.3f}'))
display(IPImage('results/fig_synthetic_detection.png', width=1000))
""")
md(r"""
Ours is near-perfect on dark, wood and cluttered backgrounds at every tilt. The baseline depends on the background and
often finds no 4-point contour. The **light background is the failure case for both**: paper and desk have almost the same brightness
and colour, so the boundary carries very little signal. This matches failure type (1) on real photos.
""")

md("## 11. Experiment 3: does scanning make the receipt readable? (OCR)")
code(r"""
Oc = pd.read_csv('results/real_ocr.csv', dtype={'id': str})
order = ['raw photo', 'ours: color', 'ours: gray', 'ours: bw', 'manual corners: gray']
t = Oc.groupby('version')[['word_recall', 'cer']].agg(['mean', 'median']).loc[order]
display(t.style.format('{:.1%}'))
display(IPImage('results/fig_ocr.png', width=1000))
""")
code(r"""
rid = test[3]; im = data.load_image(rid); truth = data.load_text(rid)
raw_t, scan_t = ocr(im), ocr(scan(im, mode='gray').page)
print(f'photo {rid}: word recall raw {word_recall(raw_t, truth):.0%} -> scanned {word_recall(scan_t, truth):.0%}\n')
print('--- OCR of raw photo (first lines) ---'); print('\n'.join([l for l in raw_t.splitlines() if l.strip()][:8]) or '(Tesseract found no text in the raw photo)')
print('\n--- OCR of scanned page (first lines) ---'); print('\n'.join([l for l in scan_t.splitlines() if l.strip()][:8]))
""")
md(r"""
Scanning raises the share of transcription words Tesseract recovers and lowers the character error. Two observations:
* The **grey** scan reads best. Black-and-white is the most legible to a person, but thresholding loses some faint thermal print.
* Using the **manual corners** reads about 9 points more words than our detected corners. So detection errors still cost
  OCR accuracy on the hardest photos (light backgrounds, curled receipts), and better detection would pay off directly.
""")

md("## 12. Output: PDF export, command line and graphical interface")
code(r"""
pages = [scan(data.load_image(r), mode='bw').page for r in test[:3]]
os.makedirs('results/scans', exist_ok=True)
save_pdf(pages, 'results/scans/notebook_example.pdf')
import pypdf
print('PDF pages:', len(pypdf.PdfReader('results/scans/notebook_example.pdf').pages), '-> results/scans/notebook_example.pdf')
show(pages, [f'page {k + 1}' for k in range(3)], cols=3, w=3.5, h=5)
""")
code(r"""
import subprocess
out = subprocess.run([sys.executable, 'scripts/scan.py', 'data/samples/', '--pdf', 'results/scans/samples.pdf'],
                     capture_output=True, text=True); print(out.stdout or out.stderr)
print('GUI keys:' + open('scripts/scan_gui.py').read().split('Keys')[1].split(chr(34) * 3)[0])
""")

md("## 13. Conclusions")
code(r"""
r = summ['real']
print(f"Real photos (151 test): mean IoU  baseline {r['baseline']['mean_iou']:.3f}  |  full frame {r['full frame']['mean_iou']:.3f}  |  ours {r['ours (all cues)']['mean_iou']:.3f}")
print(f"IoU >= 0.9:             baseline {r['baseline']['success_90']:.0%}  |  full frame {r['full frame']['success_90']:.0%}  |  ours {r['ours (all cues)']['success_90']:.0%}")
o = summ['ocr']
print(f"OCR word recall: raw photo {o['raw photo']['word_recall']:.1%} -> scanned (gray) {o['ours: gray']['word_recall']:.1%}  (manual corners {o['manual corners: gray']['word_recall']:.1%})")
print(f"Speed: {r['ours (all cues)']['ms']:.0f} ms per photo for detection")
""")
md(r"""
* The tutorial pipeline (Canny + largest 4-point contour) **rarely works on real hand-held photos**: text edges, broken paper edges and cut-off receipts defeat it.
* Erasing text before edge detection, combining edge and colour cues, refining sides with robust line fits, and **scoring** the
  candidates gives reliable outlines on real photos and is near-perfect on synthetic dark, wood and cluttered scenes.
  On real receipts the colour cues do most of the work (the ablation shows edges alone are much weaker), while edges keep the
  result robust on coloured or cluttered backgrounds.
* Illumination division followed by an **adaptive threshold** gives legible black-and-white pages; scanning improves OCR word recall on real receipts (grey mode best).
* Limits: light backgrounds, non-planar (curled or folded) paper, and receipts longer than the photo.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = C
nb["metadata"] = {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                  "language_info": {"name": "python"}}
nbf.write(nb, "notebooks/Document_Scanner.ipynb")
print("cells:", len(C))
