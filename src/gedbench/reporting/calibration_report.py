"""Rapport 04 — calibration et routage hybride (H5, P2 §2.4 et conclusion de la P2)."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gedbench.config import Config
from gedbench.evaluation.routing import best_operating_point, routing_curves
from gedbench.pipeline.extract_stage import load_extractions
from gedbench.reporting.corpus_report import FIELD_LABELS
from gedbench.reporting.extraction_report import COND_LABELS, EXTRACTOR_LABELS, SPLIT_LABELS
from gedbench.reporting.markdown import fr_number, fr_pct, table, write_report

POLICY_LABELS = {
    "tout_automatique": "Tout automatique (aucun contrôle)",
    "confiance": "Seuil sur la confiance brute du modèle",
    "confiance_calibree": "Seuil sur la confiance calibrée",
    "controles": "Contrôles déterministes seuls",
    "confiance_ocr": "Confiance modèle + OCR, numéro réparé",
    "hybride": "Hybride : confiance modèle + OCR, numéro réparé, contrôles",
}


def _reliability(extra: dict, title: str, path) -> None:
    fig, ax = plt.subplots(figsize=(4.6, 4.2))
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    for key, label, color in (("bins_raw", "brute", "#d08c2b"), ("bins_cal", "calibrée", "#1f4e79")):
        b = extra[key]
        ax.plot([x["confidence"] for x in b], [x["accuracy"] for x in b], "o-", label=label, color=color)
    ax.set_xlabel("Confiance annoncée")
    ax.set_ylabel("Exactitude observée")
    ax.set_title(title, fontsize=9)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _tradeoff(curves: pd.DataFrame, title: str, path) -> None:
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for pol, color in (
        ("confiance", "#d08c2b"),
        ("confiance_calibree", "#7a9cc6"),
        ("confiance_ocr", "#5a8f6a"),
        ("hybride", "#1f4e79"),
    ):
        c = curves[curves.policy == pol].sort_values("automation")
        ax.plot(c.automation, c.residual_error, label=POLICY_LABELS[pol], color=color)
    for pol, marker in (("controles", "s"), ("tout_automatique", "x")):
        c = curves[curves.policy == pol]
        ax.scatter(
            c.automation, c.residual_error, marker=marker, label=POLICY_LABELS[pol], color="black", zorder=3
        )
    ax.set_xlabel("Part des documents traités sans intervention")
    ax.set_ylabel("Part d'erreurs non détectées parmi eux")
    ax.set_title(title, fontsize=9)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def _confidence_table(extra: dict) -> pd.DataFrame:
    c = extra["confidence_by_field"]
    return pd.DataFrame(
        {
            "Champ": c["field"].map(FIELD_LABELS),
            "Exactitude": c["accuracy"].map(fr_pct),
            "Modèle, champ juste": c["model_ok"].map(lambda v: fr_number(v, 3)),
            "Modèle, champ faux": c["model_ko"].map(lambda v: fr_number(v, 3)),
            "OCR, champ juste": c["ocr_ok"].map(lambda v: fr_number(v, 3)),
            "OCR, champ faux": c["ocr_ko"].map(lambda v: fr_number(v, 3)),
        }
    )


def calibration_report(cfg: Config):
    pred = load_extractions(cfg)
    gt = pd.read_parquet(cfg.path("bronze") / "ground_truth.parquet")
    target = cfg["evaluation"]["routing_target_precision"]
    figdir = cfg.path("reports") / "figures"
    figdir.mkdir(parents=True, exist_ok=True)

    sections, summary, by_target = [], [], []
    learned = [e for e in ("lilt", "camembert") if e in set(pred.extractor)]
    for ext in learned + ["rules"]:
        for split in ("random", "template"):
            for cond in ("numerise", "natif"):
                p = pred[(pred.extractor == ext) & (pred.split == split) & (pred.condition == cond)]
                if p.empty:
                    continue
                curves, extra = routing_curves(p.reset_index(drop=True), gt, cfg.seed)
                if ext != "rules":
                    for pol in ("confiance_calibree", "confiance_ocr", "hybride"):
                        r = {
                            "Méthode": EXTRACTOR_LABELS[ext],
                            "Gabarits": SPLIT_LABELS[split],
                            "Lecture": COND_LABELS[cond],
                            "Politique": POLICY_LABELS[pol],
                        }
                        for t in (0.95, 0.98, 0.99):
                            pt = best_operating_point(curves, pol, t)
                            r[f"Automatisé à {fr_pct(t, 0)} de précision"] = (
                                fr_pct(pt.automation) if pt is not None else "cible non atteinte"
                            )
                        by_target.append(r)
                for pol in POLICY_LABELS:
                    if ext == "rules" and pol in (
                        "confiance",
                        "confiance_calibree",
                        "confiance_ocr",
                        "hybride",
                    ):
                        continue  # une règle n'a pas de score de confiance : seuls les contrôles s'appliquent
                    if pol in ("controles", "tout_automatique"):
                        row = curves[curves.policy == pol].iloc[0]
                        meets = row.auto_precision >= target
                    else:
                        row = best_operating_point(curves, pol, target)
                        meets = row is not None
                    summary.append(
                        {
                            "Méthode": EXTRACTOR_LABELS[ext],
                            "Gabarits": SPLIT_LABELS[split],
                            "Lecture": COND_LABELS[cond],
                            "Politique": POLICY_LABELS[pol],
                            "Seuil": "—"
                            if row is None or pd.isna(row.threshold)
                            else fr_number(row.threshold, 2),
                            "Automatisé": fr_pct(row.automation) if row is not None else "0,0 %",
                            "Erreurs non détectées": fr_pct(row.residual_error, 2)
                            if row is not None
                            else "—",
                            f"Atteint {fr_pct(target, 0)} de précision": "oui" if meets else "non",
                            "Anomalies réelles vues par un humain": fr_pct(row.anomalies_to_human)
                            if row is not None
                            else "100,0 %",
                        }
                    )
                if ext in learned and split == "random" and cond == "numerise":
                    stem = f"04_{ext}"
                    _reliability(
                        extra,
                        f"Diagramme de fiabilité — {EXTRACTOR_LABELS[ext].split(' (')[0]}",
                        figdir / f"{stem}_fiabilite.png",
                    )
                    _tradeoff(
                        curves,
                        f"Automatisation et erreurs résiduelles — {EXTRACTOR_LABELS[ext].split(' (')[0]}",
                        figdir / f"{stem}_routage.png",
                    )
                    checks = ", ".join(f"{k} : {fr_pct(v)}" for k, v in extra["checks_pass_rate"].items())
                    sections.append(f"""
