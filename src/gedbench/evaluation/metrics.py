"""Métriques du mémoire (P2 §2.1) : CER/WER, précision/rappel/F1 par champ,
exactitude document-complet, calibration (ECE) et intervalles de confiance par bootstrap.

Convention de comptage par champ (alignée sur SROIE/CloudScan) :
- prédiction non vide et correcte  -> vrai positif
- prédiction non vide et fausse    -> faux positif ET faux négatif (la vraie valeur est manquée)
- prédiction vide, vérité non vide -> faux négatif
- prédiction non vide, vérité vide -> faux positif
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np
from rapidfuzz.distance import Levenshtein


def cer(hypothesis: str, reference: str) -> float:
    """Taux d'erreur caractère : (S + I + D) / N."""
    if not reference:
        return 0.0 if not hypothesis else 1.0
    return Levenshtein.distance(hypothesis, reference) / len(reference)


def cer_bag_of_words(hypothesis: str, reference: str) -> float:
    """CER indépendant de l'ordre de lecture : mots triés puis comparés caractère par caractère.

    Le CER classique pénalise un moteur qui lit juste mais segmente les blocs autrement que la
    référence (cas fréquent sur une page inclinée). Trier les mots neutralise cet effet ;
    les erreurs de lecture, elles, restent comptées.
    """
    return cer(" ".join(sorted(hypothesis.split())), " ".join(sorted(reference.split())))


def wer(hypothesis: str, reference: str) -> float:
    ref, hyp = reference.split(), hypothesis.split()
    if not ref:
        return 0.0 if not hyp else 1.0
    return Levenshtein.distance(hyp, ref) / len(ref)


@dataclass
class FieldCounts:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    n: int = 0
    correct: int = 0  # prédiction == vérité, y compris "vide == vide"

    def add(self, pred, truth) -> bool:
        self.n += 1
        ok = pred == truth
        self.correct += ok
        if pred is not None and truth is not None:
            if ok:
                self.tp += 1
            else:
                self.fp += 1
                self.fn += 1
        elif pred is not None:
            self.fp += 1
        elif truth is not None:
            self.fn += 1
        return ok

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        p, r = self.precision, self.recall
        return 2 * p * r / (p + r) if p + r else 0.0

    @property
    def accuracy(self) -> float:
        return self.correct / self.n if self.n else 0.0


def field_correctness(
    preds: Sequence[dict],
    truths: Sequence[dict],
    fields: Sequence[str],
    normalizer: Callable[[str, object], object],
) -> np.ndarray:
    """Matrice booléenne documents × champs : le champ est-il exactement correct ?"""
    out = np.zeros((len(truths), len(fields)), dtype=bool)
    for i, (p, t) in enumerate(zip(preds, truths, strict=True)):
        for j, f in enumerate(fields):
            out[i, j] = normalizer(f, p.get(f)) == normalizer(f, t.get(f))
    return out


def field_counts(
    preds: Sequence[dict],
    truths: Sequence[dict],
    fields: Sequence[str],
    normalizer: Callable[[str, object], object],
) -> dict[str, FieldCounts]:
    counts = {f: FieldCounts() for f in fields}
    for p, t in zip(preds, truths, strict=True):
        for f in fields:
            counts[f].add(normalizer(f, p.get(f)), normalizer(f, t.get(f)))
    return counts


def document_accuracy(correct: np.ndarray) -> float:
    """Exactitude document-complet : part des documents dont TOUS les champs sont justes (P2 §2.1.2)."""
    return float(correct.all(axis=1).mean()) if len(correct) else 0.0


def predicted_document_accuracy(correct: np.ndarray) -> float:
    """Prédiction pⁿ sous hypothèse d'indépendance : produit des exactitudes par champ."""
    return float(np.prod(correct.mean(axis=0))) if len(correct) else 0.0


def error_correlation(correct: np.ndarray) -> np.ndarray:
    """Corrélation de Pearson entre erreurs de champs (teste l'hypothèse d'indépendance de pⁿ)."""
    errors = (~correct).astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.nan_to_num(np.corrcoef(errors, rowvar=False))


def expected_calibration_error(confidences: Sequence[float], correct: Sequence[bool], n_bins: int = 10):
    """ECE (Guo et al., 2017) et données du diagramme de fiabilité."""
    conf = np.asarray(confidences, dtype=float)
    acc = np.asarray(correct, dtype=float)
    edges = np.linspace(0, 1, n_bins + 1)
    bins = []
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        mask = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        if mask.any():
            gap = abs(acc[mask].mean() - conf[mask].mean())
            ece += mask.mean() * gap
            bins.append(
                {
                    "lo": lo,
                    "hi": hi,
                    "n": int(mask.sum()),
                    "confidence": float(conf[mask].mean()),
                    "accuracy": float(acc[mask].mean()),
                }
            )
    return float(ece), bins


def bootstrap_ci(
    values: np.ndarray,
    statistic: Callable[[np.ndarray], float],
    n_resamples: int = 1000,
    confidence: float = 0.95,
    seed: int = 0,
) -> tuple[float, float, float]:
    """Intervalle de confiance percentile par rééchantillonnage des documents."""
    values = np.asarray(values)
    point = statistic(values)
    if len(values) < 2:
        return point, point, point
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(n_resamples, len(values)))
    stats = np.array([statistic(values[i]) for i in idx])
    alpha = (1 - confidence) / 2
    return float(point), float(np.quantile(stats, alpha)), float(np.quantile(stats, 1 - alpha))
