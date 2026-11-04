"""Étape bronze → silver : rastérisation, dégradation, binarisation, lecture, évaluation de la lecture.

Une tâche = (document, profil de dégradation, binarisation, moteur). Les tâches sont
indépendantes : Spark les répartit par partitions (`mapInPandas`) ; un exécuteur local
(processus) sert de repli pour la CI et le débogage. Les erreurs sont capturées par tâche
et routées vers la quarantaine, jamais silencieusement ignorées.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

from gedbench.config import Config
from gedbench.corpus.degrade import load_page
from gedbench.evaluation.metrics import cer, cer_bag_of_words, wer
from gedbench.logs import get_logger
from gedbench.ocr.base import OcrResult
from gedbench.ocr.engines import PdfTextEngine, get_engine
from gedbench.preprocessing.binarize import binarize

log = get_logger(__name__)

OUTPUT_COLUMNS = {
    "experiment": "string",
    "doc_id": "string",
    "template_id": "int64",
    "profile": "string",
    "binarization": "string",
    "engine": "string",
    "dpi": "int64",
    "text": "string",
    "words": "string",
    "n_words": "int64",
    "mean_conf": "float64",
    "cer": "float64",
    "cer_bow": "float64",
    "wer": "float64",
    "fields_readable": "string",
    "seconds": "float64",
    "error": "string",
}
SPARK_SCHEMA = ", ".join(
    f"{k} {'bigint' if v == 'int64' else 'double' if v == 'float64' else 'string'}"
    for k, v in OUTPUT_COLUMNS.items()
)

_WS = re.compile(r"\s+")


def _flat(s: str) -> str:
    return _WS.sub(" ", s.replace(" ", " ")).strip()


def readable_fields(text: str, printed: dict) -> dict[str, bool]:
    """Le texte lu contient-il la valeur imprimée de chaque champ ?

    Lisibilité au sens strict, indépendante de l'extracteur : borne supérieure de l'extraction.
    """
    flat = _flat(text)
    return {f: _flat(v) in flat for f, v in printed.items()}


def run_task(task: dict) -> dict:
    t0 = time.perf_counter()
    profile_params = json.loads(task["profile_params"])
    dpi = int(profile_params.get("dpi", 300))
    out = {
        k: task.get(k) for k in ("experiment", "doc_id", "template_id", "profile", "binarization", "engine")
    }
    out |= {"dpi": dpi, "error": None}
    try:
        pdf_path = Path(task["pdf_path"])
        reference = PdfTextEngine().read_pdf(pdf_path, dpi)
        if task["engine"] == "pdftext":
            result: OcrResult = reference
        else:
            img = load_page(pdf_path, task["doc_id"], task["profile"], profile_params, int(task["seed"]))
            img = binarize(img, task["binarization"], dpi=dpi)
            result = get_engine(task["engine"]).read(img)
        text = result.text
        printed = json.loads(task["printed"])
        out |= {
            "text": text,
            "words": json.dumps(
                [
                    [w.text, round(w.conf, 4), round(w.x0, 1), round(w.y0, 1), round(w.x1, 1), round(w.y1, 1)]
                    for w in result.words
                ],
                ensure_ascii=False,
            ),
            "n_words": len(result.words),
            "mean_conf": float(sum(w.conf for w in result.words) / len(result.words))
            if result.words
            else 0.0,
            "cer": cer(_flat(text), _flat(reference.text)),
            "cer_bow": cer_bag_of_words(text, reference.text),
            "wer": wer(_flat(text), _flat(reference.text)),
            "fields_readable": json.dumps(readable_fields(text, printed)),
        }
    except Exception as exc:  # noqa: BLE001 - toute erreur part en quarantaine avec son message
        out |= {
            "text": None,
            "words": None,
            "n_words": 0,
            "mean_conf": None,
            "cer": None,
            "cer_bow": None,
            "wer": None,
            "fields_readable": None,
            "error": f"{type(exc).__name__}: {exc}",
        }
    out["seconds"] = time.perf_counter() - t0
    return out


def _partition(batches: Iterator[pd.DataFrame]) -> Iterator[pd.DataFrame]:
    for batch in batches:
        rows = [run_task(t) for t in batch.to_dict("records")]
        yield pd.DataFrame(rows, columns=list(OUTPUT_COLUMNS)).astype(OUTPUT_COLUMNS)


def build_tasks(cfg: Config, experiment: str, spec: dict) -> pd.DataFrame:
    bronze = cfg.path("bronze")
    manifest = pd.read_parquet(bronze / "manifest.parquet")
    gt = pd.read_parquet(bronze / "ground_truth.parquet")[["doc_id", "printed"]]
    docs = manifest.merge(gt, on="doc_id")
    if spec.get("sample_per_template"):
        docs = (
            docs.sort_values("doc_id")
            .sample(frac=1, random_state=cfg.seed)
            .groupby("template_id")
            .head(spec["sample_per_template"])
            .sort_values("doc_id")
        )
    profiles = cfg["degradation"]["profiles"]
    rows = []
    for d in docs.itertuples():
        for engine in spec["engines"]:
            for profile in spec["profiles"]:
                binarizations = ["none"] if engine == "pdftext" else spec["binarizations"]
                for b in binarizations:
                    rows.append(
                        {
                            "experiment": experiment,
                            "doc_id": d.doc_id,
                            "template_id": d.template_id,
                            "pdf_path": str(bronze / d.path),
                            "profile": profile,
                            "binarization": b,
                            "engine": engine,
                            "profile_params": json.dumps(profiles[profile]),
                            "printed": d.printed,
                            "seed": cfg.seed,
                        }
                    )
    tasks = pd.DataFrame(rows)
    # pdftext ne dépend pas du profil de dégradation : une seule lecture par document et par dpi
    is_pdf = tasks.engine == "pdftext"
    tasks = pd.concat([tasks[~is_pdf], tasks[is_pdf].drop_duplicates(["doc_id"])], ignore_index=True)
    return tasks


def _run_with_checkpoints(
    cfg: Config, experiment: str, tasks: pd.DataFrame, size: int, runner: str, cores: int | None
) -> pd.DataFrame:
    """Exécution par lots validés sur disque : un arrêt ne coûte que le lot en cours.

    Pour les expériences longues sur portable. Une relance saute les tâches déjà lues.
    """
    ckpt = cfg.path("silver") / "ocr" / "_checkpoints" / experiment
    ckpt.mkdir(parents=True, exist_ok=True)
    key = ["doc_id", "engine", "profile", "binarization"]
    parts = sorted(ckpt.glob("part-*.parquet"))
    done = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True) if parts else None
    todo = tasks.sample(frac=1, random_state=0)
    if done is not None:
        seen = set(map(tuple, done[done["error"].isna()][key].to_numpy()))
        todo = todo[[tuple(r) not in seen for r in todo[key].to_numpy()]]
    log.info("ocr.resume", experiment=experiment, done=len(tasks) - len(todo), remaining=len(todo))
    spark = None
    if runner == "spark":
        from gedbench.pipeline.spark import get_spark

        spark = get_spark(f"gedbench-ocr-{experiment}", cores)
    for start in range(0, len(todo), size):
        chunk = todo.iloc[start : start + size]
        if spark is not None:
            sdf = spark.createDataFrame(chunk).repartition(cores or 8)
            rows = sdf.mapInPandas(_partition, schema=SPARK_SCHEMA).toPandas()
        else:
            with ProcessPoolExecutor(max_workers=cores) as pool:
                rows = pd.DataFrame(
                    list(pool.map(run_task, chunk.to_dict("records"))), columns=list(OUTPUT_COLUMNS)
                )
        failed = rows["error"].notna().mean()
        if failed > 0.2:  # un moteur cassé doit arrêter le run tout de suite, pas après des heures
            raise RuntimeError(f"{failed:.0%} de tâches en erreur : {rows['error'].dropna().iloc[0]}")
        tmp = ckpt / f".tmp-{len(parts) + start}.parquet"
        rows.astype(OUTPUT_COLUMNS).drop(columns="experiment").to_parquet(tmp, index=False)
        tmp.rename(ckpt / f"part-{time.time_ns()}.parquet")  # écriture atomique
        log.info(
            "ocr.checkpoint", experiment=experiment, done=start + len(chunk), remaining_at_start=len(todo)
        )
    result = pd.concat([pd.read_parquet(p) for p in sorted(ckpt.glob("part-*.parquet"))], ignore_index=True)
    # Une tâche en erreur puis réussie à la relance ne garde que sa dernière lecture
    return result.sort_values("error", na_position="last").drop_duplicates(key, keep="last")


def run_experiment(
    cfg: Config, experiment: str, spec: dict, runner: str = "spark", cores: int | None = None
) -> Path:
    tasks = build_tasks(cfg, experiment, spec)
    out_dir = cfg.path("silver") / "ocr" / f"experiment={experiment}"
    log.info("ocr.start", experiment=experiment, tasks=len(tasks), runner=runner)
    t0 = time.perf_counter()
    if spec.get("checkpoint_tasks"):
        result = _run_with_checkpoints(cfg, experiment, tasks, spec["checkpoint_tasks"], runner, cores)
        out_dir.mkdir(parents=True, exist_ok=True)
        result.to_parquet(out_dir / "part-local.parquet", index=False)
    elif runner == "spark":
        from gedbench.pipeline.spark import get_spark

        spark = get_spark(f"gedbench-ocr-{experiment}", cores)
        n_parts = max(1, min(len(tasks), (cores or 8) * 4))
        sdf = spark.createDataFrame(tasks.sample(frac=1, random_state=0)).repartition(n_parts)
        (
            sdf.mapInPandas(_partition, schema=SPARK_SCHEMA)
            .drop("experiment")
            .write.mode("overwrite")
            .partitionBy("engine", "profile")
            .parquet(str(out_dir))
        )
        result = pd.read_parquet(out_dir)
    else:
        with ProcessPoolExecutor(max_workers=cores) as pool:
            rows = list(pool.map(run_task, tasks.to_dict("records"), chunksize=4))
        result = (
            pd.DataFrame(rows, columns=list(OUTPUT_COLUMNS)).astype(OUTPUT_COLUMNS).drop(columns="experiment")
        )
        out_dir.mkdir(parents=True, exist_ok=True)
        result.to_parquet(out_dir / "part-local.parquet", index=False)
    elapsed = time.perf_counter() - t0
    from gedbench.quality.contracts import quarantine_ocr

    n_bad = quarantine_ocr(cfg, experiment, result)
    metrics = {
        "tasks": len(tasks),
        "wall_seconds": round(elapsed, 1),
        "quarantined": n_bad,
        "pages_per_second": round(len(tasks) / elapsed, 3),
        "cores": cores or os.cpu_count(),
        "runner": runner,
        "mean_task_seconds": round(float(result["seconds"].mean()), 4),
    }
    log.info("ocr.done", experiment=experiment, **metrics)
    runs = cfg.path("silver") / "ocr" / "_runs"
    runs.mkdir(parents=True, exist_ok=True)
    (runs / f"{experiment}.json").write_text(json.dumps(metrics | {"spec": spec}, indent=1))
    from gedbench import tracking

    with tracking.run(cfg, "ocr", experiment, params=spec) as mlf:
        if mlf:
            mlf.log_metrics({k: v for k, v in metrics.items() if isinstance(v, int | float)})
            ok = result[result["error"].isna()]
            for (engine, profile, binarization), g in ok.groupby(["engine", "profile", "binarization"]):
                mlf.log_metric(f"cer_bow.{engine}.{profile}.{binarization}", float(g["cer_bow"].mean()))
    return out_dir
