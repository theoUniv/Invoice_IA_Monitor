"""Contrôle sur documents neufs : la chaîne hybride complète, figée, face à 500 factures jamais vues.

La réparation du numéro et les seuils du rapport 04 ont été mis au point en regardant le jeu de
test. On génère donc 500 documents neufs (autre graine : nouveaux émetteurs, nouveaux clients, mêmes
12 gabarits), lus comme en production (scan 300 dpi, Sauvola, Tesseract), et on leur applique tels
quels les modèles du découpage « gabarits vus », la réparation et des seuils réglés sur l'ancien jeu de
test. Rien n'est ajusté sur ces 500 documents.
"""

from __future__ import annotations

import copy
import json
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from gedbench.config import Config
from gedbench.evaluation.honest_routing import _arrays, _threshold
from gedbench.evaluation.routing import correctness_matrix
from gedbench.extraction.base import Page
from gedbench.logs import get_logger

log = get_logger(__name__)
FRESH_SEED_OFFSET = 1_000_000  # graine distincte de celle du corpus d'origine
TARGETS = (0.95, 0.98, 0.99)


def fresh_config(cfg: Config, n: int = 500) -> Config:
    raw = copy.deepcopy(cfg.raw)
    raw["seed"] = cfg.seed + FRESH_SEED_OFFSET
    raw["corpus"]["n_documents"] = n
    for k in ("bronze", "silver", "gold", "quarantine"):
        raw["paths"][k] = f"data/fresh/{k}"
    return type(cfg)(raw=raw, source="fresh")


def build_and_read(cfg: Config) -> pd.DataFrame:
    """Génère le corpus neuf puis le lit (scan_300 + Sauvola + Tesseract), avec reprise sur disque."""
    from gedbench.corpus.build import build_corpus
    from gedbench.corpus.degrade import load_page
    from gedbench.ocr.engines import get_engine
    from gedbench.preprocessing.binarize import binarize

    fcfg = fresh_config(cfg)
    bronze = fcfg.path("bronze")
    if not (bronze / "manifest.parquet").exists():
        build_corpus(fcfg)
    out_path = fcfg.path("silver") / "ocr_scan300.parquet"
    if out_path.exists():
        return pd.read_parquet(out_path)
    manifest = pd.read_parquet(bronze / "manifest.parquet")
    params = fcfg["degradation"]["profiles"]["scan_300"]
    eng = get_engine("tesseract")
    part = out_path.with_suffix(".partial.parquet")  # point de reprise tous les 50 documents
    rows = pd.read_parquet(part).to_dict("records") if part.exists() else []
    done = {r["doc_id"] for r in rows}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    for k, r in enumerate(manifest.itertuples(), 1):
        if r.doc_id in done:
            continue
        t0 = time.perf_counter()
        img = load_page(bronze / r.path, r.doc_id, "scan_300", params, fcfg.seed)
        res = eng.read(binarize(img, "sauvola", dpi=300))
        rows.append(
            {
                "doc_id": r.doc_id,
                "text": res.text,
                "words": json.dumps(
                    [[w.text, round(w.conf, 4), w.x0, w.y0, w.x1, w.y1] for w in res.words],
                    ensure_ascii=False,
                ),
                "dpi": 300,
                "seconds": time.perf_counter() - t0,
            }
        )
        if len(rows) % 50 == 0:
            pd.DataFrame(rows).to_parquet(part, index=False)
            log.info("fresh.ocr", done=len(rows), total=len(manifest))
    df = pd.DataFrame(rows)
    df.to_parquet(out_path, index=False)
    part.unlink(missing_ok=True)
    return df


def predict(cfg: Config, ocr: pd.DataFrame, name: str) -> pd.DataFrame:
    from gedbench.pipeline.extract_stage import make_extractor

    out_path = fresh_config(cfg).path("gold") / f"{name}.parquet"
    if out_path.exists():
        df = pd.read_parquet(out_path)
    else:
        ext = make_extractor(name, cfg, "random")
        if name in ("camembert", "lilt"):
            ext.load()
        rows = []
        for r in ocr.to_dict("records"):
            res = ext.extract(Page.from_row(r))
            rows.append(
                {
                    "doc_id": r["doc_id"],
                    "values": json.dumps(res.values, ensure_ascii=False),
                    "confidence": json.dumps(res.confidence),
                    "ocr_confidence": json.dumps(res.ocr_confidence),
                }
            )
        df = pd.DataFrame(rows)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(out_path, index=False)
    for c in ("values", "confidence", "ocr_confidence"):
        df[c] = df[c].map(json.loads)
    return df


