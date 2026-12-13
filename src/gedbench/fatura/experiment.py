"""Protocole FATURA : validation croisée par gabarits, seuils fixés hors du jeu de test.

- `gabarits` : 5 plis de 10 gabarits. Pour chaque pli, les 10 gabarits de test ne sont jamais vus ;
  sur les 40 autres, 8 gabarits tirés au hasard servent de validation (choix des seuils de la chaîne
  hybride), 32 à l'entraînement. Chaque document est prédit une fois, par un modèle qui n'a jamais
  vu son gabarit.
- `exemplaires` : découpage d'origine de FATURA (protocole 1 des auteurs), restreint à notre quart :
  mêmes gabarits à l'entraînement et au test. Sert de référence « gabarits vus ».

Chaque (modèle, protocole, pli) écrit ses prédictions sur disque dès qu'il se termine : une reprise
après coupure saute ce qui est fait. Les poids ne sont pas conservés (≈ 1 Go chacun).
"""

from __future__ import annotations

import gc
import json
import re
import time

import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from gedbench.config import Config
from gedbench.extraction.base import Extraction, Page
from gedbench.extraction.token_clf import order_words
from gedbench.fatura.data import FIELDS, HEIGHT, OUT, WIDTH, load_ocr
from gedbench.logs import get_logger

log = get_logger(__name__)
N_FOLDS, N_VAL_TEMPLATES = 5, 8


# --------------------------------------------------------------------------- découpages
def splits(manifest: pd.DataFrame, seed: int) -> list[dict]:
    """Liste de découpages {protocol, fold, train, val, test} (listes de doc_id)."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(sorted(manifest.template.unique()))
    groups = np.array_split(order, N_FOLDS)
    by_t = manifest.groupby("template").doc_id.apply(list)
    out = []
    for k, test_t in enumerate(groups):
        rest = [t for t in order if t not in set(test_t)]
        val_t = list(rng.choice(rest, size=N_VAL_TEMPLATES, replace=False))
        train_t = [t for t in rest if t not in set(val_t)]

        def docs(ts):
            return [d for t in ts for d in by_t[t]]

        out.append(
            {
                "protocol": "gabarits",
                "fold": k,
                "train": docs(train_t),
                "val": docs(val_t),
                "test": docs(test_t),
                "test_templates": sorted(int(t) for t in test_t),
            }
        )
    s1 = manifest.dropna(subset=["strat1"])
    out.append(
        {
            "protocol": "exemplaires",
            "fold": 0,
            "train": s1.loc[s1.strat1 == "train", "doc_id"].tolist(),
            "val": s1.loc[s1.strat1 == "dev", "doc_id"].tolist(),
            "test": s1.loc[s1.strat1 == "test", "doc_id"].tolist(),
            "test_templates": sorted(int(t) for t in s1.template.unique()),
        }
    )
    return out


# --------------------------------------------------------------------------- pages et étiquettes
def load_pages() -> dict[str, Page]:
    ocr = load_ocr()
    pages = {}
    for r in ocr.itertuples():
        p = Page(r.doc_id, "", json.loads(r.words), WIDTH, HEIGHT)
        p.words = order_words(p.words)
        p.text = " ".join(w[0] for w in p.words)
        pages[r.doc_id] = p
    return pages


def bio_labels(page: Page, values: dict, boxes: dict, tol: float = 4.0) -> list[str]:
    labels = ["O"] * len(page.words)
    for f in FIELDS:
        target, box = values.get(f), boxes.get(f)
        if not target:
            continue
        if box:
            x0, y0, x1, y1 = box[0] - tol, box[1] - tol, box[2] + tol, box[3] + tol
            cand = [
                i
                for i, w in enumerate(page.words)
                if x0 <= (w[2] + w[4]) / 2 <= x1 and y0 <= (w[3] + w[5]) / 2 <= y1 and labels[i] == "O"
            ]
        else:
            cand = [i for i in range(len(page.words)) if labels[i] == "O"]
        best, best_score = None, 0.0
        n_tok = len(target.split())
        for a in range(len(cand)):
            for b in range(a, min(len(cand), a + n_tok + 2)):
                span = cand[a : b + 1]
                if any(span[k + 1] != span[k] + 1 for k in range(len(span) - 1)):
                    break
                score = fuzz.ratio(" ".join(page.words[i][0] for i in span), target)
                if score > best_score:
                    best, best_score = span, score
        if best and best_score >= 70:
            for k, i in enumerate(best):
                labels[i] = ("B-" if k == 0 else "I-") + f
    return labels


# --------------------------------------------------------------------------- règles
def text_lines(page: Page) -> list[tuple[str, float]]:
    """Lignes de lecture (mots déjà ordonnés) avec la confiance OCR moyenne de la ligne."""
    lines, cur, prev_y = [], [], None
    for w in page.words:
        cy, h = (w[3] + w[5]) / 2, max(w[5] - w[3], 1)
        if cur and abs(cy - prev_y) > 0.5 * h:
            lines.append(cur)
            cur = []
        cur.append(w)
        prev_y = cy
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:
        # Deux colonnes sur la même ligne : un grand blanc coupe la ligne
        seg = [ln[0]]
        for w in ln[1:]:
            if w[2] - seg[-1][4] > 40:
                out.append((" ".join(x[0] for x in seg), float(np.mean([x[1] for x in seg]))))
                seg = []
            seg.append(w)
        out.append((" ".join(x[0] for x in seg), float(np.mean([x[1] for x in seg]))))
    return out


AMT = r"(\d[\d,]*\.\d{2})"
RULES = {
    "invoice_number": re.compile(r"invoice\s*(?:id|#|number|no\.?|n°)\s*[:#]?\s*([A-Za-z0-9][\w/\-]*)", re.I),
    "issue_date": re.compile(r"(?<!due )(?<!due)date\s*:?\s*(\d{1,2}-[A-Za-z]{3}-\d{4})", re.I),
    "client_name": re.compile(r"(?:bill\s*to|buyer)\s*:\s*(.+)", re.I),
    "total_ht": re.compile(r"sub[\s_]*total\s*:?\s*\D{0,3}" + AMT, re.I),
    "total_tva": re.compile(r"(?:tax|vat|gst)[^\n]*?:\s*\D{0,3}" + AMT, re.I),
    "total_ttc": re.compile(
        r"(?<![a-z_])(?:total|balance[\s_]*due|amount[\s_]*due)\s*:?\s*\D{0,3}" + AMT, re.I
    ),
}


def rules_extract(page: Page) -> Extraction:
    """Règles écrites à la main : libellé + motif de valeur, sur la ligne. Pas de règle possible pour
    le fournisseur, qui n'a pas de libellé sur la plupart des gabarits."""
    out = Extraction()
    for text, conf in text_lines(page):
        for f, rx in RULES.items():
            if out.values.get(f):
                continue
            if f == "total_ttc" and re.search(r"sub[\s_]*total", text, re.I):
                continue
            m = rx.search(text)
            if m:
                out.set(f, m.group(1).strip(), 1.0, conf)
    return out


