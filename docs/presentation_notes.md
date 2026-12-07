# Project 1 - Presentation script and speaker notes

Target: 12-14 minutes + 5 minutes Q&A. Every member presents one part and must be able to answer questions on ANY part.

## Slide 1: Interactive Document Scanner and Perspective Corrector

SPEAKER 1. Introduce the team: one sentence each, name and the part you built. Then: 'We built a document scanner like CamScanner, using only classical OpenCV, and we measured how well it works on real phone photos.' About 30 seconds.

## Slide 2: Phone photos are not scans

SPEAKER 1. A phone photo differs from a scan in three ways: tilt, clutter and uneven light. A scanner app has to undo all three, quickly, and let the user correct it. That is our problem statement. About 1 minute.

## Slide 3: Four questions we answer

SPEAKER 1. These four questions structure the talk, and we answer them in order at the end. Question 2 has a clear answer: the tutorial code almost never works on real photos. Hand over to Speaker 2 after the next slide.

## Slide 4: What exists, and the gap we fill

SPEAKER 1. Each classical cue fails in different conditions, and deep models need data and GPUs. So we combine several classical cues and score them. Hand over: 'Speaker 2 will show the method.'

## Slide 5: System pipeline

SPEAKER 2. Left to right: resize to 600 pixels high and erase the text. Four cues each propose outlines. Every outline becomes a quadrilateral plus a refined copy. A score picks the best. Then the corners are ordered, the homography is computed and the page is warped and enhanced. In the GUI the user can drag corners before the warp.

## Slide 6: Why the tutorial fails, and how we fix it

SPEAKER 2. Image 2 is the tutorial's Canny map: almost every edge is text, and the receipt's edge is broken where it meets the wooden table. So the tutorial finds no 4-point contour. A morphological closing erases the text first. The low-saturation cue then separates the white paper from the wood. Orange outlines are candidates, red is the winner, and then it is warped and thresholded.

## Slide 7: Choosing the outline and flattening the page

SPEAKER 2. Four ideas to know for Q&A. The score's weights and the 0.25 frame credit were tuned only on 40 development photos. Huber loss is quadratic for small errors and linear for big ones, so a shadow cannot drag a side. A homography has 8 degrees of freedom, so 4 corner pairs determine it. For black-and-white we divide out the uneven light, then threshold. Hand over to Speaker 3.

## Slide 8: Data: real photos plus controlled tests

SPEAKER 3. The key point: we measure on REAL photos with corners marked by hand by other researchers. We never tuned anything on the 151 test photos. Synthetic photos let us change one factor at a time with exact corners. Metric: IoU, the overlap of our outline and the true outline, as in the ICDAR SmartDoc competition.

## Slide 9: Real photos: 59% near-perfect vs 15%

SPEAKER 3. The tutorial baseline found its own outline on only 5% of test photos, so its mean IoU, 0.602, is even below doing nothing (0.677). Ours reaches 0.865, and 59% of photos are near-perfect. The ablation shows that on these receipts the colour cues do most of the work. Erasing text makes even edges alone far better than the tutorial. All cues together matter more on cluttered scenes (next slide).

## Slide 10: Controlled tests: robust to tilt, not to light desks

SPEAKER 3. With exact corners: ours is about 0.98 on dark and wood, 0.92 on cluttered, and stays above 0.92 up to 40 degrees of tilt. The honest failure is the light-grey desk, and we will show it in the demo. Hand over to Speaker 4.

## Slide 11: Does scanning help OCR? Yes, grey mode most

SPEAKER 4. We ran Tesseract on the raw photo and on our scans and compared with the hand-typed text. Words found rise from 55.8% to 64.4%. Grey is best for OCR; black-and-white is best for people and archives. Honest note for Q&A: the B&W threshold we chose on development photos did not beat Otsu on the test photos; with 40 photos that difference is within noise, and we did not re-tune on test data.

## Slide 12: Where it still fails, and why

SPEAKER 4. Green is the manual outline, red is ours. Left: three near-perfect results. Right: the three worst. The causes: low contrast; ambiguous ground truth for long receipts (our scan is still usable); and paper that is not flat, which a homography cannot fix. Learned detectors and dewarping networks address these. Hand over to Speaker 5 for the demo.

## Slide 13: Live demo

SPEAKER 5. Switch to the laptop. Before the session: install, run each command once, open a terminal in the repository folder, and record a short backup video. Live: (1) photograph a page held by someone in the audience, copy it to the laptop, run scan_gui.py on it; point out the red corners and the scan window. (2) Drag a corner; the scan updates. Press m to switch modes, s to save. (3) Webcam mode. (4) scan.py on a folder makes one PDF; open it. (5) The light-desk sample: detection fails, fix it by dragging corners. Explain why it fails. About 3 minutes.

## Slide 14: Answers to our four questions

SPEAKER 5. Answer each question in one line. The main lesson: combine complementary cues and let a score decide, and measure on real photos. Future work follows directly from the failures. Then invite questions.

## Slide 15: Questions?

ALL MEMBERS. Likely questions. Why IoU? It is the SmartDoc standard: overlap of the two outlines. Why not deep learning? We wanted a fast, inspectable CPU pipeline; it is future work. How were weights chosen? Grid search on 40 development photos only. What is a homography? A 3x3 projective map with 8 degrees of freedom; 4 corners determine it. Why Huber? Bounded influence of outliers such as shadows. Why does B&W read fewer words than grey? Thresholding removes faint thermal print. Why not the Kaggle data? No corner labels, so accuracy cannot be measured; the scanner still runs on it.
