// Builds docs/Project1_Report.docx from results/summary.json and the figures in results/ and docs/figures/.
// Run from the repository root:  node docs/build_report.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, ImageRun, LevelFormat, PageNumber, Footer, Header, BorderStyle, PageBreak, TabStopType,
} = require("docx");

const S = JSON.parse(fs.readFileSync("results/summary.json", "utf8"));
const r = S.real, o = S.ocr;
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const f3 = (x) => x.toFixed(3);

const FONT = "Calibri";
const PAGE_W = 11906, MARGIN = 1247;                   // A4, ~2.2 cm margins
const CONTENT_W = PAGE_W - 2 * MARGIN;                 // 9412 DXA

// ---------- inline **bold** / *italic* parser ----------
function runs(text, base = {}) {
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*)/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }));
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }));
    last = m.index + t.length;
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }));
  return out;
}
const P = (text, opts = {}) => new Paragraph({ children: runs(text), spacing: { after: 120, line: 288 }, alignment: AlignmentType.JUSTIFIED, ...opts });
const H1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const EQ = (t) => new Paragraph({ children: [new TextRun({ text: t, italics: true, font: "Cambria Math" })], alignment: AlignmentType.CENTER, spacing: { before: 60, after: 140 } });
const BUL = (t) => new Paragraph({ children: runs(t), numbering: { reference: "bullets", level: 0 }, spacing: { after: 60, line: 276 } });
const NUM = (t, ref = "numbers") => new Paragraph({ children: runs(t), numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 276 } });
const CAP = (t) => new Paragraph({ children: runs(t, { size: 19, color: "4A5568" }), alignment: AlignmentType.CENTER, spacing: { before: 60, after: 220 } });

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}
function IMG(file, widthIn = 6.3) {
  const { w, h, data } = pngSize(file);
  const wpx = widthIn * 96, hpx = (wpx * h) / w;
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 40 }, keepNext: true,
    children: [new ImageRun({ type: "png", data, transformation: { width: wpx, height: hpx },
      altText: { title: path.basename(file), description: path.basename(file), name: path.basename(file) } })],
  });
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "B8C2D6" };
const borders = { top: border, bottom: border, left: border, right: border };
function TABLE(header, rows, widths, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const mk = (text, isHead, bold, fill) => new TableCell({
    borders, width: { size: 0, type: WidthType.DXA }, margins: { top: 50, bottom: 50, left: 90, right: 90 },
    shading: { fill: fill || (isHead ? "E8EEF9" : "FFFFFF"), type: ShadingType.CLEAR, color: "auto" },
    children: [new Paragraph({ children: runs(String(text), { size: 19, bold: isHead || bold }), spacing: { after: 0 } })],
  });
  const highlight = opts.highlight || [];
  const tr = [new TableRow({ tableHeader: true, children: header.map((h) => mk(h, true)) })];
  rows.forEach((row, i) => tr.push(new TableRow({ children: row.map((c) => mk(c, false, highlight.includes(i), highlight.includes(i) ? "EEF3FD" : null)) })));
  // set explicit widths on every cell
  tr.forEach((row) => row.options.children.forEach((cell, j) => { cell.options.width = { size: widths[j], type: WidthType.DXA }; }));
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: tr.map((row) =>
    new TableRow({ tableHeader: row.options.tableHeader, children: row.options.children.map((c, j) => new TableCell({ ...c.options, width: { size: widths[j], type: WidthType.DXA } })) })) });
}
const SP = () => new Paragraph({ children: [], spacing: { after: 80 } });

// ---------- numbers ----------
const ours = r["ours (all cues)"], base = r["baseline"], ff = r["full frame"], eo = r["edges only"], co = r["colour cues only"];
const syn = S.synthetic, tilt = S.tilt;

const children = [];
const add = (...xs) => children.push(...xs);

