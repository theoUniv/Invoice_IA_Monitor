"""FATURA (Limam, Dhiaf et Kessentini, 2023 ; CC BY 4.0) : un jeu de factures externe au projet.

10 000 factures en anglais, 50 gabarits de 200 exemplaires, images de 595 × 841 pixels (A4 à 72 dpi)
et annotations par zone (boîte + texte imprimé, libellé compris). On en retient un quart, 50
exemplaires par gabarit tirés au hasard, et sept des neuf champs d'Invoicer : FATURA ne porte ni
SIRET ni numéro de TVA.

La valeur de vérité est extraite du texte annoté de la zone (« TOTAL : 382.78 USD » → 382.78) ;
un champ absent du gabarit a pour vérité « absent », et l'extracteur doit alors ne rien renvoyer.
Les boîtes FATURA sont en points PDF, origine en bas à gauche : on les convertit en pixels image.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from gedbench.evaluation.normalize import normalize
from gedbench.logs import get_logger

log = get_logger(__name__)

ROOT = Path("data/external/fatura/invoices_dataset_final")
OUT = Path("data/fatura")
WIDTH, HEIGHT = 595, 841
UPSCALE = 3  # Tesseract lit mal à 72 dpi : on agrandit ×3 (≈ 216 dpi) avant lecture
N_TEMPLATES, PER_TEMPLATE = 50, 50

FIELDS = (
    "invoice_number",
    "issue_date",
    "supplier_name",
    "client_name",
    "total_ht",
    "total_tva",
    "total_ttc",
)
# Zone FATURA → champ Invoicer (premier présent)
SOURCE = {
    "invoice_number": ["NUMBER"],
    "issue_date": ["DATE"],
    "supplier_name": ["SELLER_NAME"],
    "client_name": ["BUYER"],
    "total_ht": ["SUB_TOTAL"],
    "total_tva": ["TAX", "GST"],
    "total_ttc": ["TOTAL"],
}
_AMOUNT = re.compile(r"\d[\d,]*\.\d{2}")
_DATE = re.compile(r"\d{1,2}-[A-Za-z]{3}-\d{4}")


def _zone(ann: dict, key: str):
    for k, v in ann.items():
        if re.sub(r"\(.*", "", k) == key and isinstance(v, dict) and v.get("text"):
            return v
    return None


def parse_value(field: str, text: str) -> str | None:
    first = text.split("\n")[0].strip()
    if field in ("total_ht", "total_tva", "total_ttc"):
        found = _AMOUNT.findall(first)
        return found[-1] if found else None
    if field == "issue_date":
        m = _DATE.search(first)
        return m.group() if m else None
    if field == "invoice_number":
        return first.split()[-1] if first.split() else None
    if field == "client_name":
        return first.split(":", 1)[1].strip() if ":" in first else first
    return first


def to_pixels(bbox) -> list[float]:
    (xa, ya), (xb, yb) = bbox
    return [min(xa, xb), HEIGHT - max(ya, yb), max(xa, xb), HEIGHT - min(ya, yb)]


def parse_date_en(value) -> str | None:
    if value is None:
        return None
    m = _DATE.search(str(value))
    if not m:
        return None
    try:
        return datetime.strptime(m.group(), "%d-%b-%Y").date().isoformat()
    except ValueError:
        return None


def norm(field: str, value):
    """Normalisation commune (montants en centimes, noms sans casse ni ponctuation), dates anglaises."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if field == "issue_date":
        return parse_date_en(value)
    return normalize(field, value)


def build_manifest(seed: int) -> pd.DataFrame:
    """Tire 50 exemplaires par gabarit et écrit la vérité terrain (valeur + boîte en pixels)."""
    rng = np.random.default_rng(seed)
    strat1 = {}
    for part in ("train", "dev", "test"):
        for name in pd.read_csv(ROOT / f"strat1_{part}.csv")["img_path"]:
            strat1[Path(name).stem] = part
    rows = []
    for t in range(1, N_TEMPLATES + 1):
        for i in sorted(rng.choice(200, size=PER_TEMPLATE, replace=False)):
            doc = f"Template{t}_Instance{i}"
            ann = json.loads((ROOT / "Annotations" / "Original_Format" / f"{doc}.json").read_text())
            values, boxes = {}, {}
            for f in FIELDS:
                zone = next((z for k in SOURCE[f] if (z := _zone(ann, k))), None)
                values[f] = parse_value(f, zone["text"]) if zone else None
                boxes[f] = to_pixels(zone["bbox"]) if zone and zone.get("bbox") else None
            rows.append(
                {
                    "doc_id": doc,
                    "template": t,
                    "strat1": strat1.get(doc),
                    "values": json.dumps(values),
                    "boxes": json.dumps(boxes),
                }
            )
    df = pd.DataFrame(rows)
    (OUT / "bronze").mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "bronze" / "manifest.parquet", index=False)
    log.info("fatura.manifest", docs=len(df), templates=df.template.nunique())
    return df


def ocr_all(manifest: pd.DataFrame) -> None:
    """Tesseract (eng) gabarit par gabarit ; chaque gabarit lu est écrit sur disque (point de reprise)."""
    import time

    from PIL import Image

    from gedbench.ocr.engines import TesseractEngine

    eng = TesseractEngine("eng")
    out_dir = OUT / "silver" / "ocr"
    out_dir.mkdir(parents=True, exist_ok=True)
    for t, g in manifest.groupby("template"):
        path = out_dir / f"template={t:02d}.parquet"
        if path.exists():
            continue
        rows, t0 = [], time.perf_counter()
        for doc in g.doc_id:
            im = Image.open(ROOT / "images" / f"{doc}.jpg").convert("L")
            im = im.resize((im.width * UPSCALE, im.height * UPSCALE), Image.LANCZOS)
            t1 = time.perf_counter()
            r = eng.read(np.array(im))
            words = [
                [w.text, round(w.conf, 3)] + [round(v / UPSCALE, 1) for v in (w.x0, w.y0, w.x1, w.y1)]
                for w in r.words
            ]
            rows.append(
                {
                    "doc_id": doc,
                    "words": json.dumps(words, ensure_ascii=False),
                    "seconds": time.perf_counter() - t1,
                }
            )
        tmp = path.with_suffix(".tmp")
        pd.DataFrame(rows).to_parquet(tmp, index=False)
        tmp.rename(path)
        log.info("fatura.ocr", template=t, docs=len(rows), seconds=round(time.perf_counter() - t0, 1))


def load_ocr() -> pd.DataFrame:
    return pd.read_parquet(OUT / "silver" / "ocr")
