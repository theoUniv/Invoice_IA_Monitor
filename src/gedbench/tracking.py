"""Suivi des runs dans MLflow (paramètres, métriques, artefacts).

Magasin local en fichiers (`mlruns/`). MLflow 3 le place en « maintenance » au profit d'une base
SQL ; il reste suffisant pour un poste unique et n'exige ni serveur ni dépendance lourde.
Pour un déploiement partagé, pointer `MLFLOW_TRACKING_URI` vers un serveur MLflow.
"""

from __future__ import annotations

import os
from contextlib import contextmanager

from gedbench.config import Config, git_revision


@contextmanager
def run(cfg: Config, experiment: str, name: str, params: dict | None = None):
    try:
        import mlflow
    except ImportError:  # suivi facultatif (extra `tracking`)
        yield None
        return
    os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", cfg.path("mlruns").as_uri()))
    mlflow.set_experiment(f"gedbench/{experiment}")
    with mlflow.start_run(run_name=name) as active:
        mlflow.set_tags({"git": git_revision(), "config_fingerprint": cfg.fingerprint, "seed": cfg.seed})
        if params:
            mlflow.log_params({k: str(v)[:500] for k, v in params.items()})
        yield mlflow
        _ = active