# --------------------------------------------------------------------------- exécution
def _extractor(cfg: Config, arch: str, seed: int):
    from gedbench.extraction.token_clf import TokenClassifierExtractor

    tc = cfg["extraction"]["token_clf"]
    fat = cfg.raw.get("fatura", {})
    tc = tc | fat.get("token_clf", {}) | fat.get("overrides", {}).get(arch, {})
    return TokenClassifierExtractor(
        arch,
        model_dir=None,
        epochs=tc["epochs"],
        batch_size=tc["batch_size"],
        grad_accum=tc["grad_accum"],
        freeze_word_embeddings=tc.get("freeze_word_embeddings", False),
        lr=tc["lr"],
        seed=seed,
        fields=FIELDS,
        absent_confidence=True,
    )


def _rows(ext_fn, pages, docs, role):
    rows = []
    for d in docs:
        t0 = time.perf_counter()
        res = ext_fn(pages[d])
        rows.append(
            {
                "doc_id": d,
                "role": role,
                "values": json.dumps({f: res.values.get(f) for f in FIELDS}, ensure_ascii=False),
                "confidence": json.dumps({f: res.confidence.get(f, 0.0) for f in FIELDS}),
                "ocr_confidence": json.dumps({f: res.ocr_confidence.get(f, 0.0) for f in FIELDS}),
                "seconds": time.perf_counter() - t0,
            }
        )
    return rows


def run_all(cfg: Config, models: list[str] | None = None) -> None:
    manifest = pd.read_parquet(OUT / "bronze" / "manifest.parquet")
    truth = {r.doc_id: (json.loads(r.values), json.loads(r.boxes)) for r in manifest.itertuples()}
    pages = load_pages()
    gold = OUT / "gold"
    gold.mkdir(parents=True, exist_ok=True)
    models = models or ["rules", "xlmr", "lilt"]
    plan = splits(manifest, cfg.seed)
    (gold / "splits.json").write_text(json.dumps(plan))
    for sp in plan:
        for arch in models:
            path = gold / f"{arch}__{sp['protocol']}__{sp['fold']}.parquet"
            if path.exists():
                continue
            t0 = time.perf_counter()
            if arch == "rules":
                fn, fit_s = rules_extract, 0.0
            else:
                seed = cfg.seed + sp["fold"]
                ext = _extractor(cfg, arch, seed)
                train = [d for d in sp["train"] if d in pages]
                ext.fit(
                    [pages[d] for d in train],
                    [truth[d][0] for d in train],
                    labels=[bio_labels(pages[d], *truth[d]) for d in train],
                )
                fit_s = time.perf_counter() - t0
                fn = ext.extract
            rows = _rows(fn, pages, [d for d in sp["val"] if d in pages], "val")
            rows += _rows(fn, pages, [d for d in sp["test"] if d in pages], "test")
            df = pd.DataFrame(rows).assign(
                model=arch, protocol=sp["protocol"], fold=sp["fold"], fit_seconds=fit_s
            )
            tmp = path.with_suffix(".tmp")
            df.to_parquet(tmp, index=False)
            tmp.rename(path)
            log.info(
                "fatura.run.done",
                model=arch,
                protocol=sp["protocol"],
                fold=sp["fold"],
                fit_seconds=round(fit_s, 1),
                docs=len(df),
            )
            if arch != "rules":
                del ext, fn
                gc.collect()
                try:
                    import torch

                    if torch.backends.mps.is_available():
                        torch.mps.empty_cache()
                except ImportError:
                    pass