def frozen_chain(
    old: pd.DataFrame, old_gt: pd.DataFrame, new: pd.DataFrame, new_gt: pd.DataFrame
) -> list[dict]:
    """Combinaison et seuils appris sur l'ancien jeu de test, appliqués sans retouche aux documents neufs."""
    c_old, conf_old, ocr_old, chk_old = _arrays(old, old_gt)
    c_new, conf_new, ocr_new, chk_new = _arrays(new, new_gt)
    s_old, s_new = np.zeros((len(old), c_old.shape[1])), np.zeros((len(new), c_new.shape[1]))
    for j in range(c_old.shape[1]):
        y = c_old[:, j]
        if y.all() or not y.any():
            s_old[:, j] = s_new[:, j] = float(y.mean())
            continue
        clf = LogisticRegression(C=10.0, max_iter=1000).fit(
            np.column_stack([conf_old[:, j], ocr_old[:, j]]), y
        )
        s_old[:, j] = clf.predict_proba(np.column_stack([conf_old[:, j], ocr_old[:, j]]))[:, 1]
        s_new[:, j] = clf.predict_proba(np.column_stack([conf_new[:, j], ocr_new[:, j]]))[:, 1]
    s_old, s_new = s_old.min(axis=1), s_new.min(axis=1)
    ok_old, ok_new = c_old.all(axis=1), c_new.all(axis=1)
    rows = []
    for t in TARGETS:
        tau = _threshold(s_old, ok_old, chk_old, t)
        acc = (s_new >= tau) & chk_new
        rows.append(
            {
                "target": t,
                "automation": float(acc.mean()),
                "precision": float(ok_new[acc].mean()) if acc.any() else np.nan,
                "accepted": int(acc.sum()),
                "errors_passed": int((acc & ~ok_new).sum()),
            }
        )
    return rows


def fresh_section(cfg: Config) -> str:
    from gedbench.pipeline.extract_stage import load_extractions

    ocr = build_and_read(cfg)
    fcfg = fresh_config(cfg)
    new_gt = pd.read_parquet(fcfg.path("bronze") / "ground_truth.parquet")
    old_gt = pd.read_parquet(cfg.path("bronze") / "ground_truth.parquet")
    old_all = load_extractions(cfg)

    def pct(x):
        return "—" if x is None or np.isnan(x) else f"{100 * x:.1f}".replace(".", ",") + " %"

    L = [
        "\n## 3. Chaîne figée face à 500 factures neuves\n",
        f"Nouvelle graine ({fcfg.seed}) : nouveaux émetteurs et clients, mêmes 12 gabarits. Lecture comme en "
        f"production ({ocr.seconds.mean():.2f} s par page). Modèles du découpage « gabarits vus », réparation du "
        "numéro, combinaison des confiances et seuils réglés sur l'ancien jeu de test : rien n'est ajusté sur "
        "ces documents.\n",
        "| Modèle | Document complet juste, brut | Après réparation du numéro | Cible | Sans intervention | "
        "Précision obtenue | Erreurs passées |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in ("lilt", "camembert"):
        new = predict(cfg, ocr, name)
        old = old_all[
            (old_all.extractor == name) & (old_all.split == "random") & (old_all.condition == "numerise")
        ].reset_index(drop=True)
        raw_ok = correctness_matrix(new, new_gt).all(axis=1).mean()
        rep_ok = _arrays(new, new_gt)[0].all(axis=1).mean()
        for k, r in enumerate(frozen_chain(old, old_gt, new, new_gt)):
            head = f"| {name} | {pct(raw_ok)} | {pct(rep_ok)} " if k == 0 else "| | | "
            L.append(
                head + f"| {pct(r['target'])} | {pct(r['automation'])} | {pct(r['precision'])} | "
                f"{r['errors_passed']} / {r['accepted']} |"
            )
    return "\n".join(L) + "\n"
