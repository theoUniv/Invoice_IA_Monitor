"""Rapport 07 : les résultats de SYNTH-FR revus avec un protocole sans fuite.

1. Points de fonctionnement de la chaîne hybride avec des seuils fixés hors des documents mesurés
   (validation croisée répétée), comparés à ceux du rapport 04, choisis sur le test.
2. Comparaisons appariées entre extracteurs (McNemar exact, bootstrap apparié), pour dire quels
   écarts du rapport 02 sont établis et lesquels ne le sont pas.
"""

from __future__ import annotations

import subprocess

import numpy as np
import pandas as pd

from gedbench.config import Config
from gedbench.evaluation.honest_routing import honest_operating_points, paired_comparison, summarize
from gedbench.evaluation.routing import best_operating_point, correctness_matrix, routing_curves
from gedbench.logs import get_logger
from gedbench.pipeline.extract_stage import load_extractions
from gedbench.reporting.extraction_report import EXTRACTOR_LABELS, SPLIT_LABELS

log = get_logger(__name__)
TARGETS = (0.95, 0.98, 0.99)


def pct(x: float, d: int = 1) -> str:
    return "—" if x is None or np.isnan(x) else f"{100 * x:.{d}f}".replace(".", ",") + " %"


def pts(x: float) -> str:
    return f"{100 * x:+.1f} pt".replace(".", ",")


def protocol_report(cfg: Config, repeats: int = 20) -> str:
    pred = load_extractions(cfg)
    gt = pd.read_parquet(cfg.path("bronze") / "ground_truth.parquet")
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    L = []
    w = L.append
    w("# 07. Protocole sans fuite : seuils hors du test et comparaisons appariées\n")
    w(
        f"Commit `{commit}`, graine {cfg.seed}. Mêmes prédictions que les rapports 02 à 04 (lecture numérisée, "
        "aucun réentraînement) ; seule la façon de fixer les seuils et de comparer change.\n"
    )
    w("## 1. Chaîne hybride, seuils fixés sans les documents mesurés\n")
    w(
        f"Validation croisée répétée sur le jeu de test ({repeats} répétitions × 5 plis) : la combinaison "
        "confiance du modèle + confiance de l'OCR et le seuil sont réglés sur 4/5 des documents, puis "
        "appliqués au 1/5 restant. Chaque document est donc accepté ou renvoyé par un seuil fixé sans lui. "
        "« Cible tenue » : part des répétitions où la précision mesurée atteint la cible. La colonne du "
        "rapport 04 rappelle le chiffre obtenu en choisissant le seuil sur le test.\n"
    )
    w(
        "| Modèle | Gabarits | Cible | Rapport 04 (seuil sur le test) | Sans intervention, seuil réglé à part "
        "[2,5 – 97,5 %] | Précision obtenue | Cible tenue |"
    )
    w("|---|---|---|---|---|---|---|")
    for ext in ("lilt", "camembert"):
        for split in ("random", "template"):
            p = pred[(pred.extractor == ext) & (pred.split == split) & (pred.condition == "numerise")]
            if p.empty:
                continue
            p = p.reset_index(drop=True)
            curves, _ = routing_curves(p, gt, cfg.seed)
            s = summarize(honest_operating_points(p, gt, TARGETS, repeats=repeats, seed=cfg.seed))
            s = s[s.threshold_on == "réglage"].set_index("target")
            for t in TARGETS:
                old = best_operating_point(curves, "hybride", t)
                r = s.loc[t]
                w(
                    f"| {EXTRACTOR_LABELS[ext]} | {SPLIT_LABELS[split]} | {pct(t, 0)} | "
                    f"{pct(old.automation) if old is not None else 'non atteinte'} | "
                    f"{pct(r.automation)} [{pct(r.automation_lo)} – {pct(r.automation_hi)}] | "
                    f"{pct(r.precision)} | {pct(r.target_met, 0)} |"
                )
    w("\n## 2. Comparaisons appariées (exactitude document complet, lecture numérisée)\n")
    w(
        "Mêmes documents pour les deux extracteurs. « Seul A juste » : documents entièrement justes pour A et "
        "pas pour B. Test de McNemar exact (bilatéral) ; intervalle par bootstrap apparié sur les documents. "
        "Sur le découpage par gabarits, le jeu de test ne compte que 3 gabarits : l'intervalle porte sur ces "
        "documents, il ne dit rien d'autres gabarits.\n"
    )
    w("| Gabarits | A − B | Écart [IC 95 %] | Seul A juste | Seul B juste | p (McNemar) | Documents |")
    w("|---|---|---|---|---|---|---|")
    pairs = [("lilt", "camembert"), ("lilt", "rules"), ("camembert", "rules"), ("rules", "invoicer")]
    for split in ("random", "template"):
        oks = {}
        for ext in {e for pair in pairs for e in pair}:
            p = pred[(pred.extractor == ext) & (pred.split == split) & (pred.condition == "numerise")]
            if not p.empty:
                p = p.reset_index(drop=True)
                oks[ext] = pd.Series(correctness_matrix(p, gt).all(axis=1), index=p.doc_id)
        for a, b in pairs:
            if a not in oks or b not in oks:
                continue
            common = oks[a].index.intersection(oks[b].index)
            c = paired_comparison(oks[a][common].to_numpy(), oks[b][common].to_numpy(), seed=cfg.seed)
            w(
                f"| {SPLIT_LABELS[split]} | {EXTRACTOR_LABELS[a]} − {EXTRACTOR_LABELS[b]} | "
                f"{pts(c['diff'])} [{pts(c['lo'])} ; {pts(c['hi'])}] | {c['only_a']} | {c['only_b']} | "
                f"{c['p_mcnemar']:.3g} | {c['n']} |"
            )
    path = cfg.path("reports") / "07_protocole.md"
    path.write_text("\n".join(L) + "\n")
    log.info("report.protocol", path=str(path))
    return str(path)
