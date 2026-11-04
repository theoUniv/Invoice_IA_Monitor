"""Chaîne d'extraction d'Invoicer, reprise à l'identique (référence du banc d'essai).

Sources (dépôt Invoicer, commit a32efb8, repérées avec CodeGraph) :
- `backend/ocr_service/ocr_processor.py::extract_entities`  — couche silver (spaCy `fr_core_news_sm` + regex)
- `backend/ocr_service/nlp_processor.py::refine_entities`    — couche gold ; c'est elle qui produit les
  valeurs finales enregistrées en base (elle remplace intégralement le résultat silver).

Seules adaptations : renommage des champs vers le schéma du banc d'essai, et suppression de
l'enrichissement par la base `companies` (requête `LIKE siret%`), qui n'est pas une extraction.
Les expressions régulières ne sont pas modifiées, y compris leurs défauts : elles ont été
écrites pour l'unique gabarit du générateur d'Invoicer, ce qui en fait une chaîne « à gabarit ».
"""

from __future__ import annotations

import re
from functools import lru_cache

from gedbench.extraction.base import Extraction, Extractor, Page


@lru_cache(maxsize=2)
def _spacy(model: str):
    try:
        import spacy

        return spacy.load(model)
    except (ImportError, OSError):
        return None


class InvoicerSilver(Extractor):
    """`ocr_processor.extract_entities` : regex génériques + premier ORG de spaCy pour le fournisseur."""

    name = "invoicer_silver"

    def extract(self, page: Page) -> Extraction:
        text, out = page.text, Extraction()
        nlp = _spacy("fr_core_news_sm")
        if nlp:
            for ent in nlp(text).ents:
                if ent.label_ == "ORG":
                    out.set("supplier_name", ent.text)
                    break
        m = re.search(r"Numéro de facture\s*[:=]\s*([A-Z0-9-]+)", text, re.IGNORECASE)
        if not m:
            m = re.search(r"(?:Facture|Invoice|N°)\s*(?:[:=]?)\s*([A-Z0-9-]+)", text, re.IGNORECASE)
        if m and m.group(1).lower() != "fournisseur":
            out.set("invoice_number", m.group(1))
        dates = re.findall(r"(\d{2}[/.-]\d{2}[/.-]\d{2,4})", text)
        if dates:
            out.set("issue_date", dates[0])
        m = re.search(r"(?:SIREN|SIRET)\s*(?:[:=]?)\s*(\d{9,14})", text, re.IGNORECASE)
        if m:
            out.set("supplier_siret", m.group(1))
        m = re.search(r"(?:TVA|VAT)\s*(?:[:=]?)\s*(FR\d{11})", text, re.IGNORECASE)
        if m:
            out.set("supplier_vat", m.group(1))
        m = re.search(r"(?:HT|Hors Taxe)\s*(?:[:=]?)\s*(\d+(?:[.,]\d{2})?)", text, re.IGNORECASE)
        if m:
            out.set("total_ht", m.group(1))
        m = re.search(r"(?:TVA|Taxe)\s*Total\s*(?:[:=]?)\s*(\d+(?:[.,]\d{2})?)", text, re.IGNORECASE)
        if m:
            out.set("total_tva", m.group(1))
        m = re.search(r"(?:TTC|TOTAL|NET)\s*(?:[:=]?)\s*(\d+(?:[.,]\d{2})?)", text, re.IGNORECASE)
        if m:
            out.set("total_ttc", m.group(1))
        return out


class InvoicerGold(Extractor):
    """`nlp_processor.refine_entities` : la chaîne effectivement en production dans Invoicer."""

    name = "invoicer"

    def extract(self, page: Page) -> Extraction:
        raw, out = page.text, Extraction()
        lines = [ln.strip() for ln in raw.split("\n") if ln.strip()]
        for line in lines:
            if re.search(r"Fournisseur\s*[:]", line, re.IGNORECASE):
                out.set("supplier_name", line.split(":", 1)[1])
            elif re.search(r"Client\s*[:]", line, re.IGNORECASE):
                out.set("client_name", line.split(":", 1)[1])
        m = re.search(r"Numéro de\s*(?:facture|devis)\s*[:=]\s*([A-Z0-9-]+)", raw, re.IGNORECASE)
        if m:
            out.set("invoice_number", m.group(1))
        m = re.search(r"Date d'émission\s*[:=]\s*(\d{4}-\d{2}-\d{2})", raw, re.IGNORECASE)
        if m:
            out.set("issue_date", m.group(1))
        m = re.search(r"SIRET\s*[:=]\s*(\d{9,14})", raw, re.IGNORECASE)
        if m:
            out.set("supplier_siret", m.group(1))
        m = re.search(r"TVA\s*[:=]\s*(FR\d{11})", raw, re.IGNORECASE)
        if m:
            out.set("supplier_vat", m.group(1))
        m = re.search(r"Total HT\s*[:;]?\s*(\d+(?:[.,]\d{2})?)", raw, re.IGNORECASE)
        if m:
            out.set("total_ht", m.group(1))
        m = re.search(r"TVA\s*\(\d+%\)\s*[:=]\s*(\d+(?:[.,]\d{2})?)", raw, re.IGNORECASE)
        if m:
            out.set("total_tva", m.group(1))
        m = re.search(r"Total TTC\s*[:=]\s*(\d+(?:[.,]\d{2})?)", raw, re.IGNORECASE)
        if m:
            out.set("total_ttc", m.group(1))
        return out
