"""Points de fonctionnement sans fuite : seuils fixés sur une moitié, mesurés sur l'autre.

Le rapport 04 choisit le seuil de la chaîne hybride sur le jeu de test, puis lit sur ce même jeu
la part de documents automatisés : c'est optimiste. Ici, sans réentraîner, validation croisée
répétée sur le jeu de test (5 plis, 20 répétitions) :
- 4/5 « réglage » : apprentissage de la combinaison confiance modèle + OCR (régression logistique
  par champ) et choix du seuil le plus bas qui atteint la précision visée ;
- 1/5 « mesure » : application telle quelle ; automatisation et précision cumulées sur les 5 plis.
On rapporte la moyenne et l'intervalle 2,5 – 97,5 % sur les répétitions, la part des répétitions
où la cible est réellement tenue, et le résultat qu'aurait donné un seuil choisi sur le pli de
mesure lui-même (l'ancien protocole).

Comparaisons appariées : écart d'exactitude document entre deux extracteurs sur les mêmes
documents, test de McNemar exact et bootstrap apparié.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression

from gedbench.evaluation.routing import correctness_matrix, deterministic_checks
from gedbench.extraction.base import FIELDS
from gedbench.validation.rules import repair_invoice_number

GRID = np.unique(np.concatenate([np.linspace(0, 1, 201), 1 - np.logspace(-5, -2, 31)]))


def _arrays(pred: pd.DataFrame, gt: pd.DataFrame):
    pred = pred.reset_index(drop=True)
    repaired = pred.assign(
        values=[
            v | {"invoice_number": repair_invoice_number(v.get("invoice_number"))} for v in pred["values"]
        ]
    )
    correct = correctness_matrix(repaired, gt)
    conf = np.array([[c.get(f, 0.0) or 0.0 for f in FIELDS] for c in pred["confidence"]])
    ocr = np.array([[c.get(f, 0.0) or 0.0 for f in FIELDS] for c in pred["ocr_confidence"]])
    checks = pd.DataFrame([deterministic_checks(v) for v in repaired["values"]]).all(axis=1).to_numpy()
    return correct, conf, ocr, checks


def _fit_scores(conf, ocr, correct, fit_idx, apply_idx):
    out = np.zeros((len(apply_idx), conf.shape[1]))
    for j in range(conf.shape[1]):
        x = np.column_stack([conf[:, j], ocr[:, j]])
        y = correct[fit_idx, j]
        if y.all() or not y.any():
            out[:, j] = float(y.mean())
            continue
        clf = LogisticRegression(C=10.0, max_iter=1000).fit(x[fit_idx], y)
        out[:, j] = clf.predict_proba(x[apply_idx])[:, 1]
    return out.min(axis=1)


def _threshold(score, ok, checks, target, min_accept=5):
    for tau in GRID:
        acc = (score >= tau) & checks
        if acc.sum() >= min_accept and ok[acc].mean() >= target:
            return float(tau)
    return np.inf


def honest_operating_points(
    pred: pd.DataFrame,
    gt: pd.DataFrame,
    targets=(0.95, 0.98, 0.99),
    repeats: int = 20,
    folds: int = 5,
    seed: int = 0,
) -> pd.DataFrame:
    """Validation croisée répétée : le seuil est réglé sur 4/5 du jeu, appliqué au 1/5 restant ;
    chaque document est donc jugé par un seuil fixé sans lui. Mesures cumulées sur les 5 plis."""
    correct, conf, ocr, checks = _arrays(pred, gt)
    ok = correct.all(axis=1)
    n = len(ok)
    rng = np.random.default_rng(seed)
    rows = []
    for r in range(repeats):
        fold_of = rng.permutation(np.arange(n) % folds)
        accepted = {(t, how): np.zeros(n, bool) for t in targets for how in ("réglage", "mesure")}
        for k in range(folds):
            a, b = np.where(fold_of != k)[0], np.where(fold_of == k)[0]
            sa = np.zeros(len(a))
            half = rng.integers(0, 2, len(a))
            for h in (0, 1):
                sa[half == h] = _fit_scores(conf, ocr, correct, a[half != h], a[half == h])
            sb = _fit_scores(conf, ocr, correct, a, b)
            for t in targets:
                for how, tau in (
                    ("réglage", _threshold(sa, ok[a], checks[a], t)),
                    ("mesure", _threshold(sb, ok[b], checks[b], t, min_accept=2)),
                ):
                    accepted[(t, how)][b] = (sb >= tau) & checks[b]
        for (t, how), acc in accepted.items():
            rows.append(
                {
                    "repeat": r,
                    "target": t,
                    "threshold_on": how,
                    "automation": float(acc.mean()),
                    "precision": float(ok[acc].mean()) if acc.any() else np.nan,
                }
            )
    return pd.DataFrame(rows)


def summarize(points: pd.DataFrame) -> pd.DataFrame:
    def agg(g, target):
        return pd.Series(
            {
                "automation": g.automation.mean(),
                "automation_lo": g.automation.quantile(0.025),
                "automation_hi": g.automation.quantile(0.975),
                "precision": g.precision.mean(),
                "precision_lo": g.precision.quantile(0.025),
                "precision_hi": g.precision.quantile(0.975),
                "target_met": float((g.precision.fillna(1.0) >= target - 1e-12).mean()),
            }
        )

    rows = [
        {"target": t, "threshold_on": how} | agg(g, t).to_dict()
        for (t, how), g in points.groupby(["target", "threshold_on"])
    ]
    return pd.DataFrame(rows)


def paired_comparison(ok_a: np.ndarray, ok_b: np.ndarray, seed: int = 0, n_boot: int = 2000) -> dict:
    """Écart a − b d'exactitude document sur les mêmes documents : McNemar exact + bootstrap apparié."""
    ok_a, ok_b = np.asarray(ok_a, bool), np.asarray(ok_b, bool)
    only_a, only_b = int((ok_a & ~ok_b).sum()), int((~ok_a & ok_b).sum())
    p = binomtest(only_a, only_a + only_b, 0.5).pvalue if only_a + only_b else 1.0
    d = ok_a.astype(float) - ok_b.astype(float)
    rng = np.random.default_rng(seed)
    boots = d[rng.integers(0, len(d), (n_boot, len(d)))].mean(axis=1)
    return {
        "diff": float(d.mean()),
        "lo": float(np.quantile(boots, 0.025)),
        "hi": float(np.quantile(boots, 0.975)),
        "only_a": only_a,
        "only_b": only_b,
        "p_mcnemar": float(p),
        "n": len(d),
    }
