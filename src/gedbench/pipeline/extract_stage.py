"""Étape silver → gold : extraction des neuf champs par chaque méthode, sur chaque découpage.

Conditions de lecture évaluées (issues de l'expérience OCR `production`) :
- `natif`    : couche texte du PDF (document nativement numérique, aucune reconnaissance) ;
- `numerise` : Tesseract sur la page numérisée à 300 dpi, avec la binarisation retenue au rapport 01.

Découpages : `random` (gabarits vus) et `template` (gabarits jamais vus, protocole CloudScan).
Chaque méthode écrit ses prédictions dans `gold/extractions/<méthode>.parquet` ; les méthodes
s'exécutent indépendamment et peuvent être rejouées seules.
"""

from __future__ import annotations

import json
import time

import pandas as pd

from gedbench.config import Config
from gedbench.extraction.base import Extractor, Page
from gedbench.logs import get_logger

log = get_logger(__name__)

SPLITS = {"random": "split_random", "template": "split_template"}
CONDITIONS = {"natif": ("pdftext", None), "numerise": ("tesseract", "scan_300")}
LEARNED = {"lad_gabarits", "camembert", "lilt"}


def load_pages(cfg: Config) -> dict[str, dict[str, Page]]:
    silver = pd.read_parquet(cfg.path("silver") / "ocr" / "experiment=production")
    silver = silver[silver["error"].isna()]
    pages: dict[str, dict[str, Page]] = {}
    for cond, (engine, profile) in CONDITIONS.items():
        sub = silver[silver.engine == engine]
        if profile:
            sub = sub[sub.profile == profile]
        pages[cond] = {r["doc_id"]: Page.from_row(r) for r in sub.to_dict("records")}
    return pages


def make_extractor(name: str, cfg: Config, split: str) -> Extractor:
    if name == "invoicer":
        from gedbench.extraction.invoicer import InvoicerGold

        return InvoicerGold()
    if name == "invoicer_silver":
        from gedbench.extraction.invoicer import InvoicerSilver

        return InvoicerSilver()
    if name == "rules":
        from gedbench.extraction.rules import RulesExtractor

        return RulesExtractor()
    if name in ("spacy_sm", "spacy_lg"):
        from gedbench.extraction.ner_spacy import SpacyNameExtractor

        return SpacyNameExtractor(f"fr_core_news_{name[-2:]}")
    if name == "lad_gabarits":
        from gedbench.extraction.lad import LadTemplateExtractor

        ref = pd.read_parquet(cfg.path("bronze") / "referential_suppliers.parquet").to_dict("records")
        return LadTemplateExtractor(ref)
    if name in ("camembert", "lilt"):
        from gedbench.extraction.token_clf import TokenClassifierExtractor

        tc = cfg["extraction"]["token_clf"]
        tc = tc | tc.get("overrides", {}).get(name, {})
        return TokenClassifierExtractor(
            name,
            model_dir=cfg.path("data") / "models" / f"{name}-{split}",
            epochs=tc["epochs"],
            batch_size=tc["batch_size"],
            grad_accum=tc["grad_accum"],
            freeze_word_embeddings=tc.get("freeze_word_embeddings", False),
            lr=tc["lr"],
            seed=cfg.seed,
        )
    raise ValueError(f"extracteur inconnu : {name}")


def run_extractor(
    cfg: Config, name: str, splits: list[str] | None = None, reuse_models: bool = True
) -> pd.DataFrame:
    bronze = cfg.path("bronze")
    manifest = pd.read_parquet(bronze / "manifest.parquet")
    gt = pd.read_parquet(bronze / "ground_truth.parquet").set_index("doc_id")
    pages = load_pages(cfg)
    rows = []
    for split in splits or list(SPLITS):
        col = SPLITS[split]
        train_ids = manifest.loc[manifest[col] == "train", "doc_id"].tolist()
        test_ids = manifest.loc[manifest[col] == "test", "doc_id"].tolist()
        ext = make_extractor(name, cfg, split)
        t_fit = 0.0
        if name in LEARNED:
            t0 = time.perf_counter()
            if name == "lad_gabarits":
                # Paramétrage sur originaux propres, comme un opérateur sur des documents de référence
                train_pages = [pages["natif"][d] for d in train_ids if d in pages["natif"]]
                ext.fit(train_pages, [gt.loc[p.doc_id].to_dict() | {"doc_id": p.doc_id} for p in train_pages])
            elif reuse_models and (ext.model_dir / "config.json").exists():
                ext.load()
            else:
                train_pages = [pages["numerise"][d] for d in train_ids if d in pages["numerise"]]
                ext.fit(train_pages, [gt.loc[p.doc_id].to_dict() for p in train_pages])
            t_fit = time.perf_counter() - t0
        for cond, cond_pages in pages.items():
            t0 = time.perf_counter()
            n = 0
            for d in test_ids:
                if d not in cond_pages:
                    continue
                t_doc = time.perf_counter()
                res = ext.extract(cond_pages[d])
                rows.append(
                    {
                        "extractor": name,
                        "split": split,
                        "condition": cond,
                        "doc_id": d,
                        "values": json.dumps(res.values, ensure_ascii=False),
                        "confidence": json.dumps(res.confidence),
                        "ocr_confidence": json.dumps(res.ocr_confidence),
                        "seconds": time.perf_counter() - t_doc,
                        "fit_seconds": t_fit,
                    }
                )
                n += 1
            log.info(
                "extract.done",
                extractor=name,
                split=split,
                condition=cond,
                docs=n,
                seconds_per_doc=round((time.perf_counter() - t0) / max(n, 1), 4),
                fit_seconds=round(t_fit, 1),
            )
    out = pd.DataFrame(rows)
    path = cfg.path("gold") / "extractions" / f"{name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(path, index=False)
    from gedbench import tracking

    with tracking.run(cfg, "extraction", name, params={"splits": splits or list(SPLITS)}) as mlf:
        if mlf:
            for (split, cond), g in out.groupby(["split", "condition"]):
                mlf.log_metrics(
                    {
                        f"seconds_per_doc.{split}.{cond}": float(g["seconds"].mean()),
                        f"fit_seconds.{split}": float(g["fit_seconds"].iloc[0]),
                    }
                )
            mlf.log_artifact(str(path))
    return out


def load_extractions(cfg: Config) -> pd.DataFrame:
    parts = sorted((cfg.path("gold") / "extractions").glob("*.parquet"))
    df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    df["values"] = df["values"].map(json.loads)
    df["confidence"] = df["confidence"].map(json.loads)
    raw_ocr = df["ocr_confidence"] if "ocr_confidence" in df else pd.Series([None] * len(df))
    df["ocr_confidence"] = raw_ocr.map(lambda v: json.loads(v) if isinstance(v, str) else {})
    return df
