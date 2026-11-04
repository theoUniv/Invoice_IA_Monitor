"""Calibration et routage automatique / humain (H5, P2 §2.4).

Un document part en comptabilisation automatique si la politique de routage l'accepte, sinon
en validation humaine (vidéocodage). On mesure, pour chaque politique :
- le **taux d'automatisation** : part des documents acceptés ;
- le **taux d'erreur résiduelle** : part des documents acceptés dont au moins un champ est faux,
  c'est-à-dire les erreurs qui passent sans être vues (la défaillance la plus coûteuse) ;
- la **détection des anomalies réelles** : part des factures réellement défectueuses (SIRET
  invalide, TTC ≠ HT + TVA) renvoyées à un humain.

Politiques :
- `confiance`          : toutes les confiances de champ ≥ τ ;
- `confiance_calibree` : idem après calibration isotonique par champ (validation croisée en 2 plis) ;
- `controles`          : contrôles déterministes seuls (Luhn, clé TVA, HT + TVA = TTC, formats) ;
- `hybride`            : confiance calibrée ≥ τ ET contrôles déterministes satisfaits.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from gedbench.evaluation.metrics import expected_calibration_error
from gedbench.evaluation.normalize import normalize, parse_amount, parse_date
from gedbench.extraction.base import FIELDS
from gedbench.validation.rules import amounts_consistent, siret_valid, vat_valid


def deterministic_checks(values: dict) -> dict[str, bool]:
    """Contrôles qui ne surestiment jamais leur confiance : vrai ou faux, sans score."""
    siret = normalize("supplier_siret", values.get("supplier_siret")) or ""
    vat = normalize("supplier_vat", values.get("supplier_vat")) or ""
    ht, tva, ttc = (parse_amount(values.get(f)) for f in ("total_ht", "total_tva", "total_ttc"))
    return {
        "champs_presents": all(values.get(f) for f in FIELDS),
        "siret_luhn": siret_valid(siret),
        "tva_cle_et_siren": vat_valid(vat, siren=siret[:9] if siret else None),
        "date_valide": parse_date(values.get("issue_date")) is not None,
        "ht_plus_tva_egal_ttc": None not in (ht, tva, ttc)
        and amounts_consistent(ht / 100, tva / 100, ttc / 100),
    }


def correctness_matrix(pred: pd.DataFrame, gt: pd.DataFrame) -> np.ndarray:
    g = gt.set_index("doc_id")
    return np.array(
        [
            [normalize(f, v.get(f)) == normalize(f, g.at[d, f]) for f in FIELDS]
            for d, v in zip(pred.doc_id, pred["values"], strict=True)
        ]
    )


def calibrate_cross_fitted(conf: np.ndarray, correct: np.ndarray, seed: int) -> np.ndarray:
    """Calibration isotonique par champ, ajustée sur un pli et appliquée à l'autre (pas de fuite)."""
    rng = np.random.default_rng(seed)
    fold = rng.integers(0, 2, size=len(conf))
    out = np.zeros_like(conf)
    for j in range(conf.shape[1]):
        for k in (0, 1):
            train, test = fold != k, fold == k
            iso = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip")
            iso.fit(conf[train, j], correct[train, j].astype(float))
            out[test, j] = iso.predict(conf[test, j])
    return out


def routing_curves(
    pred: pd.DataFrame, gt: pd.DataFrame, seed: int, thresholds=None
) -> tuple[pd.DataFrame, dict]:
    thresholds = np.linspace(0, 1, 101) if thresholds is None else thresholds
    correct = correctness_matrix(pred, gt)
    doc_ok = correct.all(axis=1)
    conf = np.array([[c.get(f, 0.0) or 0.0 for f in FIELDS] for c in pred["confidence"]])
    cal = calibrate_cross_fitted(conf, correct, seed)
    checks = pd.DataFrame([deterministic_checks(v) for v in pred["values"]])
    checks_ok = checks.all(axis=1).to_numpy()
    g = gt.set_index("doc_id").loc[pred.doc_id]
    anomaly = (~g["siret_valid"].to_numpy()) | (~g["amounts_consistent"].to_numpy())

    rows = []

    def add(policy, tau, accept):
        n_acc = int(accept.sum())
        rows.append(
            {
                "policy": policy,
                "threshold": tau,
                "automation": accept.mean(),
                "residual_error": float((~doc_ok[accept]).mean()) if n_acc else 0.0,
                "auto_precision": float(doc_ok[accept].mean()) if n_acc else 1.0,
                "anomalies_to_human": float((~accept[anomaly]).mean()) if anomaly.any() else np.nan,
                "accepted": n_acc,
            }
        )

    for tau in thresholds:
        add("confiance", tau, (conf >= tau).all(axis=1))
        add("confiance_calibree", tau, (cal >= tau).all(axis=1))
        add("hybride", tau, (cal >= tau).all(axis=1) & checks_ok)
    add("controles", np.nan, checks_ok)
    add("tout_automatique", np.nan, np.ones(len(pred), dtype=bool))

    ece_raw, bins_raw = expected_calibration_error(conf.ravel(), correct.ravel())
    ece_cal, bins_cal = expected_calibration_error(cal.ravel(), correct.ravel())
    extra = {
        "ece_raw": ece_raw,
        "ece_cal": ece_cal,
        "bins_raw": bins_raw,
        "bins_cal": bins_cal,
        "checks_pass_rate": checks.mean().to_dict(),
        "n_anomalies": int(anomaly.sum()),
        "doc_accuracy": float(doc_ok.mean()),
        "n_docs": len(pred),
    }
    return pd.DataFrame(rows), extra


def best_operating_point(curves: pd.DataFrame, policy: str, target_precision: float) -> pd.Series | None:
    c = curves[
        (curves.policy == policy) & (curves.auto_precision >= target_precision) & (curves.accepted > 0)
    ]
    return None if c.empty else c.sort_values(["automation", "threshold"], ascending=[False, True]).iloc[0]
