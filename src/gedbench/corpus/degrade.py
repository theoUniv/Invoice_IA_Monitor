"""Rastérisation et dégradation contrôlée des documents (simulation de numérisation).

Les dégradations ne sont pas stockées : elles sont recalculées à la volée, de façon
déterministe (graine dérivée de l'identifiant du document et du profil). La couche bronze
reste ainsi la seule source de vérité, et le corpus dégradé ne coûte aucun disque.
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import cv2
import numpy as np
import pypdfium2 as pdfium
from PIL import Image


def profile_seed(doc_id: str, profile: str, base_seed: int) -> int:
    digest = hashlib.sha256(f"{base_seed}:{doc_id}:{profile}".encode()).digest()
    return int.from_bytes(digest[:4], "little")


def rasterize(pdf_path: str | Path, dpi: int) -> np.ndarray:
    """Première page du PDF en niveaux de gris (uint8) à la résolution demandée."""
    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        page = pdf[0]
        img = page.render(scale=dpi / 72, grayscale=True).to_numpy()
    finally:
        pdf.close()
    if img.ndim == 3:
        img = img[..., 0]
    return np.ascontiguousarray(img)


def degrade(img: np.ndarray, params: dict, seed: int) -> np.ndarray:
    """Applique rotation, flou, éclairage non uniforme, bruit et compression JPEG."""
    rng = np.random.default_rng(seed)
    out = img.astype(np.float32)
    h, w = out.shape
    if params.get("rotate_deg"):
        angle = rng.uniform(-params["rotate_deg"], params["rotate_deg"])
        m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        out = cv2.warpAffine(out, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)
    if params.get("blur"):
        sigma = params["blur"] * params.get("dpi", 300) / 300
        out = cv2.GaussianBlur(out, (0, 0), sigmaX=sigma)
    if params.get("illumination"):
        # Gradient d'éclairage (document photographié) : la cible de Sauvola (P2 §1.5.2)
        strength = params["illumination"]
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        yy, xx = np.mgrid[0:h, 0:w]
        dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / np.hypot(w, h)
        shade = 1 - strength * np.clip(dist * 1.6, 0, 1)
        out = out * shade
    if params.get("noise_std"):
        out = out + rng.normal(0, params["noise_std"], out.shape)
    out = np.clip(out, 0, 255).astype(np.uint8)
    if params.get("jpeg_quality"):
        buf = io.BytesIO()
        Image.fromarray(out).save(buf, format="JPEG", quality=int(params["jpeg_quality"]))
        out = np.array(Image.open(io.BytesIO(buf.getvalue())).convert("L"))
    return out


def load_page(pdf_path: str | Path, doc_id: str, profile: str, params: dict, base_seed: int) -> np.ndarray:
    img = rasterize(pdf_path, int(params.get("dpi", 300)))
    return degrade(img, params, profile_seed(doc_id, profile, base_seed))
