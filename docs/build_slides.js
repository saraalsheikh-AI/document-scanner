// Builds docs/Project1_Presentation.pptx. Run from the repository root: node docs/build_slides.js
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const S = JSON.parse(fs.readFileSync("results/summary.json", "utf8"));
const r = S.real, o = S.ocr;
const pct = (x, d = 1) => (100 * x).toFixed(d) + "%";
const f3 = (x) => x.toFixed(3);
const ours = r["ours (all cues)"], base = r["baseline"], ff = r["full frame"];

const THEME = {
  name: "Scanner", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1B2432", lt1: "FFFFFF", dk2: "0F3D3E", lt2: "EEF2F1", accent1: "0E7C7B", accent2: "E07A1F",
            accent3: "5B6B7F", accent4: "9FB7B5", accent5: "C9D6D4", accent6: "B3261E", hlink: "0E7C7B", folHlink: "5B6B7F" },
};
const HEX = { ink: "1B2432", teal: "0E7C7B", orange: "E07A1F", grey: "9AA3B2", slate: "5B6B7F", light: "EEF2F1", line: "D5DDDC" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                           // 13.33 x 7.5 in
pres.title = "Interactive Document Scanner and Perspective Corrector";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.1, w: 11.7, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: "Cambria" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.15, w: 11.0, h: 1.2, fontSize: 20, color: "C9D6D4", valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 10.6, h: 0.9, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", fontFace: "Cambria" }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 11, color: "8A93A3" },
});
pres.defineSlideMaster({
  title: "SECTION_TINT", background: { color: C.background2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 10.6, h: 0.9, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", fontFace: "Cambria" }, text: "" } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 11, color: "8A93A3" },
});

let sec = "";
function slide(master, title, section) {
  if (section && section !== sec) { pres.addSection({ title: section }); sec = section; }
  const s = pres.addSlide({ masterName: master, sectionTitle: sec });
  if (title) s.addText(title, { placeholder: "title" });
  return s;
}
const speaker = (s, who, dark = false) => s.addText(who, { x: 10.9, y: 0.45, w: 1.9, h: 0.4, fontSize: 12, bold: true, align: "right", color: dark ? "C9D6D4" : HEX.slate, isTextBox: true, margin: 0 });
const text = (s, t, o) => s.addText(t, { isTextBox: true, fontSize: 16, color: C.text1, valign: "top", ...o });
function card(s, x, y, w, h, title, body, opt = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: opt.fill || HEX.light }, line: { color: opt.fill || HEX.light } });
  s.addText(title, { x: x + 0.25, y: y + 0.2, w: w - 0.5, h: 0.5, fontSize: 18, bold: true, color: opt.titleColor || HEX.teal, isTextBox: true, margin: 0, valign: "top" });
  s.addText(body, { x: x + 0.25, y: y + 0.75, w: w - 0.5, h: h - 0.9, fontSize: 15, color: HEX.ink, isTextBox: true, margin: 0, valign: "top" });
}
function stat(s, x, y, w, value, label, color = HEX.teal) {
  s.addText(value, { x, y, w, h: 0.95, fontSize: 48, bold: true, color, fontFace: "Cambria", isTextBox: true, margin: 0 });
  s.addText(label, { x, y: y + 0.95, w, h: 0.6, fontSize: 14, color: HEX.slate, isTextBox: true, margin: 0, valign: "top" });
}
function img(s, file, x, y, w, h) {
  const b = fs.readFileSync(file); const iw = b.readUInt32BE(16), ih = b.readUInt32BE(20);
  let W = w, H = (w * ih) / iw; if (H > h) { H = h; W = (h * iw) / ih; }
  s.addImage({ path: file, x: x + (w - W) / 2, y: y + (h - H) / 2, w: W, h: H, altText: file.split("/").pop() });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  catAxisLabelColor: "5B6B7F", valAxisLabelColor: "5B6B7F", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 12, dataLabelColor: "1B2432",
  valGridLine: { color: "E3E8E7", size: 0.5 }, catGridLine: { style: "none" } };

