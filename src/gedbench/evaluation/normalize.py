"""Normalisation des valeurs de champs avant comparaison à la vérité terrain.

Deux modes coexistent : `strict` (comparaison brute après suppression des espaces de bord)
et `normalized` (formats canoniques). Les rapports donnent les deux, pour que le mémoire
puisse distinguer une erreur de lecture d'une simple différence de format.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime

AMOUNT_FIELDS = {"total_ht", "total_tva", "total_ttc"}
ID_FIELDS = {"invoice_number", "supplier_siret", "supplier_vat"}
NAME_FIELDS = {"supplier_name", "client_name"}
DATE_FIELDS = {"issue_date"}

_MONTHS = {
    "janvier": 1,
    "février": 2,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "août": 8,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "décembre": 12,
    "decembre": 12,
}


def parse_amount(value: str | float | int | None) -> int | None:
    """Montant en centimes. Gère « 1 234,56 », « 1.234,56 », « 1234.56 », « 1 234,56 € »."""
    if value is None:
        return None
    if isinstance(value, int | float):
        return round(float(value) * 100)
    s = re.sub(r"[^\d,.\-]", "", str(value).replace(" ", "").replace("\xa0", ""))
    if not re.search(r"\d", s):
        return None
    if "," in s and "." in s:
        # Le dernier séparateur rencontré est le séparateur décimal
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        s = f"{head.replace(',', '')}.{tail}" if len(tail) in (1, 2) else s.replace(",", "")
    elif s.count(".") > 1 or (s.count(".") == 1 and len(s.rpartition(".")[2]) == 3):
        s = s.replace(".", "")
    try:
        return round(float(s) * 100)
    except ValueError:
        return None


def parse_date(value: str | date | None) -> str | None:
    """Date au format ISO AAAA-MM-JJ. Accepte JJ/MM/AAAA, JJ-MM-AA, AAAA-MM-JJ, « 3 novembre 2026 »."""
    if value is None:
        return None
    if isinstance(value, date):
        return value.isoformat()
    s = str(value).strip().lower()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%y", "%d.%m.%y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    m = re.fullmatch(r"(\d{1,2})(?:er)?\s+([a-zéû]+)\s+(\d{4})", s)
    if m and m.group(2) in _MONTHS:
        try:
            return date(int(m.group(3)), _MONTHS[m.group(2)], int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def normalize_name(value: str | None) -> str | None:
    if value is None:
        return None
    s = unicodedata.normalize("NFKD", str(value))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^\w]+", " ", s).strip()
    return s or None


def normalize_id(value: str | None) -> str | None:
    if value is None:
        return None
    s = re.sub(r"[\s.\-]", "", str(value)).upper()
    return s or None


def normalize(field: str, value) -> str | int | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if field in AMOUNT_FIELDS:
        return parse_amount(value)
    if field in DATE_FIELDS:
        return parse_date(value)
    if field in ID_FIELDS:
        return normalize_id(value)
    if field in NAME_FIELDS:
        return normalize_name(value)
    return str(value).strip()


def strict(value) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    return s or None