// ---------- title page ----------
add(
  new Paragraph({ spacing: { before: 1400, after: 200 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Computer Vision · Final Project Report · Project 1", size: 24, color: "2F6FDF", bold: true })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new TextRun({ text: "Interactive Document Scanner and Perspective Corrector", size: 44, bold: true, color: "14213D" })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 600 }, children: [new TextRun({ text: "Multi-cue page detection, four-point perspective warping and illumination-normalised thresholding, evaluated on real smartphone receipt photos", size: 26, italics: true, color: "4A5568" })] }),
  TABLE(["Team member", "Student ID"], [["[Name 1]", "[ID]"], ["[Name 2]", "[ID]"], ["[Name 3]", "[ID]"], ["[Name 4]", "[ID]"], ["[Name 5]", "[ID]"]], [4700, 2600]),
  new Paragraph({ spacing: { before: 500 }, alignment: AlignmentType.CENTER, children: runs("**Code repository:** https://github.com/[your-username]/document-scanner (also submitted as a zip file)") }),
  new Paragraph({ alignment: AlignmentType.CENTER, children: runs("Category 1: Fundamental Image Processing & Color Analysis · December 2026") }),
  new Paragraph({ children: [new PageBreak()] }),
);

// ---------- abstract ----------
add(H1("Abstract"),
  P(`Smartphone photos of receipts and pages are tilted, surrounded by clutter and unevenly lit, which makes them hard to archive or read automatically. We built a document scanner that finds the paper in such a photo, warps it to a flat top-down view with a four-point homography, and produces a legible colour, grey or black-and-white page as PNG or PDF, through both a command-line tool and an interactive GUI with draggable corners and live webcam detection. The classic tutorial pipeline (Canny edges and the largest four-point contour) finds its own outline on only 5% of real receipt photos. We instead erase the text before edge detection, generate candidate outlines from four cues (edges, brightness, low saturation and a combined "paper" cue), refine each side with a robust Huber line fit, and choose the candidate with the best edge-support, contrast and area score. On 151 real hand-held receipt photos with manual corner annotations, unseen during development, our detector reaches a mean IoU of **${f3(ours.mean_iou)}** (baseline ${f3(base.mean_iou)}, no detection ${f3(ff.mean_iou)}) and an IoU of at least 0.9 on **${pct(ours.success_90)}** of photos (baseline ${pct(base.success_90)}), at ${Math.round(ours.ms)} ms per photo. On synthetic photos with exact corners it is near-perfect on dark, wood and cluttered backgrounds up to 40° camera tilt, but fails on a light-grey desk. Scanning raises the share of transcribed words that Tesseract recovers from ${pct(o["raw photo"].word_recall)} to ${pct(o["ours: gray"].word_recall)} (${pct(o["manual corners: gray"].word_recall)} with manual corners). Combining complementary cues and scoring the candidates is what makes the classical pipeline work on real photos; low-contrast backgrounds and non-planar paper remain open problems.`),
);

// ---------- 1 introduction ----------
add(H1("1. Introduction and Background"),
  H2("1.1 Context and motivation"),
  P("Receipts, invoices, forms and book pages are now routinely captured with a phone rather than a flatbed scanner, for expense reports, bookkeeping, archives and as input to OCR. A phone photo differs from a scan in three ways: the page is viewed at an angle, so it appears as a general quadrilateral rather than a rectangle; it lies on a desk, plate or wallet that adds clutter and edges; and room lighting and the photographer's own shadow make the paper unevenly bright. A document scanner app must undo all three automatically, quickly, on a phone or laptop CPU, and must let the user correct it when it fails."),
  H2("1.2 Problem statement"),
  P("Given a single colour photo that contains one page, find the four corners of the page, map the page to an upright rectangle with the correct aspect ratio, and produce a legible, thresholded black-and-white page (and grey or colour variants), exported as an image or PDF. We study four questions:"),
  NUM("How accurately can classical OpenCV techniques (Canny edges, contour approximation, perspective warping) locate the page in **real** hand-held photos, measured against manual corners?"),
  NUM("Why does the standard tutorial pipeline fail, and which changes fix it?"),
  NUM("How robust is the detector to background type and camera tilt?"),
  NUM("Does scanning make documents more readable, measured with OCR against manual transcriptions?"),
  H2("1.3 Contributions"),
  BUL("A **multi-hypothesis page detector**: text-erasing closing, four complementary cues, robust Huber side refinement and a scoring function, with no learned model."),
  BUL("An honest **evaluation on real photos** with manual corners (151 test photos, kept separate from 40 development photos used for every design decision), plus **synthetic stress tests** with exact ground truth and an **OCR readability** study."),
  BUL("Usable software: a modular Python package, a batch **command-line** scanner, an **interactive GUI** (drag corners, live preview, webcam mode) and multi-page **PDF export**."),
  H2("1.4 Related work"),
  P("**Edge-and-contour scanners.** The widely taught OpenCV recipe [15] blurs the image, runs Canny [1], extracts contours [3], and accepts the largest contour whose Douglas–Peucker approximation [2] has four vertices, before a four-point perspective warp [4]. It is fast and simple, but it assumes a closed, high-contrast paper boundary and a clean background. On receipts the printed text produces more edges than the paper, paper and table often have similar brightness, and long receipts leave the frame. Whittaker et al. [10] report the same weakness: traditional edge and corner detection does not robustly find the irregular edges of real receipts. Our results quantify this (Section 4.2)."),
  P("**Line- and segmentation-based methods.** Hough-transform pipelines fit the four boundary lines directly. They tolerate gaps, but they also lock onto table edges and text lines. Colour or graph-cut segmentation separates paper from background by appearance, but fails when the two look alike. Each cue fails in different conditions, which motivates combining several candidates and choosing among them with a score, rather than trusting one cue."),
  P("**Learned approaches and benchmarks.** The ICDAR 2015 SmartDoc challenge [8] established IoU (Jaccard index) of the page quadrilateral as the standard metric for smartphone document capture. Deep networks now regress page corners or segment the page, and DocUNet [11] removes curved, non-planar distortions. Auad et al. [9] use the Segment Anything Model plus homography to prepare receipts for OCR, which requires a GPU. These methods are more accurate on hard cases but need large training sets or heavy models. Our goal is a transparent CPU pipeline that runs in well under 0.1 s per photo and whose every step can be inspected, evaluated with the same IoU metric on real receipts."),
  P("**Binarisation and OCR.** Global Otsu thresholding [5] fails under uneven light, which local methods such as Sauvola's [6] address. We first divide out an estimated illumination background, which makes the page close to two-level, and then compare global and adaptive thresholds by how many words Tesseract [12] recovers."),
);

// ---------- 2 theory & method ----------
add(H1("2. Theory and Methodology"),
  H2("2.1 System overview"),
  P("Figure 1 shows the pipeline. The photo is resized to 600 pixels high, the text is erased, four cues each propose candidate outlines, every candidate is converted to a quadrilateral (plus a refined copy), all are scored, and the best is warped to a flat page and enhanced. In the GUI the user can drag any corner before the warp."),
  IMG("docs/figures/fig_pipeline.png", 6.5), CAP("**Figure 1.** System pipeline. Green: detection stages; orange: scoring; yellow: geometric correction; purple: output."),
  IMG("results/fig_steps.png", 6.5), CAP("**Figure 2.** The stages on a real photo. The tutorial's Canny map (2nd) is dominated by text; after the text is erased, the colour cue separates the paper; the best candidate (red) is warped and thresholded."),
  H2("2.2 Edge detection with text erased"),
  P("Canny [1] smooths with a Gaussian, computes the gradient magnitude and direction, keeps local maxima along the gradient direction (non-maximum suppression), and links edges by hysteresis between a low and a high threshold. Fixed thresholds (75, 200) suit only some photos, so we set them from the median intensity m of the smoothed image:"),
  EQ("T_low = (1 − σ)·m,   T_high = (1 + σ)·m,   σ = 0.33"),
  P("Before Canny we apply a 9×9 grey-level **morphological closing** (dilation then erosion). Dark strokes thinner than the kernel are filled with the surrounding paper brightness, so the strongest remaining edges are the paper boundary, not the text. A one-pixel frame is added around the edge map so that a receipt that runs off the photo still forms a closed contour."),
  H2("2.3 Colour cues"),
  P("Paper is usually brighter and less saturated than its surroundings. We threshold three channels with Otsu's method [5], which chooses the threshold t that maximises the between-class variance:"),
  EQ("σ²_B(t) = ω₀(t) · ω₁(t) · [μ₀(t) − μ₁(t)]²"),
  P("The channels are the lightness L of CIE Lab (brightness cue), 255 − S of HSV (low-saturation cue), and the normalised difference L − S (paper cue: bright *and* colourless). Each mask is closed and opened with a 15×15 kernel, then opened with a 21×21 ellipse to detach thin attachments such as table highlights and shadows."),
  H2("2.4 From contours to quadrilaterals, and robust refinement"),
  P("Contours are extracted by border following [3]. The convex hull of each large contour (at least 8% of the image) is simplified with Douglas–Peucker [2] at a growing tolerance ε = 1%, 2%, …, 9% of the perimeter until it has exactly four vertices; the minimum-area rotated rectangle is the last resort. Polygon simplification lets single protrusions (a shadow, a torn corner) pull a vertex away. So we add a **refined** candidate: every contour point within a band of a side (6% of √area, middle 80% of the side) is assigned to that side, a line is fitted with the Huber loss [7], which is quadratic for small residuals and linear for large ones, so outliers have bounded influence, and the four corners are re-computed as intersections of neighbouring lines:"),
  EQ("ρ_H(e) = ½e²  if |e| ≤ δ,   δ(|e| − ½δ)  otherwise"),
  H2("2.5 Scoring the candidates"),
  P("Each quadrilateral q receives a score in [0, 1]:"),
  EQ("score(q) = 0.40·edge(q) + 0.30·contrast(q) + 0.30·area(q)"),
  BUL("**edge(q)**: the share of q's border pixels lying within 4 px of a Canny edge. Border pixels that only follow the photo frame receive partial credit 0.25; without this, the outline of the whole photo always wins, because its border lies entirely on the frame."),
  BUL("**contrast(q)**: 0.5 + ΔL/255 + 0.5·ΔS/255, clipped to [0, 1], where ΔL is mean lightness inside minus in a 15-px ring outside, and ΔS is ring saturation minus inside saturation."),
  BUL("**area(q)**: area/(0.6 × image area), capped at 1, so larger pages are preferred."),
  P("Quadrilaterals with an interior angle outside [40°, 140°] or an area below 8% are rejected. If none survives, the whole photo is returned (it is assumed to be a scan already). The weights and the frame credit were chosen by grid search on the 40 development photos only (Section 3.3)."),
  H2("2.6 Perspective correction"),
  P("A plane seen from any viewpoint is related to its frontal view by a homography H, a 3×3 matrix defined up to scale (8 degrees of freedom) [4]:"),
  EQ("s · [x′, y′, 1]ᵀ = H · [x, y, 1]ᵀ"),
  P("Each corner correspondence gives two linear equations, so the four page corners determine H exactly (cv2.getPerspectiveTransform). Corners are first ordered top-left, top-right, bottom-right, bottom-left by their angle around the centroid, which is robust to rotations where the common x+y / x−y rule breaks. The output width and height are the longer of each pair of opposite sides, preserving the page's aspect ratio without a camera model. The page is resampled with bicubic interpolation (cv2.warpPerspective)."),
  H2("2.7 Illumination normalisation and thresholding"),
  P("The flattened page is modelled as I(x, y) = R(x, y)·L(x, y): reflectance times illumination. The illumination is estimated as B = median(dilate(I)), where the dilation erases thin dark text and a large median smooths what remains (kernels scale with page size), and is divided out: I′ = 255·I/B. This gives the **grey** mode, and applied per channel the **colour** mode. The **black-and-white** mode thresholds I′ with an adaptive mean threshold (a pixel is ink if I′(x, y) < mean of its block − C, block ≈ 1/25 of the page, C = 20) and removes isolated specks smaller than 4 pixels."),
);

// ---------- 3 implementation & data ----------
add(H1("3. Implementation and Dataset"),
  H2("3.1 Datasets"),
  P("**Real photos (main benchmark).** The brief suggests the Kaggle *Invoice and Receipt Images* dataset. It has no page-corner labels, so detection accuracy cannot be measured on it, and downloading needs a Kaggle account. The scanner runs on those images directly. For measurement we use **191 hand-held smartphone photos of restaurant receipts** from the Express Expense receipt dataset [14], for which Auad et al. [9] published **manual four-corner annotations** and **manual text transcriptions** of every receipt. The photos are mostly 1000×750 or 1000×562 pixels (some 450×338, 348×348, 400×300). They show varied tables, plates, wallets, hands and trays, often under uneven light, with long receipts that leave the frame. The script scripts/download_data.py fetches only the needed folders (about 20 MB) with a git sparse checkout."),
  P(`A fixed random split (seed 7) holds out **40 development photos**, used for every design and tuning decision, and **${S.n_real_test} test photos**, used only for the final numbers.`),
  P("**Synthetic photos (stress tests).** A rendered receipt or letter page is projected into a 1200×900 image by a homography that we choose: in-plane rotation ±25°, perspective tilt 0–45°, and random scale and offset. It is placed on one of four backgrounds: dark desk, wood grain, cluttered (coloured shapes and printed words), or a light-grey desk. Lighting falloff, a soft cast shadow, Gaussian blur (σ 0.3–1.5), sensor noise and JPEG compression (quality 60–92) are then added. The corners are therefore known exactly. We generate 40 photos per background and, for the tilt sweep, 20 photos for each of six tilt values on wood and cluttered backgrounds. Generation is deterministic."),
  H2("3.2 Implementation"),
  P("Python 3.13, OpenCV 5.0, NumPy, pandas, Matplotlib and Pillow; Tesseract 5.3.4 via pytesseract for the OCR study. The code is a package, src/docscan, with one module per concern: detect (baseline and our detector), geometry (ordering, warp, IoU), enhance (modes), scanner (end-to-end API and PDF export), synth, data and ocr_eval. The scripts are scan.py (batch command line), scan_gui.py (interactive), download_data.py, evaluate.py (all experiments, parallel over CPU cores) and make_figures.py. A Jupyter notebook explains and runs every step. The GUI uses only OpenCV windows, so it works on Windows, macOS and Linux without extra GUI libraries. Mouse callbacks drag the nearest corner (within 40 px), the scan preview refreshes after each change, and keys switch mode, re-detect, save (PNG + PDF), and move between photos. Webcam mode runs detection on every frame and freezes a frame for editing."),
  H2("3.3 Tuning on the development set"),
  TABLE(["Frame credit", "Mean IoU (40 dev photos)", "IoU ≥ 0.9"], [["1.00 (border = edge)", "0.801", "50%"], ["0.50", "0.873", "68%"], ["0.25 (chosen)", "0.892", "68%"]], [3200, 3400, 2812], { highlight: [2] }),
  CAP("**Table 1.** Partial credit for border pixels that only follow the photo frame, tuned on development photos."),
  P("The weight grid (steps of 0.05) gave equal-best results for 0.40/0.30/0.30, which we kept. For the black-and-white mode, Tesseract word recall on the development photos was 73.5% for grey (no threshold), 66.4% for global Otsu, 63.5% for adaptive C = 12 and **68.7% for adaptive C = 20** (chosen)."),
  H2("3.4 Evaluation metrics"),
  BUL("**IoU (Jaccard index)** of the detected and true quadrilaterals, computed on pixel masks: area(A∩B)/area(A∪B). This is the SmartDoc metric [8]. We report the mean, the median and the **success rate** at IoU ≥ 0.9 and ≥ 0.8."),
  BUL("**Corner error**: mean distance between corresponding corners, as a percentage of the image diagonal (resolution-independent)."),
  BUL("**OCR word recall**: share of the transcription's words (3+ characters) found in Tesseract's output, order-free, so robust to layout differences. **CER** = Levenshtein edit distance / transcription length, case-insensitive, whitespace collapsed."),
  BUL("**Runtime** per photo on one CPU core."),
);

// ---------- 4 results ----------
add(H1("4. Results and Analysis"),
  H2("4.1 Detection on real photos"),
  TABLE(["Method (151 test photos)", "Mean IoU", "Median IoU", "IoU ≥ 0.9", "IoU ≥ 0.8", "Corner err.", "ms/photo"], [
    ["No detection (whole photo)", f3(ff.mean_iou), f3(ff.median_iou), pct(ff.success_90), pct(ff.success_80), ff.corner_err_pct.toFixed(1) + "%", Math.round(ff.ms)],
    ["Tutorial baseline", f3(base.mean_iou), f3(base.median_iou), pct(base.success_90), pct(base.success_80), base.corner_err_pct.toFixed(1) + "%", Math.round(base.ms)],
    ["Ours: edges cue only", f3(eo.mean_iou), f3(eo.median_iou), pct(eo.success_90), pct(eo.success_80), eo.corner_err_pct.toFixed(1) + "%", Math.round(eo.ms)],
    ["Ours: colour cues only", f3(co.mean_iou), f3(co.median_iou), pct(co.success_90), pct(co.success_80), co.corner_err_pct.toFixed(1) + "%", Math.round(co.ms)],
    ["**Ours: all cues**", "**" + f3(ours.mean_iou) + "**", "**" + f3(ours.median_iou) + "**", "**" + pct(ours.success_90) + "**", pct(ours.success_80), "**" + ours.corner_err_pct.toFixed(1) + "%**", Math.round(ours.ms)],
  ], [2700, 1000, 1100, 1000, 1000, 1350, 1262], { highlight: [4] }),
  CAP("**Table 2.** Page detection on real receipt photos (median corner error as % of the image diagonal). The baseline falls back to the whole photo when it finds no 4-point contour."),
  IMG("results/fig_real_detection.png", 6.5), CAP("**Figure 3.** Left: mean IoU per method, including the ablation. Right: share of photos at or above each IoU threshold."),
  P(`**Why the baseline fails.** It produced its own four-point outline on only 5% of test photos and otherwise fell back to the whole photo. Its mean IoU (${f3(base.mean_iou)}) is even below "no detection" (${f3(ff.mean_iou)}), because when it does find a 4-point contour, it is often a box of text or a table edge. The cause is visible in Figure 2: printed text produces most of the edge pixels, and the paper boundary is broken where paper meets a similar-coloured table or leaves the frame, so no large contour simplifies to four vertices.`),
  P(`**Why ours works.** Our detector beats the whole-photo answer on 80% of photos, ties on 15% (receipts that fill the frame) and loses on 5%. Its median corner error is ${ours.corner_err_pct.toFixed(1)}% of the diagonal (about 22 px on a 1000×750 photo), against ${base.corner_err_pct.toFixed(1)}% for the baseline. The ablation explains where the gain comes from. On these receipts the **colour cues do most of the work** (${f3(co.mean_iou)} alone), because white receipts on darker or coloured surfaces separate well by lightness and saturation. Erasing the text makes even the edge cue alone (${f3(eo.mean_iou)}) far better than the tutorial's edges. Combining all cues adds little on real receipts (+0.001), but it matters on cluttered or coloured scenes where colour segmentation leaks (Section 4.2). Detection takes ${Math.round(ours.ms)} ms per photo, fast enough for the live webcam preview.`),
  IMG("results/fig_examples.png", 6.5), CAP("**Figure 4.** Best and worst test photos (green: manual corners; red: ours)."),
  P("**Failure analysis.** The worst cases share three causes (Figure 4, right). (1) **Low contrast**: a white receipt on white paper or a light tray gives neither an edge nor a colour difference. (2) **Ambiguous ground truth**: for long receipts that leave the frame, annotators placed the bottom corners inside the photo, while our outline follows the paper to the border. This is still a usable scan but is scored as an error. (3) **Non-planar paper**: folds and curls mean no single quadrilateral fits, and the cue masks merge paper with background through folds. Cases (1) and (3) are the ones learned detectors [8, 11] address."),
  H2("4.2 Synthetic stress tests"),
  TABLE(["Background", "Baseline IoU", "Ours IoU"], ["dark", "wood", "cluttered", "light"].map((b) => [b, f3(syn.baseline[b]), f3(syn["ours (all cues)"][b])]), [3000, 3200, 3212], {}),
  CAP("**Table 3.** Mean IoU on synthetic photos with exact corners (40 photos per background)."),
  IMG("results/fig_synthetic_detection.png", 6.5), CAP("**Figure 5.** Left: by background. Right: by camera tilt (wood and cluttered backgrounds)."),
  P(`With exact ground truth the picture is clearer. Ours reaches ${f3(syn["ours (all cues)"].dark)} (dark), ${f3(syn["ours (all cues)"].wood)} (wood) and ${f3(syn["ours (all cues)"].cluttered)} (cluttered), and stays above 0.92 from 0° to 40° of camera tilt, dropping to ${f3(tilt["ours (all cues)"]["45.0"])} at 45°, where the far edge becomes short and the angle check starts rejecting the true page. The baseline depends on the background (0.55 on cluttered scenes, where printed words and objects create competing 4-point contours). **The light-grey desk is a failure for both** (ours ${f3(syn["ours (all cues)"].light)}, baseline ${f3(syn.baseline.light)}). Paper and desk differ by only a few grey levels, the auto-Canny thresholds computed from the high median brightness miss the faint boundary, and the colour cues produce no clean mask. Our scorer then prefers a larger wrong region. This is the same failure as low-contrast real photos, and the GUI's manual corner editing is the practical remedy.`),
  H2("4.3 Does scanning help OCR?"),
  TABLE(["Input to Tesseract (151 test receipts)", "Word recall (mean)", "CER (mean)", "CER (median)"], ["raw photo", "ours: color", "ours: gray", "ours: bw", "manual corners: gray"].map((k) => [k, pct(o[k].word_recall), pct(o[k].cer), pct(o[k].cer_median)]), [3700, 1900, 1800, 2012], { highlight: [2] }),
  CAP("**Table 4.** OCR readability against the manual transcriptions."),
  IMG("results/fig_ocr.png", 6.5), CAP("**Figure 6.** OCR word recall and character error by input."),
  P(`Scanning raises word recall from ${pct(o["raw photo"].word_recall)} to ${pct(o["ours: gray"].word_recall)} and cuts the median CER from ${pct(o["raw photo"].cer_median)} to ${pct(o["ours: gray"].cer_median)}: removing perspective and uneven light helps Tesseract, which expects horizontal text lines of uniform contrast. Three further findings follow. First, **grey reads best**. Thresholding discards faint thermal print, so black-and-white is the format for archiving and human reading, and grey is better for OCR. Second, the adaptive threshold chosen on development photos did not carry over: on the test photos black-and-white reached ${pct(o["ours: bw"].word_recall)} recall and ${pct(o["ours: bw"].cer)} CER, while an earlier run with global Otsu gave 58.2% and 30.4%. With 40 development photos the difference between the two thresholds is within noise. We kept the pre-registered choice rather than re-tuning on test data. Third, scanning with the **manual corners** reaches ${pct(o["manual corners: gray"].word_recall)}, about 9 points higher, so better detection on the hard photos would pay off directly in OCR.`),
  IMG("results/fig_modes.png", 5.6), CAP("**Figure 7.** The three output modes on a warped receipt with uneven light."),
  H2("4.4 Limitations"),
  BUL("Low-contrast backgrounds (light desks, white tablecloths) defeat both edge and colour cues."),
  BUL("A single homography cannot flatten curled or folded paper."),
  BUL("Receipts longer than the photo can only be scanned in parts."),
  BUL("The development set is small (40 photos), so finer choices, such as the threshold constant, are not reliably distinguishable."),
  BUL("The real benchmark contains only receipts; other documents (A4 pages, books) are covered only by the synthetic tests."),
);

// ---------- 5 conclusion ----------
add(H1("5. Conclusion and Future Work"),
  P(`We built and evaluated a complete document scanner, with command-line, GUI and webcam interfaces and PDF output, and answered the four questions of Section 1.2. (1) On real hand-held receipt photos our classical pipeline locates the page with a mean IoU of ${f3(ours.mean_iou)} and IoU ≥ 0.9 on ${pct(ours.success_90)} of photos, in ${Math.round(ours.ms)} ms. (2) The tutorial pipeline fails (own outline on 5% of photos, IoU ${f3(base.mean_iou)}) because text edges dominate and paper boundaries are broken. Erasing text, using colour cues and scoring several candidates fixes most cases. (3) The detector is robust to tilt up to 40° and to dark, wood and cluttered backgrounds, but not to light backgrounds. (4) Scanning improves OCR word recall by ${((o["ours: gray"].word_recall - o["raw photo"].word_recall) * 100).toFixed(1)} points, with grey output best for OCR.`),
  P("**Future work**, in order of expected benefit:"),
  NUM("**Low-contrast pages**: add a gradient-based cue with locally adaptive edge thresholds (or a structured-forest edge detector), and a learned verifier that rejects wrong candidates.", "numbers2"),
  NUM("**Learned corner regression**: fine-tune a small CNN on SmartDoc-style data, keeping our candidates as fallback and verification.", "numbers2"),
  NUM("**Curved pages**: replace the homography with a thin-plate-spline or DocUNet-style dewarping [11].", "numbers2"),
  NUM("**Long receipts**: stitch several overlapping photos with feature matching before scanning.", "numbers2"),
  NUM("**Mobile deployment**: the pipeline uses only OpenCV, so it can be ported to Android or iOS with OpenCV's mobile builds.", "numbers2"),
);

// ---------- 6 contributions ----------
add(H1("6. Contributions of Team Members"),
  TABLE(["Member", "Primary responsibilities"], [
    ["[Name 1] ([ID])", "Detection: text-erasing closing, colour cues, candidate scoring, Huber refinement"],
    ["[Name 2] ([ID])", "Perspective warp, corner ordering, enhancement modes, PDF export"],
    ["[Name 3] ([ID])", "Interactive GUI, webcam mode, command-line tool"],
    ["[Name 4] ([ID])", "Datasets, synthetic generator, evaluation scripts, error analysis"],
    ["[Name 5] ([ID])", "Report, presentation, README and repository organisation"],
  ], [2700, 6712]),
  P("*Edit this table to match the actual division of work. All members took part in testing and in the presentation.*"),
);

// ---------- references ----------
const refs = [
  'J. Canny, "A computational approach to edge detection," IEEE Trans. Pattern Analysis and Machine Intelligence, vol. PAMI-8, no. 6, pp. 679–698, 1986.',
  'D. H. Douglas and T. K. Peucker, "Algorithms for the reduction of the number of points required to represent a digitized line or its caricature," Cartographica, vol. 10, no. 2, pp. 112–122, 1973.',
  'S. Suzuki and K. Abe, "Topological structural analysis of digitized binary images by border following," Computer Vision, Graphics, and Image Processing, vol. 30, no. 1, pp. 32–46, 1985.',
  'R. Hartley and A. Zisserman, Multiple View Geometry in Computer Vision, 2nd ed. Cambridge University Press, 2004.',
  'N. Otsu, "A threshold selection method from gray-level histograms," IEEE Trans. Systems, Man, and Cybernetics, vol. 9, no. 1, pp. 62–66, 1979.',
  'J. Sauvola and M. Pietikäinen, "Adaptive document image binarization," Pattern Recognition, vol. 33, no. 2, pp. 225–236, 2000.',
  'P. J. Huber, "Robust estimation of a location parameter," Annals of Mathematical Statistics, vol. 35, no. 1, pp. 73–101, 1964.',
  'J.-C. Burie et al., "ICDAR2015 competition on smartphone document capture and OCR (SmartDoc)," in Proc. 13th Int. Conf. Document Analysis and Recognition (ICDAR), 2015, pp. 1161–1165.',
  'M. W. Auad, S. C. Alves, G. S. Kakizaki, J. C. S. Reis, and M. M. Silva, "A filtering and image preparation approach to enhance OCR for fiscal receipts," in Proc. 37th Conf. Graphics, Patterns and Images (SIBGRAPI), 2024. Data: https://zenodo.org/records/13688441',
  'E. Whittaker, M. Tanaka, and I. Kitagishi, "Automatic detection and rectification of paper receipts on smartphones," arXiv:2303.05763, 2023.',
  'K. Ma, Z. Shu, X. Bai, J. Wang, and D. Samaras, "DocUNet: Document image unwarping via a stacked U-Net," in Proc. IEEE Conf. Computer Vision and Pattern Recognition (CVPR), 2018, pp. 4700–4709.',
  'R. Smith, "An overview of the Tesseract OCR engine," in Proc. 9th ICDAR, 2007, pp. 629–633.',
  'G. Bradski, "The OpenCV library," Dr. Dobb\'s Journal of Software Tools, 2000.',
  'ExpressExpense, "Free receipt images: OCR machine learning dataset." Online: https://expressexpense.com/blog/free-receipt-images-ocr-machine-learning-dataset/',
  'A. Rosebrock, "How to build a kick-ass mobile document scanner in just 5 minutes," PyImageSearch, 2014 (the tutorial pipeline used as our baseline).',
];
add(H1("References"), ...refs.map((t, i) => new Paragraph({ children: [new TextRun({ text: `[${i + 1}] `, bold: true, size: 20 }), new TextRun({ text: t, size: 20 })], spacing: { after: 80 }, indent: { left: 440, hanging: 440 } })));

add(H1("Appendix A. Reproducing the results"),
  TABLE(["Step", "Command"], [
    ["Install", "pip install -r requirements.txt (Tesseract only for the OCR study)"],
    ["Download real photos", "python scripts/download_data.py"],
    ["All experiments (Tables 2–4, Figures 3–6)", "python scripts/evaluate.py"],
    ["Illustration figures (2, 4, 7)", "python scripts/make_figures.py"],
    ["Walk-through with all outputs", "notebooks/Document_Scanner.ipynb → Run All"],
    ["Scan photos / GUI", "python scripts/scan.py photo.jpg  ·  python scripts/scan_gui.py photo.jpg"],
  ], [3400, 6012]),
);

// ---------- document ----------
const doc = new Document({
  creator: "Project 1 team", title: "Interactive Document Scanner and Perspective Corrector",
  styles: {
    default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 32, bold: true, color: "14213D" }, paragraph: { spacing: { before: 360, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: "2F6FDF" }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] },
    { reference: "numbers", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    { reference: "numbers2", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: 16838 }, margin: { top: 1247, bottom: 1247, left: MARGIN, right: MARGIN } } },
    headers: { default: new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [new TextRun({ text: "Project 1 · Interactive Document Scanner and Perspective Corrector", size: 16, color: "8A93A3" })] })] }) },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: ["Page ", PageNumber.CURRENT, " of ", PageNumber.TOTAL_PAGES], size: 18, color: "8A93A3" })] })] }) },
    children,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync("docs/Project1_Report.docx", buf); console.log("written docs/Project1_Report.docx"); });