// ===== 1. title =====
let s = slide("TITLE_DARK", null, "Introduction");
s.addText("Interactive Document Scanner and Perspective Corrector", { placeholder: "title" });
s.addText("Turning phone photos of receipts into clean, flat scans, tested on 151 real photos", { placeholder: "body" });
s.addText("Computer Vision · Project 1", { x: 0.8, y: 0.8, w: 6, h: 0.4, fontSize: 14, bold: true, color: "9FB7B5", isTextBox: true, margin: 0 });
s.addText("[Name 1] · [Name 2] · [Name 3] · [Name 4] · [Name 5]        [Section] · December 2026", { x: 0.8, y: 6.5, w: 11.5, h: 0.4, fontSize: 14, color: "C9D6D4", isTextBox: true, margin: 0 });
s.addNotes("SPEAKER 1. Introduce the team: one sentence each, name and the part you built. Then: 'We built a document scanner like CamScanner, using only classical OpenCV, and we measured how well it works on real phone photos.' About 30 seconds.");

// ===== 2. problem =====
s = slide("CONTENT", "Phone photos are not scans", "Introduction"); speaker(s, "Speaker 1");
card(s, 0.6, 1.6, 3.9, 3.0, "Tilted", "The page appears as a slanted quadrilateral, not a rectangle: text lines are skewed and shrink with distance.");
card(s, 4.72, 1.6, 3.9, 3.0, "Cluttered", "Tables, plates, wallets and hands add their own edges, often stronger than the paper's edge.");
card(s, 8.84, 1.6, 3.9, 3.0, "Unevenly lit", "Room light and the photographer's shadow make one side of the paper darker than the other.");
text(s, [{ text: "Goal: ", options: { bold: true, color: HEX.teal } }, { text: "find the four page corners, warp the page flat, and output a legible black-and-white scan (PNG or PDF), automatically, with a GUI to fix mistakes." }],
  { x: 0.6, y: 5.0, w: 12.1, h: 1.0, fontSize: 20 });
s.addNotes("SPEAKER 1. A phone photo differs from a scan in three ways: tilt, clutter and uneven light. A scanner app has to undo all three, quickly, and let the user correct it. That is our problem statement. About 1 minute.");

// ===== 3. questions =====
s = slide("SECTION_TINT", "Four questions we answer", "Introduction"); speaker(s, "Speaker 1");
const qs = ["How accurately can classical OpenCV (Canny, contours, perspective warp) find the page in REAL hand-held photos?",
  "Why does the standard tutorial pipeline fail, and what fixes it?",
  "How robust is the detector to background type and camera tilt?",
  "Does scanning make receipts more readable for OCR?"];
qs.forEach((q, i) => {
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: 1.65 + i * 1.18, w: 0.7, h: 0.7, fill: { color: HEX.teal }, line: { color: HEX.teal } });
  s.addText(String(i + 1), { x: 0.8, y: 1.65 + i * 1.18, w: 0.7, h: 0.7, fontSize: 22, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
  text(s, q, { x: 1.8, y: 1.7 + i * 1.18, w: 10.8, h: 0.7, fontSize: 20, valign: "middle", margin: 0 });
});
s.addNotes("SPEAKER 1. These four questions structure the talk, and we answer them in order at the end. Question 2 has a clear answer: the tutorial code almost never works on real photos. Hand over to Speaker 2 after the next slide.");

// ===== 4. related work =====
s = slide("CONTENT", "What exists, and the gap we fill", "Introduction"); speaker(s, "Speaker 1");
const hdr = (t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.teal } } });
s.addTable([
  [hdr("Approach"), hdr("Strength"), hdr("Weakness on real receipts")],
  ["Tutorial: Canny + largest 4-point contour + warp", "Simple, very fast", "Text edges dominate; broken or cut-off paper edges"],
  ["Hough lines", "Tolerates gaps in the edge", "Locks onto table edges and text lines"],
  ["Colour / graph-cut segmentation", "Uses paper appearance", "Fails when paper and background look alike"],
  ["Deep corner regression, DocUNet, SAM (SmartDoc, Auad 2024)", "Most accurate", "Training data and GPU needed; hard to inspect"],
], { x: 0.6, y: 1.55, w: 12.1, colW: [4.4, 3.2, 4.5], fontSize: 15, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.62, valign: "middle", margin: 0.08 });
text(s, [{ text: "Our angle: ", options: { bold: true, color: HEX.teal } }, { text: "keep the fast, inspectable classical pipeline, but generate candidates from several cues and let a score choose. Evaluate with the SmartDoc IoU metric on real photos." }],
  { x: 0.6, y: 5.35, w: 12.1, h: 1.0, fontSize: 18 });