### {EXTRACTOR_LABELS[ext]} — gabarits vus, lecture numérisée

- ECE (erreur de calibration attendue, 10 classes) : **{fr_number(extra["ece_raw"], 3)}** brute,
  **{fr_number(extra["ece_cal"], 3)}** après calibration isotonique (validation croisée en deux plis).
- Exactitude document-complet sans routage : {fr_pct(extra["doc_accuracy"])} sur {extra["n_docs"]} documents,
  dont {extra["n_anomalies"]} factures réellement défectueuses (SIRET invalide ou TTC incohérent).
- Après réparation déterministe du numéro : {fr_pct(extra["doc_accuracy_repaired"])}.
- Taux de passage des contrôles : {checks}.

Confiance moyenne selon que le champ est juste ou faux. Un écart nul signifie que le score ne distingue
pas les erreurs :

{table(_confidence_table(extra))}

![Fiabilité](figures/{stem}_fiabilite.png) ![Routage](figures/{stem}_routage.png)
""")
    body = f"""
## Question

La P2 §2.4 avance que les réseaux profonds sont mal calibrés (Guo et al., 2017) et qu'un contrôle
arithmétique, lui, « ne surestime jamais sa confiance ». La conclusion de la P2 en tire l'architecture à
tester : un modèle appris pour la couverture, des règles déterministes pour le contrôle. On mesure ici,
pour une cible de **{fr_pct(target, 0)} de documents justes parmi ceux traités sans intervention**, quelle
part du flux chaque politique de routage peut automatiser.

## Synthèse des points de fonctionnement

Pour les politiques à seuil, le seuil retenu est le plus bas qui respecte la cible de précision.

{table(pd.DataFrame(summary))}

## Automatisation selon la précision exigée

Part des documents traités sans intervention, pour trois exigences de précision sur ces documents.

{table(pd.DataFrame(by_target))}

## Calibration et compromis automatisation / erreurs
{"".join(sections)}
## Limites

La réparation du numéro de facture a été écrite après examen des erreurs résiduelles sur les jeux de test :
ses gains sont donc légèrement optimistes. La calibration est ajustée sur le jeu de test par validation
croisée en deux plis, et les seuils y sont choisis : les points de fonctionnement sont donc un peu
optimistes, et un déploiement les fixerait sur un jeu de validation distinct.

## Lecture pour le mémoire

- « Automatisé » est la grandeur comparable aux 32,6 % de factures traitées sans intervention d'Ardent
  Partners (P2 §2.1.3) ; « Erreurs non détectées » est ce que le vidéocodage ne verra jamais.
- Les contrôles déterministes servent deux fois : ils filtrent les erreurs d'extraction et ils renvoient
  vers un humain les factures réellement défectueuses (P1 §2.3 : 15,1 % des factures européennes), ce
  qu'aucun score de confiance ne sait faire, puisque le modèle a correctement lu une valeur fausse.
"""
    out = write_report(cfg, "04_calibration_routage.md", "Rapport 04 — Calibration et routage hybride", body)
    (cfg.path("gold") / "routing_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    return out
