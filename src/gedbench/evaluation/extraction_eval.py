"""Évaluation des extractions (gold) contre la vérité terrain (bronze)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from gedbench.evaluation.metrics import (
    bootstrap_ci,
    error_correlation,
    field_correctness,
    field_counts,
    predicted_document_accuracy,
)
from gedbench.evaluation.normalize import normalize, strict
from gedbench.extraction.base import FIELDS


def _strict(field: str, value):
    return strict(value)


def truths_from_gt(gt: pd.DataFrame, mode: str = "normalized") -> dict[str, dict]:
    if mode == "strict":
        return {r.doc_id: json.loads(r.printed) for r in gt.itertuples()}
    return {r.doc_id: {f: getattr(r, f) for f in FIELDS} for r in gt.itertuples()}


def evaluate(
    pred: pd.DataFrame,
    gt: pd.DataFrame,
    group_cols: list[str],
    mode: str = "normalized",
    n_boot: int = 1000,
    seed: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Renvoie (métriques par champ, métriques document, corrélations d'erreurs par groupe).

    `pred` contient une ligne par (groupe…, doc_id) et une colonne `values` (dict champ → valeur).
    """
    truths = truths_from_gt(gt, mode)
    norm = normalize if mode == "normalized" else _strict
    field_rows, doc_rows, correlations = [], [], {}
    for key, g in pred.groupby(group_cols, sort=True):
        key = key if isinstance(key, tuple) else (key,)
        labels = dict(zip(group_cols, key, strict=True))
        preds = [v if isinstance(v, dict) else json.loads(v) for v in g["values"]]
        tr = [truths[d] for d in g["doc_id"]]
        counts = field_counts(preds, tr, FIELDS, norm)
        correct = field_correctness(preds, tr, FIELDS, norm)
        for f in FIELDS:
            c = counts[f]
            field_rows.append(
                labels
                | {
                    "field": f,
                    "n": c.n,
                    "precision": c.precision,
                    "recall": c.recall,
                    "f1": c.f1,
                    "accuracy": c.accuracy,
                    "coverage": float(np.mean([p.get(f) is not None for p in preds])),
                }
            )
        doc_ok = correct.all(axis=1).astype(float)
        point, lo, hi = bootstrap_ci(doc_ok, np.mean, n_resamples=n_boot, seed=seed)
        micro_f1 = _micro_f1(counts)
        doc_rows.append(
            labels
            | {
                "n_docs": len(g),
                "field_accuracy": float(correct.mean()),
                "micro_f1": micro_f1,
                "doc_accuracy": point,
                "doc_accuracy_lo": lo,
                "doc_accuracy_hi": hi,
                "doc_accuracy_pn": predicted_document_accuracy(correct),
                "coverage": float(np.mean([any(p.get(f) is not None for f in FIELDS) for p in preds])),
            }
        )
        correlations[" | ".join(map(str, key))] = error_correlation(correct)
    return pd.DataFrame(field_rows), pd.DataFrame(doc_rows), correlations


def _micro_f1(counts) -> float:
    tp = sum(c.tp for c in counts.values())
    fp = sum(c.fp for c in counts.values())
    fn = sum(c.fn for c in counts.values())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return 2 * p * r / (p + r) if p + r else 0.0
