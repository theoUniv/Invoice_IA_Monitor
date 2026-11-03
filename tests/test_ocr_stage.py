import json

import numpy as np
import pytest

from gedbench.ocr.base import Word, reading_order
from gedbench.pipeline.ocr_stage import readable_fields, run_task
from gedbench.preprocessing.binarize import METHODS, binarize


def test_reading_order_groups_lines():
    words = [Word("b", 1, 50, 0, 60, 10), Word("a", 1, 0, 1, 10, 11), Word("c", 1, 0, 30, 10, 40)]
    assert reading_order(words) == "a b\nc"


@pytest.mark.parametrize("method", METHODS)
def test_binarize_shapes(method):
    img = (np.random.default_rng(0).random((200, 300)) * 255).astype(np.uint8)
    out = binarize(img, method)
    assert out.shape == img.shape
    if method != "none":
        assert set(np.unique(out)) <= {0, 255}


def test_readable_fields_handles_nbsp():
    assert readable_fields("Total : 1 234,56 €", {"total_ttc": "1 234,56 €"}) == {"total_ttc": True}


def test_run_task_pdftext_on_generated_doc(tmp_path):
    from gedbench.config import load_config
    from gedbench.corpus.build import build_corpus

    cfg = load_config()
    cfg.raw["paths"]["bronze"] = str(tmp_path)
    build_corpus(cfg, n_documents=2)
    import pandas as pd

    gt = pd.read_parquet(tmp_path / "ground_truth.parquet").iloc[0]
    task = {
        "experiment": "t",
        "doc_id": gt.doc_id,
        "template_id": int(gt.template_id),
        "pdf_path": str(tmp_path / "pdf" / f"{gt.doc_id}.pdf"),
        "profile": "clean_300",
        "binarization": "none",
        "engine": "pdftext",
        "profile_params": json.dumps({"dpi": 300}),
        "printed": gt.printed,
        "seed": 1,
    }
    out = run_task(task)
    assert out["error"] is None
    assert out["cer"] == 0
    assert all(json.loads(out["fields_readable"]).values())
