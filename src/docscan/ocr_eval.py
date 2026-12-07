"""
OCR-based evaluation: does scanning make the receipt more readable?

Tesseract 5 (LSTM) reads the raw photo and the scanned page; the output is
compared with the manual transcription.

    CER          = Levenshtein(pred, truth) / len(truth)      (case-insensitive,
                   whitespace collapsed; can exceed 1 when OCR invents text)
    word recall  = share of the transcription's words (3+ letters/digits) that
                   appear in the OCR output (order-free, so robust to layout)
"""
import re
from collections import Counter

import pytesseract


def ocr(img, psm=4):
    """PSM 4 = a single column of variable-size text, which suits receipts."""
    return pytesseract.image_to_string(img, config=f"--oem 3 --psm {psm}")


def normalise(t):
    return re.sub(r"\s+", " ", t).strip().upper()


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def cer(pred, truth):
    p, t = normalise(pred), normalise(truth)
    return levenshtein(p, t) / max(len(t), 1)


def words(t):
    return re.findall(r"[A-Z0-9][A-Z0-9.,$:/-]*[A-Z0-9]|[A-Z0-9]{3,}", normalise(t))


def word_recall(pred, truth):
    """Multiset recall of transcription words (3+ characters) found in the OCR output."""
    tw = Counter(w for w in words(truth) if len(w) >= 3)
    pw = Counter(words(pred))
    total = sum(tw.values())
    if total == 0:
        return None
    return sum(min(c, pw[w]) for w, c in tw.items()) / total