s.addNotes("SPEAKER 1. Each classical cue fails in different conditions, and deep models need data and GPUs. So we combine several classical cues and score them. Hand over: 'Speaker 2 will show the method.'");

// ===== 5. pipeline =====
s = slide("CONTENT", "System pipeline", "Method"); speaker(s, "Speaker 2");
img(s, "docs/figures/fig_pipeline.png", 0.5, 1.4, 12.3, 5.4);
s.addNotes("SPEAKER 2. Left to right: resize to 600 pixels high and erase the text. Four cues each propose outlines. Every outline becomes a quadrilateral plus a refined copy. A score picks the best. Then the corners are ordered, the homography is computed and the page is warped and enhanced. In the GUI the user can drag corners before the warp.");

// ===== 6. steps =====
s = slide("CONTENT", "Why the tutorial fails, and how we fix it", "Method"); speaker(s, "Speaker 2");
img(s, "results/fig_steps.png", 0.4, 1.35, 12.5, 3.9);
card(s, 0.6, 5.35, 3.9, 1.55, "Text dominates", "Tutorial Canny (2nd image) finds text, not paper: no contour has 4 corners.", { fill: "FBEDE9", titleColor: "B3261E" });
card(s, 4.72, 5.35, 3.9, 1.55, "Erase text first", "A 9×9 closing fills thin dark strokes; the paper boundary remains.");
card(s, 8.84, 5.35, 3.9, 1.55, "Several cues", "Edges, brightness, low saturation, and 'paper' (bright and colourless).");
s.addNotes("SPEAKER 2. Image 2 is the tutorial's Canny map: almost every edge is text, and the receipt's edge is broken where it meets the wooden table. So the tutorial finds no 4-point contour. A morphological closing erases the text first. The low-saturation cue then separates the white paper from the wood. Orange outlines are candidates, red is the winner, and then it is warped and thresholded.");

// ===== 7. scoring & warp =====
s = slide("SECTION_TINT", "Choosing the outline and flattening the page", "Method"); speaker(s, "Speaker 2");
card(s, 0.6, 1.55, 6.0, 2.55, "Score every candidate", "score = 0.40 · edge support + 0.30 · contrast + 0.30 · area\nReject angles outside 40°–140°. Border that only follows the photo frame counts 0.25, or the whole photo always wins.", { fill: "FFFFFF" });
card(s, 6.75, 1.55, 6.0, 2.55, "Robust side refinement", "Fit a line to the contour points along each side with the Huber loss (outliers like shadows have bounded influence), then intersect neighbouring lines.", { fill: "FFFFFF" });
card(s, 0.6, 4.3, 6.0, 2.55, "Homography (4-point warp)", "s·[x′ y′ 1]ᵀ = H·[x y 1]ᵀ: 8 unknowns, so 4 corners solve H exactly. Output width and height = the longer opposite sides.", { fill: "FFFFFF" });
card(s, 6.75, 4.3, 6.0, 2.55, "Legible black-and-white", "Divide by the illumination background B = median(dilate(I)), then adaptive threshold: ink if I′ < local mean − 20.", { fill: "FFFFFF" });
s.addNotes("SPEAKER 2. Four ideas to know for Q&A. The score's weights and the 0.25 frame credit were tuned only on 40 development photos. Huber loss is quadratic for small errors and linear for big ones, so a shadow cannot drag a side. A homography has 8 degrees of freedom, so 4 corner pairs determine it. For black-and-white we divide out the uneven light, then threshold. Hand over to Speaker 3.");

// ===== 8. data =====
s = slide("CONTENT", "Data: real photos plus controlled tests", "Data and results"); speaker(s, "Speaker 3");
card(s, 0.6, 1.55, 6.0, 4.2, "Real: 191 receipt photos", "Hand-held phone photos (Express Expense), with MANUAL four-corner annotations and text transcriptions (Auad et al., SIBGRAPI 2024).\n\n40 development photos for every design decision; 151 test photos used only for final numbers.");
card(s, 6.75, 1.55, 6.0, 4.2, "Synthetic: exact ground truth", "Rendered pages projected by a homography we choose (tilt 0–45°, rotation ±25°) onto 4 backgrounds: dark, wood, cluttered, light grey. Shadow, blur, noise and JPEG added.\n\n160 photos + 120 for the tilt sweep.");
text(s, [{ text: "Why not only the Kaggle set from the brief? ", options: { bold: true } }, { text: "It has no corner labels, so accuracy cannot be measured on it. The scanner runs on it directly with scan.py." }],
  { x: 0.6, y: 6.0, w: 12.1, h: 0.8, fontSize: 16, color: HEX.slate });
