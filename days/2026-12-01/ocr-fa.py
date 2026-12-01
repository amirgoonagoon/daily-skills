#!/usr/bin/env python3
"""Persian OCR — smart routing across three engines:
- Print / clean scans  -> Tesseract (preprocessed) + EasyOCR, fully local.
- Handwriting / cursive -> Gemini vision (gemini_ocr.py), because local
  engines score ~0% on Persian cursive (verified 2026-11-30 on Amir's notes,
  Gemini ~85-90%).

Default mode "auto": run EasyOCR first; if its output looks like garbage for
Persian (low share of Arabic-script characters), fall back to Gemini vision.
Usage: ocr_fa.py <image> [--engine auto|tesseract|easyocr|gemini|both]
Run with the media-tools venv python.
"""
import sys, subprocess, os, re
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GEMINI_PY = os.path.expanduser("~/workspace/telegram-gemini-bot/venv/bin/python")
GEMINI_SCRIPT = os.path.join(HERE, "gemini_ocr.py")

def preprocess(path: str) -> str:
    img = cv2.imread(path)
    if img is None:
        raise SystemExit(f"cannot read image: {path}")
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    if max(h, w) < 2000:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray = clahe.apply(gray)
    gray = cv2.fastNlMeansDenoising(gray, h=15)
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY, 41, 12)
    out = "/tmp/ocr_preprocessed.png"
    cv2.imwrite(out, bw)
    return out

def run_tesseract(path: str) -> str:
    pre = preprocess(path)
    r = subprocess.run(["tesseract", pre, "stdout", "-l", "fas+eng",
                        "--psm", "6"], capture_output=True, text=True)
    return r.stdout.strip()

_reader = None
def run_easyocr(path: str) -> str:
    global _reader
    import easyocr
    if _reader is None:
        _reader = easyocr.Reader(["fa", "en"], gpu=False, verbose=False)
    lines = _reader.readtext(path, detail=0, paragraph=True)
    return "\n".join(lines).strip()

_DICT = None
def load_dict():
    global _DICT
    if _DICT is None:
        _DICT = set()
        p = os.path.join(HERE, "fa_IR.dic")
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="ignore") as f:
                for line in f:
                    w = line.strip().split("/")[0]
                    if w:
                        _DICT.add(normalize(w))
    return _DICT

def normalize(w: str) -> str:
    w = w.replace("ي", "ی").replace("ك", "ک").replace("ة", "ه")
    w = re.sub(r"[ً-ٰٟ]", "", w)  # strip Arabic diacritics
    return w.strip()

def quality(text: str) -> float:
    """0..1 plausibility of OCR output as real Persian.
    Dictionary hit-rate over words, with a hard penalty for heavy diacritics
    (EasyOCR garbage is full of Arabic tanwin/harakat; real Persian has ~none).
    Note: script-share alone does NOT work — the garbage is Arabic-script too."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 10:
        return 0.0
    diac = sum(1 for c in text if "ً" <= c <= "ٟ" or c == "ٰ")
    if diac / max(len(letters), 1) > 0.04:
        return 0.0
    d = load_dict()
    words = [normalize(t) for t in re.split(r"[^؀-ۿa-zA-Z]+", text)]
    words = [w for w in words if len(w) >= 2 and any("؀" <= c <= "ۿ" for c in w)]
    if len(words) < 4:
        return 0.0
    hits = sum(1 for w in words if w in d)
    return hits / len(words)

def run_gemini(path: str) -> str:
    env = dict(os.environ)
    proxy = os.path.expanduser("~/workspace/telegram-gemini-bot/proxy.env")
    if os.path.exists(proxy):
        with open(proxy) as f:
            for line in f:
                line = line.strip()
                if line.startswith("export "):
                    line = line[7:]
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    r = subprocess.run([GEMINI_PY, GEMINI_SCRIPT, path],
                       capture_output=True, text=True, env=env)
    out = r.stdout
    # strip the ########## header line from gemini_ocr.py output
    lines = [l for l in out.splitlines() if not l.startswith("##########")]
    return "\n".join(lines).strip() or f"[gemini error] {r.stderr[-300:]}"

if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: ocr_fa.py <image> [--engine auto|tesseract|easyocr|gemini|both]")
    path = sys.argv[1]
    engine = "auto"
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]

    if engine == "gemini":
        print(run_gemini(path))
    elif engine == "tesseract":
        print(run_tesseract(path))
    elif engine == "easyocr":
        print(run_easyocr(path))
    elif engine == "both":
        print("=== Tesseract (preprocessed) ===")
        print(run_tesseract(path))
        print("=== EasyOCR (neural) ===")
        print(run_easyocr(path))
    else:  # auto
        text = run_easyocr(path)
        q = quality(text)
        if q >= 0.45:
            print(text)
            print(f"\n[engine: EasyOCR local | quality {q:.2f}]", file=sys.stderr)
        else:
            print(f"[auto: local output implausible (quality {q:.2f}) "
                  f"-> routing to Gemini vision]", file=sys.stderr)
            print(run_gemini(path))
            print("\n[engine: Gemini vision]", file=sys.stderr)
