import json

import pandas as pd
import pdfplumber
import pytest

from gedbench.config import load_config
from gedbench.corpus.build import build_corpus
from gedbench.corpus.templates import build_templates
from gedbench.evaluation.normalize import normalize


@pytest.fixture(scope="module")
def small_corpus(tmp_path_factory):
    cfg = load_config()
    root = tmp_path_factory.mktemp("bronze")
    cfg.raw["paths"]["bronze"] = str(root)
    cfg.raw["corpus"]["n_suppliers"] = 24
    build_corpus(cfg, n_documents=24)
    return cfg, root


def test_templates_are_distinct():
    tpls = build_templates(12)
    signatures = {tuple(sorted(t.as_dict().items() - {("template_id", t.template_id)})) for t in tpls}
    assert len(signatures) == 12


def test_corpus_outputs(small_corpus):
    _, root = small_corpus
    manifest = pd.read_parquet(root / "manifest.parquet")
    gt = pd.read_parquet(root / "ground_truth.parquet")
    assert len(manifest) == len(gt) == 24
    assert set(manifest["split_template"]) <= {"train", "test"}
    assert manifest["sha256"].str.len().eq(64).all()


def test_printed_values_are_in_pdf_text_layer(small_corpus):
    cfg, root = small_corpus
    gt = pd.read_parquet(root / "ground_truth.parquet")
    for row in gt.itertuples():
        with pdfplumber.open(root / "pdf" / f"{row.doc_id}.pdf") as pdf:
            text = pdf.pages[0].extract_text()
        printed = json.loads(row.printed)
        for field in cfg["fields"]:
            assert printed[field] in text.replace(" ", " ").replace(" ", " ") or printed[field].replace(
                " ", " "
            ) in text.replace(" ", " "), (row.doc_id, field, printed[field])
            # La valeur imprimée se normalise vers la valeur canonique
            assert normalize(field, printed[field]) == normalize(field, getattr(row, field)), (
                row.doc_id,
                field,
            )


def test_corpus_is_deterministic(small_corpus, tmp_path):
    cfg, root = small_corpus
    cfg.raw["paths"]["bronze"] = str(tmp_path)
    build_corpus(cfg, n_documents=24)
    a = pd.read_parquet(root / "manifest.parquet")["sha256"].tolist()
    b = pd.read_parquet(tmp_path / "manifest.parquet")["sha256"].tolist()
    assert a == b


def test_field_boxes_inside_page_and_disjoint(small_corpus):
    _, root = small_corpus
    gt = pd.read_parquet(root / "ground_truth.parquet")
    for row in gt.itertuples():
        boxes = json.loads(row.boxes)
        for field, (x0, y0, x1, y1) in boxes.items():
            assert 0 <= x0 < x1 <= 200 and 0 <= y0 < y1 <= 297, (row.doc_id, field)
        items = list(boxes.items())
        for i, (fa, a) in enumerate(items):
            for fb, b in items[i + 1 :]:
                overlap = min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])
                assert not overlap, (row.doc_id, fa, fb)
