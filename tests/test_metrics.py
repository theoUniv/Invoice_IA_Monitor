import numpy as np

from gedbench.evaluation.metrics import (
    FieldCounts,
    bootstrap_ci,
    cer,
    document_accuracy,
    expected_calibration_error,
    predicted_document_accuracy,
    wer,
)
from gedbench.evaluation.normalize import normalize, parse_amount, parse_date


def test_cer_wer():
    assert cer("facture", "facture") == 0
    assert cer("facturc", "facture") == 1 / 7
    assert wer("total ttc", "total TTC") == 0.5


def test_field_counts_wrong_value_is_fp_and_fn():
    c = FieldCounts()
    c.add("A", "A")
    c.add("B", "A")
    c.add(None, "A")
    assert (c.tp, c.fp, c.fn) == (1, 1, 2)
    assert c.precision == 0.5
    assert c.recall == 1 / 3


def test_document_accuracy_vs_power_law():
    rng = np.random.default_rng(0)
    correct = rng.random((20000, 9)) < 0.95
    assert abs(document_accuracy(correct) - 0.95**9) < 0.02
    assert abs(predicted_document_accuracy(correct) - 0.95**9) < 0.01


def test_amount_parsing():
    assert parse_amount("1 234,56 €") == 123456
    assert parse_amount("1.234,56") == 123456
    assert parse_amount("1,234.56") == 123456
    assert parse_amount("1234.5") == 123450
    assert parse_amount("12.000") == 1200000
    assert parse_amount("abc") is None


def test_date_parsing():
    assert parse_date("03/11/2026") == "2026-11-03"
    assert parse_date("3 novembre 2026") == "2026-11-03"
    assert parse_date("1er mars 2025") == "2025-03-01"
    assert parse_date("2026-11-03") == "2026-11-03"
    assert parse_date("31/02/2026") is None


def test_normalize_names_and_ids():
    assert normalize("supplier_name", "Société Générale  SA") == normalize(
        "supplier_name", "societe generale sa"
    )
    assert normalize("supplier_siret", "404 833 048 00010") == "40483304800010"
    assert normalize("total_ttc", "") is None


def test_ece_perfect_calibration():
    ece, _ = expected_calibration_error([1.0, 1.0, 0.0], [True, True, False])
    assert ece == 0


def test_bootstrap_contains_point():
    values = np.array([1, 0, 1, 1, 0, 1, 1, 1])
    point, lo, hi = bootstrap_ci(values, np.mean, n_resamples=200)
    assert lo <= point <= hi


def test_cer_bag_of_words_ignores_order():
    from gedbench.evaluation.metrics import cer_bag_of_words

    assert cer_bag_of_words("total ttc facture", "facture total ttc") == 0
    assert cer_bag_of_words("totai ttc", "total ttc") > 0
