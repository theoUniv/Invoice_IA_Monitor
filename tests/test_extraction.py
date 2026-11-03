import json

import pandas as pd
import pytest

from gedbench.config import load_config
from gedbench.corpus.build import build_corpus
from gedbench.evaluation.normalize import normalize
from gedbench.evaluation.routing import deterministic_checks
from gedbench.extraction.base import FIELDS, Page
from gedbench.extraction.invoicer import InvoicerGold
from gedbench.extraction.lad import LadTemplateExtractor
from gedbench.extraction.rules import RulesExtractor, find_totals
from gedbench.extraction.token_clf import bio_labels, order_words, windows
from gedbench.ocr.engines import PdfTextEngine


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    cfg = load_config()
    root = tmp_path_factory.mktemp("bronze")
    cfg.raw["paths"]["bronze"] = str(root)
    cfg.raw["corpus"]["n_suppliers"] = 12
    build_corpus(cfg, n_documents=48)
    gt = pd.read_parquet(root / "ground_truth.parquet")
    eng = PdfTextEngine()
    pages = {}
    for d in gt.doc_id:
        r = eng.read_pdf(root / "pdf" / f"{d}.pdf", 300)
        pages[d] = Page(d, r.text, [[w.text, w.conf, w.x0, w.y0, w.x1, w.y1] for w in r.words])
    ref = pd.read_parquet(root / "referential_suppliers.parquet").to_dict("records")
    return gt, pages, ref


def _accuracy(ext, gt, pages):
    ok = total = 0
    for row in gt.itertuples():
        values = ext.extract(pages[row.doc_id]).values
        for f in FIELDS:
            ok += normalize(f, values[f]) == normalize(f, getattr(row, f))
            total += 1
    return ok / total


def test_rules_on_native_pdf(corpus):
    gt, pages, _ = corpus
    assert _accuracy(RulesExtractor(), gt, pages) > 0.95


def test_lad_known_vs_unknown_supplier(corpus):
    gt, pages, ref = corpus
    train, test = gt.iloc[:36], gt.iloc[36:]
    lad = LadTemplateExtractor(ref).fit([pages[d] for d in train.doc_id], train.to_dict("records"))
    known = test[test.supplier_id.isin(train.supplier_id)]
    assert _accuracy(lad, known, pages) > 0.8
    # Émetteur non paramétré : aucune valeur produite (premier verrou de la LAD)
    lad_empty = LadTemplateExtractor(ref).fit([], [])
    assert all(v is None for v in lad_empty.extract(pages[test.doc_id.iloc[0]]).values.values())


def test_invoicer_is_template_bound(corpus):
    gt, pages, _ = corpus
    assert _accuracy(InvoicerGold(), gt, pages) < 0.3


def test_totals_in_columns():
    lines = ["Base HT Total TVA Montant TTC", "100,00 € 20,00 € 120,00 €"]
    assert find_totals(lines) == {"total_ht": "100,00 €", "total_tva": "20,00 €", "total_ttc": "120,00 €"}


def test_bio_labels_cover_fields(corpus):
    gt, pages, _ = corpus
    row = gt.iloc[0]
    page = pages[row.doc_id]
    page.words = order_words(page.words)
    labels = bio_labels(page, json.loads(row.printed), json.loads(row.boxes))
    assert {lab[2:] for lab in labels if lab != "O"} == set(FIELDS)


def test_windows_cover_all_words():
    ws = windows(1000, [2] * 1000, max_tokens=500, overlap=40)
    covered = {i for w in ws for i in w.word_ids}
    assert covered == set(range(1000))


def test_deterministic_checks_flag_bad_total():
    good = {
        "invoice_number": "F1",
        "issue_date": "03/11/2026",
        "supplier_siret": "40483304800010",
        "supplier_vat": "FR83404833048",
        "supplier_name": "X SAS",
        "client_name": "Y SA",
        "total_ht": "100,00",
        "total_tva": "20,00",
        "total_ttc": "120,00",
    }
    checks = deterministic_checks(good)
    assert checks["ht_plus_tva_egal_ttc"] and checks["tva_cle_et_siren"] and checks["date_valide"]
    assert not deterministic_checks(good | {"total_ttc": "121,00"})["ht_plus_tva_egal_ttc"]
