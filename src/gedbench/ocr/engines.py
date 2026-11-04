"""Moteurs de lecture comparés (P2 §1.3.1 et §2.3.1).

- `pdftext`   : couche texte native du PDF, aucune reconnaissance (cas « nativement numérique »)
- `tesseract` : Tesseract 5, LSTM, langue `fra` — moteur d'Invoicer
- `doctr`     : docTR (Mindee), détection DBNet + reconnaissance CRNN/PARSeq, apprentissage profond
- `easyocr`   : EasyOCR (JaidedAI), détection CRAFT + reconnaissance CRNN

Les moteurs profonds sont importés paresseusement (extra `ocr-dl`).
"""

from __future__ import annotations

import os
from functools import cache, lru_cache
from pathlib import Path

import numpy as np

from gedbench.ocr.base import Engine, OcrResult, Word


class PdfTextEngine(Engine):
    """Lit directement la couche texte. Les boîtes sont converties de points PDF en pixels."""

    name = "pdftext"

    def read_pdf(self, pdf_path: str | Path, dpi: int) -> OcrResult:
        import pdfplumber

        scale = dpi / 72
        with pdfplumber.open(str(pdf_path)) as pdf:
            page = pdf.pages[0]
            words = [
                Word(w["text"], 1.0, w["x0"] * scale, w["top"] * scale, w["x1"] * scale, w["bottom"] * scale)
                for w in page.extract_words(keep_blank_chars=False, use_text_flow=False)
            ]
            return OcrResult(words, int(page.width * scale), int(page.height * scale))


class TesseractEngine(Engine):
    name = "tesseract"

    def __init__(self, lang: str = "fra", psm: int = 3):
        self.lang, self.psm = lang, psm
        os.environ.setdefault("OMP_THREAD_LIMIT", "1")  # le parallélisme est géré par Spark

    def read(self, img: np.ndarray) -> OcrResult:
        import pytesseract

        d = pytesseract.image_to_data(
            img, lang=self.lang, config=f"--psm {self.psm}", output_type=pytesseract.Output.DICT
        )
        words = [
            Word(t, max(float(c), 0) / 100, x, y, x + w, y + h)
            for t, c, x, y, w, h in zip(
                d["text"], d["conf"], d["left"], d["top"], d["width"], d["height"], strict=True
            )
            if t.strip()
        ]
        return OcrResult(words, img.shape[1], img.shape[0])


class DoctrEngine(Engine):
    name = "doctr"

    def read(self, img: np.ndarray) -> OcrResult:
        model = _doctr_model()
        rgb = np.stack([img] * 3, axis=-1) if img.ndim == 2 else img
        res = model([rgb])
        h, w = img.shape[:2]
        words = []
        for block in res.pages[0].blocks:
            for line in block.lines:
                for wd in line.words:
                    # Page non redressée : la géométrie est un polygone ; on garde sa boîte englobante
                    xs, ys = [float(p[0]) for p in wd.geometry], [float(p[1]) for p in wd.geometry]
                    words.append(
                        Word(
                            wd.value, float(wd.confidence), min(xs) * w, min(ys) * h, max(xs) * w, max(ys) * h
                        )
                    )
        return OcrResult(words, w, h)


class EasyOcrEngine(Engine):
    name = "easyocr"

    def read(self, img: np.ndarray) -> OcrResult:
        reader = _easyocr_reader()
        words = []
        for box, text, conf in reader.readtext(img, paragraph=False):
            xs, ys = [float(p[0]) for p in box], [float(p[1]) for p in box]
            # EasyOCR renvoie des segments de ligne ; on les découpe en mots à boîtes proportionnelles
            tokens = text.split()
            x0, x1 = min(xs), max(xs)
            total = sum(len(t) for t in tokens) + max(len(tokens) - 1, 0)
            cursor = 0
            for t in tokens:
                a = x0 + (x1 - x0) * cursor / max(total, 1)
                cursor += len(t)
                b = x0 + (x1 - x0) * cursor / max(total, 1)
                cursor += 1
                words.append(Word(t, float(conf), a, min(ys), b, max(ys)))
        return OcrResult(words, img.shape[1], img.shape[0])


def _limit_torch_threads() -> None:
    """Un fil par processus par défaut : c'est Spark qui parallélise (évite la sursouscription du CPU)."""
    import torch

    torch.set_num_threads(int(os.environ.get("GEDBENCH_TORCH_THREADS", "1")))


@lru_cache(maxsize=1)
def _doctr_model():
    from doctr.models import ocr_predictor

    _limit_torch_threads()

    return ocr_predictor(
        det_arch="db_resnet50", reco_arch="crnn_vgg16_bn", pretrained=True, assume_straight_pages=False
    )


@lru_cache(maxsize=1)
def _easyocr_reader():
    import easyocr

    _limit_torch_threads()

    return easyocr.Reader(["fr"], gpu=False, verbose=False)


ENGINES = {
    "pdftext": PdfTextEngine,
    "tesseract": TesseractEngine,
    "doctr": DoctrEngine,
    "easyocr": EasyOcrEngine,
}


@cache
def get_engine(name: str) -> Engine:
    return ENGINES[name]()