s.addNotes("SPEAKER 3. The key point: we measure on REAL photos with corners marked by hand by other researchers. We never tuned anything on the 151 test photos. Synthetic photos let us change one factor at a time with exact corners. Metric: IoU, the overlap of our outline and the true outline, as in the ICDAR SmartDoc competition.");

// ===== 9. real results =====
s = slide("SECTION_TINT", "Real photos: 59% near-perfect vs 15%", "Data and results"); speaker(s, "Speaker 3");
s.addChart(pres.charts.BAR, [{ name: "Mean IoU", labels: ["No detection", "Tutorial baseline", "Ours: edges only", "Ours: colour cues only", "Ours: all cues"],
  values: ["full frame", "baseline", "edges only", "colour cues only", "ours (all cues)"].map((k) => +r[k].mean_iou.toFixed(3)) }], {
  x: 0.5, y: 1.45, w: 7.6, h: 5.4, barDir: "bar", chartColors: ["9AA3B2", "9AA3B2", "9FB7B5", "9FB7B5", "0E7C7B"], invertedColors: ["9AA3B2"],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0",
  showTitle: true, title: "Mean IoU with manual corners (151 test photos)", titleFontSize: 14, titleColor: "1B2432", showLegend: false, ...chartText });
stat(s, 8.6, 1.7, 4.2, pct(ours.success_90, 0), "of photos with IoU ≥ 0.9\n(baseline " + pct(base.success_90, 0) + ")");
stat(s, 8.6, 3.5, 4.2, ours.corner_err_pct.toFixed(1) + "%", "median corner error, % of diagonal\n(baseline " + base.corner_err_pct.toFixed(1) + "%)");
stat(s, 8.6, 5.3, 4.2, Math.round(ours.ms) + " ms", "per photo on one CPU core: fast enough for live webcam", HEX.ink);
s.addNotes(`SPEAKER 3. The tutorial baseline found its own outline on only 5% of test photos, so its mean IoU, ${f3(base.mean_iou)}, is even below doing nothing (${f3(ff.mean_iou)}). Ours reaches ${f3(ours.mean_iou)}, and ${pct(ours.success_90, 0)} of photos are near-perfect. The ablation shows that on these receipts the colour cues do most of the work. Erasing text makes even edges alone far better than the tutorial. All cues together matter more on cluttered scenes (next slide).`);

// ===== 10. synthetic =====
s = slide("CONTENT", "Controlled tests: robust to tilt, not to light desks", "Data and results"); speaker(s, "Speaker 3");
const bgs = ["dark", "wood", "cluttered", "light"];
s.addChart(pres.charts.BAR, [
  { name: "Tutorial baseline", labels: bgs, values: bgs.map((b) => +S.synthetic.baseline[b].toFixed(2)) },
  { name: "Ours", labels: bgs, values: bgs.map((b) => +S.synthetic["ours (all cues)"][b].toFixed(2)) }], {
  x: 0.5, y: 1.45, w: 6.2, h: 4.6, barDir: "col", barGrouping: "clustered", chartColors: ["9AA3B2", "0E7C7B"], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0.00", valAxisMinVal: 0, valAxisMaxVal: 1.1, valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 12,
  showTitle: true, title: "Mean IoU by background", titleFontSize: 14, titleColor: "1B2432", ...chartText });
const tl = ["0", "10", "20", "30", "40", "45"];
s.addChart(pres.charts.LINE, [
  { name: "Tutorial baseline", labels: tl.map((t) => t + "°"), values: tl.map((t) => +S.tilt.baseline[t + ".0"].toFixed(2)) },
  { name: "Ours", labels: tl.map((t) => t + "°"), values: tl.map((t) => +S.tilt["ours (all cues)"][t + ".0"].toFixed(2)) }], {
  x: 6.85, y: 1.45, w: 6.0, h: 4.6, chartColors: ["9AA3B2", "0E7C7B"], lineSize: 3, lineDataSymbolSize: 8, valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0",
  showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true, title: "Mean IoU vs camera tilt", titleFontSize: 14, titleColor: "1B2432", ...chartText });
