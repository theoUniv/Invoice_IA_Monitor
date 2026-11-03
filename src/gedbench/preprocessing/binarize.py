"""Binarisation (P2 §1.5.2) : seuil global fixe, Otsu (1979), Sauvola et Pietikäinen (2000).

`fixed150` reproduit exactement le prétraitement d'Invoicer
(`cv2.threshold(img, 150, 255, cv2.THRESH_BINARY)` dans `backend/ocr_service/ocr_pipeline.py`).
"""

from __future__ import annotations

import cv2
import numpy as np
from skimage.filters import threshold_sauvola

METHODS = ("none", "fixed150", "otsu", "sauvola")


def binarize(
    img: np.ndarray, method: str, *, sauvola_window: int = 31, sauvola_k: float = 0.2, dpi: int = 300
) -> np.ndarray:
    if method == "none":
        return img
    if method == "fixed150":
        return cv2.threshold(img, 150, 255, cv2.THRESH_BINARY)[1]
    if method == "otsu":
        return cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    if method == "sauvola":
        # Fenêtre proportionnelle à la résolution, impaire, pour couvrir ~2 hauteurs de caractère
        window = max(15, int(sauvola_window * dpi / 300)) | 1
        t = threshold_sauvola(img, window_size=window, k=sauvola_k)
        return ((img > t) * 255).astype(np.uint8)
    raise ValueError(f"méthode de binarisation inconnue : {method}")
