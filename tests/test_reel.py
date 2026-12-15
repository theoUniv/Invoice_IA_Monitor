"""Étiquetage faible des factures réelles, sur une page inventée."""

from pathlib import Path

import pytest

if not (Path(__file__).parents[1] / "scripts" / "vraies_factures.py").exists():
    pytest.skip("script de l'essai réel absent", allow_module_level=True)

from gedbench.extraction.base import Page
from gedbench.extraction.token_clf import order_words
from gedbench.reel.finetune import IGNORE, etiqueter


def _page():
    mots = [
        ("Facture", 0, 0), ("n°", 60, 0), ("F-12", 80, 0),
        ("1", 200, 60), ("200,00", 208, 60),
        ("Total", 0, 100), ("HT", 35, 100), ("1", 200, 100), ("200,00", 208, 100),
        ("TVA", 0, 120), ("0,00", 208, 120),
        ("Total", 0, 140), ("TTC", 35, 140), ("1200,00€", 200, 140),
    ]  # fmt: skip
    return Page(
        "x", "", order_words([[t, 1.0, x, y, x + 5 * len(t), y + 10] for t, x, y in mots]), 1000, 1400
    )


def test_occurrence_designee_par_le_libelle():
    page = _page()
    verite = {
        "invoice_number": "F12",
        "issue_date": "2025-01-01",
        "total_ht": 120000,
        "total_tva": 0,
        "total_ttc": 120000,
    }
    labels, trouve = etiqueter([page], verite)
    par_champ = {
        c: [w[0] for w, x in zip(page.words, labels[0], strict=True) if x.endswith(c)] for c in verite
    }
    assert par_champ["total_ht"] == ["1", "200,00"]
    assert par_champ["total_ttc"] == ["1200,00€"]
    assert par_champ["total_tva"] == ["0,00"]
    assert par_champ["invoice_number"] == ["F-12"]
    assert not trouve["issue_date"]
    # La même valeur dans une ligne d'article n'est ni cible ni contre-exemple
    assert labels[0].count(IGNORE) == 2