text(s, [{ text: "Failure case: ", options: { bold: true, color: "B3261E" } }, { text: "on a light-grey desk paper and desk differ by a few grey levels, so neither edges nor colour separate them (IoU 0.20). Fix in practice: drag the corners in the GUI." }],
  { x: 0.6, y: 6.15, w: 12.1, h: 0.8, fontSize: 16 });
s.addNotes("SPEAKER 3. With exact corners: ours is about 0.98 on dark and wood, 0.92 on cluttered, and stays above 0.92 up to 40 degrees of tilt. The honest failure is the light-grey desk, and we will show it in the demo. Hand over to Speaker 4.");

// ===== 11. OCR =====
s = slide("SECTION_TINT", "Does scanning help OCR? Yes, grey mode most", "Data and results"); speaker(s, "Speaker 4");
const ok = ["raw photo", "ours: color", "ours: gray", "ours: bw", "manual corners: gray"];
s.addChart(pres.charts.BAR, [{ name: "Word recall", labels: ["Raw photo", "Scan: colour", "Scan: grey", "Scan: B&W", "Manual corners"], values: ok.map((k) => +(100 * o[k].word_recall).toFixed(1)) }], {
  x: 0.5, y: 1.45, w: 6.6, h: 5.3, barDir: "col", chartColors: ["9AA3B2", "0E7C7B", "0E7C7B", "0E7C7B", "E07A1F"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
  valAxisMinVal: 0, valAxisMaxVal: 85, showLegend: false, showTitle: true, title: "% of transcribed words Tesseract recovers (151 receipts)", titleFontSize: 14, titleColor: "1B2432", ...chartText });
img(s, "results/fig_modes.png", 7.3, 1.5, 5.6, 3.6);
text(s, [{ text: "Grey reads best: ", options: { bold: true, color: HEX.teal } }, { text: "thresholding drops faint thermal print. B&W is for archiving. Manual corners read 9 points more, so better detection still pays off." }],
  { x: 7.3, y: 5.3, w: 5.6, h: 1.5, fontSize: 15 });
s.addNotes(`SPEAKER 4. We ran Tesseract on the raw photo and on our scans and compared with the hand-typed text. Words found rise from ${pct(o["raw photo"].word_recall)} to ${pct(o["ours: gray"].word_recall)}. Grey is best for OCR; black-and-white is best for people and archives. Honest note for Q&A: the B&W threshold we chose on development photos did not beat Otsu on the test photos; with 40 photos that difference is within noise, and we did not re-tune on test data.`);

// ===== 12. failures =====
s = slide("CONTENT", "Where it still fails, and why", "Data and results"); speaker(s, "Speaker 4");
img(s, "results/fig_examples.png", 0.4, 1.3, 12.5, 3.8);
card(s, 0.6, 5.25, 3.9, 1.65, "Low contrast", "White receipt on white paper or a light tray: no edge, no colour difference.", { fill: "FBEDE9", titleColor: "B3261E" });
card(s, 4.72, 5.25, 3.9, 1.65, "Ambiguous truth", "Long receipts leave the photo; annotators put corners inside, we follow the paper.", { fill: "FBEDE9", titleColor: "B3261E" });
card(s, 8.84, 5.25, 3.9, 1.65, "Not flat", "Folds and curls: no single quadrilateral (homography) fits.", { fill: "FBEDE9", titleColor: "B3261E" });
s.addNotes("SPEAKER 4. Green is the manual outline, red is ours. Left: three near-perfect results. Right: the three worst. The causes: low contrast; ambiguous ground truth for long receipts (our scan is still usable); and paper that is not flat, which a homography cannot fix. Learned detectors and dewarping networks address these. Hand over to Speaker 5 for the demo.");

// ===== 13. demo =====
s = slide("TITLE_DARK", null, "Demo and conclusion");
s.addText("Live demo", { x: 0.8, y: 0.6, w: 8, h: 0.9, fontSize: 40, bold: true, color: "FFFFFF", fontFace: "Cambria", isTextBox: true, margin: 0 });
speaker(s, "Speaker 5", true);
const steps = ["Photo of a page taken now by the audience → scan", "Drag a corner in the GUI: the scan updates live", "Webcam: outline follows the page in real time", "Folder of photos → one multi-page PDF", "Light-desk photo: the failure case, fixed by hand"];
steps.forEach((t, i) => {
  s.addText(String(i + 1), { x: 0.8, y: 1.95 + i * 0.85, w: 0.5, h: 0.6, fontSize: 24, bold: true, color: "9FB7B5", isTextBox: true, margin: 0, valign: "middle" });
  s.addText(t, { x: 1.4, y: 1.95 + i * 0.85, w: 5.9, h: 0.6, fontSize: 18, color: "FFFFFF", isTextBox: true, margin: 0, valign: "middle" });
});
["python scripts/scan_gui.py photo.jpg", "python scripts/scan_gui.py --webcam", "python scripts/scan.py photos/ --pdf all.pdf", "python scripts/scan_gui.py data/samples/"].forEach((c, i) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.4, y: 2.0 + i * 1.05, w: 5.4, h: 0.75, rectRadius: 0.06, fill: { color: "1E5354" }, line: { color: "2D6B6B" } });
  s.addText(c, { x: 7.55, y: 2.0 + i * 1.05, w: 5.2, h: 0.75, fontSize: 12, fontFace: "Courier New", color: "FFFFFF", valign: "middle", isTextBox: true, margin: 0 });
});
s.addNotes("SPEAKER 5. Switch to the laptop. Before the session: install, run each command once, open a terminal in the repository folder, and record a short backup video. Live: (1) photograph a page held by someone in the audience, copy it to the laptop, run scan_gui.py on it; point out the red corners and the scan window. (2) Drag a corner; the scan updates. Press m to switch modes, s to save. (3) Webcam mode. (4) scan.py on a folder makes one PDF; open it. (5) The light-desk sample: detection fails, fix it by dragging corners. Explain why it fails. About 3 minutes.");

