"""Contrôles déterministes, hérités de la LAD (P2 §1.1) : identifiants et cohérence arithmétique.

Ces règles ne surestiment jamais leur confiance (P2 §2.4) : elles servent à la fois au
générateur de corpus (produire des identifiants valides ou volontairement faux) et au
routage hybride (L5).
"""

from __future__ import annotations

import re

_DIGITS = re.compile(r"\D")


def luhn_valid(number: str) -> bool:
    """Clé de Luhn, utilisée par le SIREN (9 chiffres) et le SIRET (14 chiffres)."""
    digits = _DIGITS.sub("", number)
    if not digits:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def luhn_complete(prefix: str) -> str:
    """Ajoute le chiffre de contrôle qui rend `prefix` valide au sens de Luhn."""
    for check in range(10):
        candidate = f"{prefix}{check}"
        if luhn_valid(candidate):
            return candidate
    raise AssertionError("unreachable")


def siret_valid(siret: str) -> bool:
    digits = _DIGITS.sub("", siret)
    if len(digits) != 14:
        return False
    # Exception officielle : La Poste (SIREN 356000000) suit une règle de somme modulo 5.
    if digits.startswith("356000000"):
        return sum(int(c) for c in digits) % 5 == 0
    return luhn_valid(digits[:9]) and luhn_valid(digits)


def vat_key(siren: str) -> str:
    """Clé du numéro de TVA intracommunautaire français : (12 + 3 × (SIREN mod 97)) mod 97."""
    return f"{(12 + 3 * (int(siren) % 97)) % 97:02d}"


def vat_from_siren(siren: str) -> str:
    return f"FR{vat_key(siren)}{siren}"


def vat_valid(vat: str, siren: str | None = None) -> bool:
    """Valide un n° de TVA FR ; si `siren` est fourni, vérifie aussi la cohérence avec le SIRET."""
    v = re.sub(r"\s", "", vat).upper()
    m = re.fullmatch(r"FR(\d{2})(\d{9})", v)
    if not m or m.group(1) != vat_key(m.group(2)):
        return False
    return siren is None or m.group(2) == _DIGITS.sub("", siren)[:9]


def repair_invoice_number(value: str | None) -> str | None:
    """Corrige les confusions de lecture typiques d'un numéro : filet de tableau collé, O/0, I/1.

    C'est l'équivalent des référentiels de la LAD (P2 §1.1) : on connaît la forme attendue
    (préfixe alphabétique puis partie numérique), donc on corrige sans modèle.
    """
    if not value:
        return value
    v = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$", "", value)
    m = re.fullmatch(r"([A-Z]*?-?)([O0-9Il/\-]+)", v)
    if not m:
        return v
    return m.group(1) + m.group(2).replace("O", "0").replace("I", "1").replace("l", "1")


def amounts_consistent(
    total_ht: float | None, total_tva: float | None, total_ttc: float | None, tolerance: float = 0.01
) -> bool:
    """Contrôle arithmétique HT + TVA = TTC (tolérance d'un centime)."""
    if None in (total_ht, total_tva, total_ttc):
        return False
    return abs(total_ht + total_tva - total_ttc) <= tolerance + 1e-9
