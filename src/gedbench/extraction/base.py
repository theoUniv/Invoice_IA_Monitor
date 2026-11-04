"""Interface commune des extracteurs.

Un extracteur reçoit une page lue (texte + mots positionnés) et renvoie, pour chacun des
neuf champs, une valeur (ou None) et une confiance dans [0, 1]. La confiance est ce que le
routage (L5) compare à un seuil : un extracteur à règles renvoie 1.0 quand il trouve.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

FIELDS = (
    "invoice_number",
    "issue_date",
    "supplier_siret",
    "supplier_vat",
    "supplier_name",
    "client_name",
    "total_ht",
    "total_tva",
    "total_ttc",
)


@dataclass
class Page:
    doc_id: str
    text: str
    words: list[list]  # [texte, confiance, x0, y0, x1, y1] en pixels
    width: int = 2480
    height: int = 3508

    @classmethod
    def from_row(cls, row) -> Page:
        words = json.loads(row["words"]) if isinstance(row["words"], str) else row["words"]
        dpi = int(row.get("dpi", 300))
        return cls(row["doc_id"], row["text"] or "", words or [], int(8.27 * dpi), int(11.69 * dpi))


@dataclass
class Extraction:
    values: dict[str, str | None] = field(default_factory=lambda: dict.fromkeys(FIELDS))
    confidence: dict[str, float] = field(default_factory=lambda: dict.fromkeys(FIELDS, 0.0))
    # Confiance du moteur de lecture sur les mots retenus : le modèle sait où est la valeur,
    # seul l'OCR sait s'il l'a bien lue
    ocr_confidence: dict[str, float] = field(default_factory=lambda: dict.fromkeys(FIELDS, 0.0))

    def set(self, f: str, value, conf: float = 1.0, ocr_conf: float = 0.0) -> None:
        if value is not None and str(value).strip():
            self.values[f] = str(value).strip()
            self.confidence[f] = float(conf)
            self.ocr_confidence[f] = float(ocr_conf)


class Extractor:
    name = "base"

    def fit(self, pages: list[Page], truths: list[dict]) -> Extractor:  # noqa: B027 - facultatif
        return self

    def extract(self, page: Page) -> Extraction:  # pragma: no cover - interface
        raise NotImplementedError