// ===== 14. conclusion =====
s = slide("SECTION_TINT", "Answers to our four questions", "Demo and conclusion"); speaker(s, "Speaker 5");
const ans = [`Classical OpenCV can do it: mean IoU ${f3(ours.mean_iou)}, ${pct(ours.success_90, 0)} near-perfect, ${Math.round(ours.ms)} ms per photo`,
  `The tutorial fails because text edges dominate (own outline on 5% of photos). Erasing text, colour cues and scoring fix it`,
  "Robust up to 40° tilt on dark, wood and cluttered backgrounds; light backgrounds remain the failure case",
  `Scanning raises OCR word recall from ${pct(o["raw photo"].word_recall, 0)} to ${pct(o["ours: gray"].word_recall, 0)} (grey mode)`];
ans.forEach((q, i) => {
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: 1.6 + i * 1.0, w: 0.6, h: 0.6, fill: { color: HEX.teal }, line: { color: HEX.teal } });
  s.addText(String(i + 1), { x: 0.8, y: 1.6 + i * 1.0, w: 0.6, h: 0.6, fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0 });
  text(s, ans[i], { x: 1.65, y: 1.6 + i * 1.0, w: 11.0, h: 0.6, fontSize: 18, valign: "middle", margin: 0 });
});
text(s, [{ text: "Next: ", options: { bold: true, color: HEX.orange } }, { text: "a gradient cue with local thresholds for light backgrounds · a small learned corner regressor with our candidates as fallback · dewarping for curled pages · stitching for long receipts" }],
  { x: 0.8, y: 5.75, w: 11.8, h: 1.0, fontSize: 16 });
s.addNotes("SPEAKER 5. Answer each question in one line. The main lesson: combine complementary cues and let a score decide, and measure on real photos. Future work follows directly from the failures. Then invite questions.");

// ===== 15. Q&A =====
s = slide("TITLE_DARK", null, "Demo and conclusion");
s.addText("Questions?", { placeholder: "title" });
s.addText("Code, data script, notebook and every result: github.com/[your-username]/document-scanner", { placeholder: "body" });
s.addNotes("ALL MEMBERS. Likely questions. Why IoU? It is the SmartDoc standard: overlap of the two outlines. Why not deep learning? We wanted a fast, inspectable CPU pipeline; it is future work. How were weights chosen? Grid search on 40 development photos only. What is a homography? A 3x3 projective map with 8 degrees of freedom; 4 corners determine it. Why Huber? Bounded influence of outliers such as shadows. Why does B&W read fewer words than grey? Thresholding removes faint thermal print. Why not the Kaggle data? No corner labels, so accuracy cannot be measured; the scanner still runs on it.");

(async () => {
  await pres.writeFile({ fileName: "docs/Project1_Presentation.pptx" });
  await applyTheme("docs/Project1_Presentation.pptx", THEME);
  console.log("written docs/Project1_Presentation.pptx");
})();
