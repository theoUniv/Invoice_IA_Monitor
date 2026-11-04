"""Règles explicites « généralistes » : expressions régulières, dictionnaires de libellés, contrôles.

C'est la famille 1 de la P2 §1.2.1 portée à son meilleur niveau raisonnable : les règles
connaissent le vocabulaire des libellés français courants (quatre jeux de libellés, pas les
positions) et les formats d'identifiants. Elles ne dépendent d'aucun gabarit, mais restent
aveugles à la géométrie : elles opèrent sur le texte linéarisé, ligne par ligne.
"""

from __future__ import annotations

import re

from gedbench.extraction.base import Extraction, Extractor, Page
from gedbench.validation.rules import luhn_valid

LEGAL = r"(?:SASU|SAS|SARL|SA|EURL|SCOP)"
NAME_RE = re.compile(rf"([A-ZÀ-ÖØ-Þ][\wÀ-ÿ&'’.\- ]{{1,60}}?\s{LEGAL})(?=\s|$)")
AMOUNT_RE = r"-?\d{1,3}(?:[  .]\d{3})*(?:[.,]\d{2})|-?\d+[.,]\d{2}"
AMOUNT = re.compile(rf"({AMOUNT_RE})(?:\s?(?:€|EUR))?")
DATE_RE = (
    r"\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}|\d{4}-\d{2}-\d{2}"
    r"|\d{1,2}(?:er)?\s+(?:janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre"
    r"|octobre|novembre|décembre|decembre)\s+\d{4}"
)

NUMBER_LABELS = r"N°\s*de\s*facture|Facture\s*n°|Référence|Numéro|N°\s*de\s*devis|Devis\s*n°"
DATE_LABELS = r"Date\s*d'émission|Date\s*de\s*facture|Émise\s*le|Date"
CLIENT_LABELS = r"Facturé\s*à|Adressé\s*à|Destinataire|Client"
TOTAL_LABELS = {
    "total_ht": r"Sous-total\s*HT|Total\s*HT|Montant\s*HT|Base\s*HT",
    "total_tva": r"Montant\s*TVA|Total\s*TVA|TVA\s*due|TVA(?!\s*intra)(?!\s*:?\s*FR)",
    "total_ttc": r"Total\s*TTC|TOTAL\s*TTC|Montant\s*TTC|Net\s*à\s*payer",
}


def _lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.replace(" ", " ").split("\n") if ln.strip()]


def find_siret(text: str) -> str | None:
    flat = text.replace(" ", " ")
    labelled = re.search(r"SIRET\s*:?\s*(\d{3}\s?\d{3}\s?\d{3}\s?\d{5})", flat, re.IGNORECASE)
    if labelled:
        return labelled.group(1)
    for m in re.finditer(r"\b(\d{3}\s?\d{3}\s?\d{3}\s?\d{5})\b", flat):
        if luhn_valid(m.group(1)):
            return m.group(1)
    return None


def find_vat(text: str) -> str | None:
    m = re.search(r"\b(FR\s?\d{2}\s?\d{3}\s?\d{3}\s?\d{3})\b", text.replace(" ", " "))
    return m.group(1) if m else None


def find_totals(lines: list[str]) -> dict[str, str]:
    found: dict[str, str] = {}
    for i, line in enumerate(lines):
        if re.search(r"Désignation|Qté|PU\s*HT", line):
            continue  # en-tête du tableau des lignes : ses libellés ne sont pas des totaux
        hits = []
        for f, lab in TOTAL_LABELS.items():
            for m in re.finditer(rf"(?:{lab})\s*:?", line, re.IGNORECASE):
                hits.append((m.start(), m.end(), f))
        if not hits:
            continue
        hits.sort()
        # Supprime les correspondances emboîtées (« TVA » dans « Total TVA »)
        kept = [h for h in hits if not any(o != h and o[0] <= h[0] and h[1] <= o[1] for o in hits)]
        amounts_same_line = [m for m in AMOUNT.finditer(line) if m.start() >= kept[0][1]]
        if len(kept) >= 2 and not amounts_same_line and i + 1 < len(lines):
            # Totaux en colonnes : libellés sur une ligne, montants sur la suivante, dans le même ordre
            below = list(AMOUNT.finditer(lines[i + 1]))
            if len(below) == len(kept):
                for (_, _, f), m in zip(kept, below, strict=True):
                    found[f] = m.group(0)
            continue
        for k, (_, end, f) in enumerate(kept):
            stop = kept[k + 1][0] if k + 1 < len(kept) else len(line)
            m = AMOUNT.search(line, end, stop)
            if m:
                found[f] = m.group(0)
    return found  # en cas de doublon, la dernière occurrence (bas de page) l'emporte


def find_supplier_name(lines: list[str]) -> str | None:
    for line in lines[:8]:
        cleaned = re.sub(r"\b(?:FACTURE|DEVIS)\b", " ", line).strip()
        m = NAME_RE.search(cleaned)
        if m:
            return m.group(1).strip()
    return None


def find_client_name(lines: list[str]) -> str | None:
    for i, line in enumerate(lines):
        if re.search(rf"(?:{CLIENT_LABELS})\b", line) and i + 1 < len(lines):
            for cand in lines[i + 1 : i + 3]:
                m = NAME_RE.search(cand)
                if m:
                    return m.group(1).strip()
    return None


class RulesExtractor(Extractor):
    name = "rules"

    def extract(self, page: Page) -> Extraction:
        out, text = Extraction(), page.text
        lines = _lines(text)
        m = re.search(rf"(?:{NUMBER_LABELS})\s*:?\s*([A-Z]*-?\d[A-Z0-9/\-]{{3,}})", text, re.IGNORECASE)
        if m:
            out.set("invoice_number", m.group(1))
        m = re.search(rf"(?:{DATE_LABELS})\s*:?\s*({DATE_RE})", text, re.IGNORECASE) or re.search(
            rf"\bdu\s+({DATE_RE})", text, re.IGNORECASE
        )
        if m:
            out.set("issue_date", m.group(1))
        out.set("supplier_siret", find_siret(text))
        out.set("supplier_vat", find_vat(text))
        out.set("supplier_name", find_supplier_name(lines))
        out.set("client_name", find_client_name(lines))
        for f, v in find_totals(lines).items():
            out.set(f, v)
        return out
