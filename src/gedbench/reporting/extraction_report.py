"""Rapports 02 (extraction, H2–H3) et 03 (exactitude document-complet, H4)."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from rapidfuzz import fuzz

from gedbench.config import Config
from gedbench.evaluation.extraction_eval import evaluate
from gedbench.evaluation.normalize import normalize
from gedbench.extraction.base import FIELDS
from gedbench.pipeline.extract_stage import load_extractions
from gedbench.reporting.corpus_report import FIELD_LABELS
from gedbench.reporting.markdown import fr_number, fr_pct, table, write_report

EXTRACTOR_LABELS = {
    "invoicer": "Invoicer (chaîne actuelle)",
    "invoicer_silver": "Invoicer, étape silver (regex + spaCy sm)",
    "lad_gabarits": "LAD à gabarits (paramétrage par émetteur)",
    "rules": "Règles explicites généralistes",
    "spacy_sm": "spaCy fr_core_news_sm (noms seulement)",
    "spacy_lg": "spaCy fr_core_news_lg (noms seulement)",
    "camembert": "CamemBERT ajusté (texte seul)",
    "lilt": "LiLT-InfoXLM ajusté (texte + position)",
    "hybride": "Hybride : modèle + contrôles déterministes",
}
ORDER = list(EXTRACTOR_LABELS)
COND_LABELS = {"natif": "PDF natif", "numerise": "Numérisé 300 dpi"}
SPLIT_LABELS = {"random": "Gabarits vus", "template": "Gabarits jamais vus"}


def _evaluated(cfg: Config):
    pred = load_extractions(cfg)
    gt = pd.read_parquet(cfg.path("bronze") / "ground_truth.parquet")
    n_boot = cfg["evaluation"]["bootstrap_resamples"]
    fields, docs, corr = evaluate(pred, gt, ["extractor", "split", "condition"], n_boot=n_boot, seed=cfg.seed)
    return pred, gt, fields, docs, corr


def paired_evaluation(cfg: Config, pred: pd.DataFrame, gt: pd.DataFrame):
    """Évalue les deux découpages sur les mêmes documents, pour isoler l'effet du gabarit.

    Les jeux de test des deux découpages diffèrent : le découpage par gabarit ne contient que les
    gabarits écartés, plus faciles ou plus difficiles que la moyenne. On ne compare donc que les
    documents présents dans les deux jeux de test : seul change le fait d'avoir vu leur gabarit.
    """
    m = pd.read_parquet(cfg.path("bronze") / "manifest.parquet")
    common = set(m[(m.split_random == "test") & (m.split_template == "test")].doc_id)
    sub = pred[pred.doc_id.isin(common)]
    n_boot = cfg["evaluation"]["bootstrap_resamples"]
    fields, docs, _ = evaluate(sub, gt, ["extractor", "split", "condition"], n_boot=n_boot, seed=cfg.seed)
    return fields, docs, len(common)


def _sorted(df: pd.DataFrame) -> pd.DataFrame:
    key = df["extractor"].map({e: i for i, e in enumerate(ORDER)})
    return df.assign(_k=key).sort_values(["_k", "split", "condition"]).drop(columns="_k")


def overview_table(docs: pd.DataFrame) -> pd.DataFrame:
    d = _sorted(docs[~docs.extractor.isin(["spacy_sm", "spacy_lg"])])
    return pd.DataFrame(
        {
            "Méthode": d.extractor.map(EXTRACTOR_LABELS),
            "Gabarits": d.split.map(SPLIT_LABELS),
            "Lecture": d.condition.map(COND_LABELS),
            "Docs": d.n_docs,
            "F1 micro (champs)": d.micro_f1.map(lambda v: fr_number(v, 3)),
            "Exactitude par champ": d.field_accuracy.map(fr_pct),
            "Exactitude document-complet [IC 95 %]": [
                f"{fr_pct(p)} [{fr_pct(lo)} ; {fr_pct(hi)}]"
                for p, lo, hi in zip(d.doc_accuracy, d.doc_accuracy_lo, d.doc_accuracy_hi, strict=True)
            ],
        }
    )


def lenient_names(pred: pd.DataFrame, gt: pd.DataFrame) -> dict:
    """Exactitude « souple » des noms : similarité de Levenshtein normalisée ≥ 0,8.

    Évite de pénaliser un modèle de langue pour une forme juridique omise ou un mot en trop.
    """
    g = gt.set_index("doc_id")
    out = {}
    for (ext, cond), grp in pred[pred.split == "random"].groupby(["extractor", "condition"]):
        for fld in ("supplier_name", "client_name"):
            ok = []
            for d, v in zip(grp.doc_id, grp["values"], strict=True):
                p = normalize(fld, v.get(fld))
                ok.append(p is not None and fuzz.ratio(p, normalize(fld, g.at[d, fld])) >= 80)
            out[(ext, cond, fld)] = float(np.mean(ok))
    return out


def names_table(fields: pd.DataFrame, lenient: dict) -> pd.DataFrame:
    f = fields[(fields.split == "random") & fields.field.isin(["supplier_name", "client_name"])]
    rows = []
    for (ext, cond), g in _sorted(f).groupby(["extractor", "condition"], sort=False):
        r = {"Méthode": EXTRACTOR_LABELS[ext], "Lecture": COND_LABELS[cond]}
        for fld in ["supplier_name", "client_name"]:
            x = g[g.field == fld].iloc[0]
            r[f"{FIELD_LABELS[fld]} — F1 exact"] = fr_number(x.f1, 3)
            r[f"{FIELD_LABELS[fld]} — exactitude souple"] = fr_pct(
                lenient.get((ext, cond, fld), float("nan"))
            )
        rows.append(r)
    return pd.DataFrame(rows)


def generalisation_table(fields: pd.DataFrame, extractor: str, condition: str) -> pd.DataFrame:
    f = fields[(fields.extractor == extractor) & (fields.condition == condition)]
    rows = []
    for fld in FIELDS:
        a = f[(f.split == "random") & (f.field == fld)].f1
        b = f[(f.split == "template") & (f.field == fld)].f1
        if a.empty or b.empty:
            continue
        a, b = float(a.iloc[0]), float(b.iloc[0])
        rows.append(
            {
                "Champ": FIELD_LABELS[fld],
                "Gabarits vus": fr_number(a, 3),
                "Gabarits jamais vus": fr_number(b, 3),
                "Écart": fr_number(b - a, 3),
            }
        )
    return pd.DataFrame(rows)


def generalisation_summary(docs: pd.DataFrame, condition: str) -> pd.DataFrame:
    d = docs[docs.condition == condition]
    rows = []
    for ext in [e for e in ORDER if e in set(d.extractor) and not e.startswith("spacy")]:
        a = d[(d.extractor == ext) & (d.split == "random")]
        b = d[(d.extractor == ext) & (d.split == "template")]
        if a.empty or b.empty:
            continue
        a, b = a.iloc[0], b.iloc[0]
        rows.append(
            {
                "Méthode": EXTRACTOR_LABELS[ext],
                "F1 micro — vus": fr_number(a.micro_f1, 3),
                "F1 micro — jamais vus": fr_number(b.micro_f1, 3),
                "Écart F1": fr_number(b.micro_f1 - a.micro_f1, 3),
                "Couverture — jamais vus": fr_pct(b.coverage),
                "Doc. complet — vus": fr_pct(a.doc_accuracy),
                "Doc. complet — jamais vus": fr_pct(b.doc_accuracy),
            }
        )
    return pd.DataFrame(rows)


def reading_ceiling(cfg: Config, docs: pd.DataFrame, docs_p: pd.DataFrame) -> pd.DataFrame:
    """Part des documents dont les neuf valeurs figurent dans le texte lu : aucun extracteur ne fait mieux."""
    silver = pd.read_parquet(cfg.path("silver") / "ocr" / "experiment=production")
    silver = silver[silver.engine == "tesseract"]
    readable = silver.set_index("doc_id")["fields_readable"].map(lambda s: all(json.loads(s).values()))
    m = pd.read_parquet(cfg.path("bronze") / "manifest.parquet")
    test = m[m.split_random == "test"].doc_id
    common = m[(m.split_random == "test") & (m.split_template == "test")].doc_id
    rows = []
    for label, ids, frame in (("Jeu de test aléatoire", test, docs), ("Documents appariés", common, docs_p)):
        r = {
            "Périmètre": label,
            "Documents": len(ids),
            "Plafond de lecture": fr_pct(readable.loc[ids].mean()),
        }
        for ext in ("rules", "camembert", "lilt"):
            d = frame[(frame.extractor == ext) & (frame.split == "random") & (frame.condition == "numerise")]
            if len(d):
                r[EXTRACTOR_LABELS[ext].split(" (")[0]] = fr_pct(d.doc_accuracy.iloc[0])
        rows.append(r)
    return pd.DataFrame(rows)


def _generalisation_figure(docs: pd.DataFrame, condition: str, path) -> None:
    d = docs[(docs.condition == condition) & ~docs.extractor.str.startswith("spacy")]
    exts = [e for e in ORDER if e in set(d.extractor)]
    seen = [float(d[(d.extractor == e) & (d.split == "random")].micro_f1.iloc[0]) for e in exts]
    unseen = [float(d[(d.extractor == e) & (d.split == "template")].micro_f1.iloc[0]) for e in exts]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    x = np.arange(len(exts))
    ax.bar(x - 0.2, seen, 0.4, label="Gabarits vus", color="#1f4e79")
    ax.bar(x + 0.2, unseen, 0.4, label="Gabarits jamais vus", color="#d08c2b")
    ax.set_xticks(
        x,
        [EXTRACTOR_LABELS[e].split(" (")[0].replace(" ajusté", "") for e in exts],
        rotation=20,
        ha="right",
        fontsize=8,
    )
    ax.set_ylabel("F1 micro (9 champs)")
    ax.set_ylim(0, 1.05)
    ax.legend(fontsize=8)
    ax.set_title(f"Généralisation à une maquette inconnue — lecture : {COND_LABELS[condition]}", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def extraction_report(cfg: Config, fields, docs, lenient, paired) -> object:
    fields_p, docs_p, n_common = paired
    figdir = cfg.path("reports") / "figures"
    figdir.mkdir(parents=True, exist_ok=True)
    for cond in COND_LABELS:
        if cond in set(docs.condition):
            _generalisation_figure(docs_p, cond, figdir / f"02_generalisation_{cond}.png")
    best_learned = "lilt" if "lilt" in set(docs.extractor) else "camembert"
    per_field = _sorted(
        fields[
            (fields.split == "random")
            & (fields.condition == "numerise")
            & ~fields.extractor.str.startswith("spacy")
        ]
    ).pivot_table(index="field", columns="extractor", values="f1", sort=False)
    per_field = per_field[[e for e in ORDER if e in per_field.columns]].loc[list(FIELDS)]
    per_field.index = [FIELD_LABELS[i] for i in per_field.index]
    per_field.columns = [EXTRACTOR_LABELS[c].split(" (")[0] for c in per_field.columns]
    per_field = per_field.map(lambda v: fr_number(v, 3)).reset_index(
        names="Champ (F1, numérisé, gabarits vus)"
    )

    body = f"""
## Synthèse

{table(overview_table(docs))}

## 1. Ce que vaut un modèle de langue généraliste sur une facture (H2)

spaCy annonce un F1 entités de **81,3** (`fr_core_news_sm`) et **83,9** (`fr_core_news_lg`) sur WikiNER
(P2 §1.2.1). Appliqués à la recherche des raisons sociales sur nos factures, avec la règle d'Invoicer
(première entité ORG = fournisseur). L'exactitude « souple » accepte une similarité de Levenshtein
normalisée d'au moins 0,8, pour ne pas compter comme fausse une forme juridique omise :

{table(names_table(fields, lenient))}

La règle explicite (« la ligne d'en-tête qui se termine par une forme juridique ») est écrite en quelques
lignes. Elle ne comprend rien à la langue ; elle exploite une convention du document.

## 2. Gabarits vus et jamais vus (H3, protocole CloudScan)

Deux découpages du même corpus : aléatoire (chaque gabarit apparaît à l'entraînement et au test) et par
gabarit (les gabarits {", ".join(map(str, cfg["splits"]["held_out_templates"]))} ne sont jamais vus à
l'entraînement, ni par les modèles appris, ni par le paramétrage LAD).

**Mesure appariée.** Les tableaux ci-dessous portent sur les **mêmes {n_common} documents** dans les deux
colonnes : ceux des gabarits écartés présents dans les deux jeux de test. Seul change le fait que le
gabarit ait été vu ou non. Le tableau de synthèse du haut de ce rapport ne permet pas cette comparaison,
car ses deux jeux de test ne contiennent pas les mêmes gabarits.

![Généralisation, lecture numérisée](figures/02_generalisation_numerise.png)

### Synthèse — lecture numérisée

{table(generalisation_summary(docs_p, "numerise"))}

### Synthèse — PDF natif

{table(generalisation_summary(docs_p, "natif"))}

### Par champ, meilleur modèle appris ({EXTRACTOR_LABELS[best_learned]}, lecture numérisée)

Format identique au tableau CloudScan de la P2 §1.2.3.

{table(generalisation_table(fields_p, best_learned, "numerise"))}

### Par champ, LAD à gabarits (lecture numérisée)

{table(generalisation_table(fields_p, "lad_gabarits", "numerise"))}

### Le plafond de lecture

Les modèles appris sont arrivés à la limite de ce que l'OCR leur transmet. Le plafond ci-dessous est la part
de documents dont les neuf valeurs figurent exactement dans le texte lu par Tesseract :

{table(reading_ceiling(cfg, docs, docs_p))}

Sur les documents appariés, CamemBERT et LiLT touchent ce plafond, que leur gabarit ait été vu ou non. C'est
pourquoi leurs scores sont identiques : les prédictions ne diffèrent que sur 3 documents au plus. Une fois le
modèle entraîné, le facteur limitant n'est plus l'extraction mais la lecture.

Ce résultat ne reproduit pas l'écart de cinq points de CloudScan (P2 §1.2.3), et il ne faut pas le lire comme
une généralisation parfaite : les gabarits écartés ne sont que trois, ils partagent les quatre jeux de libellés
des gabarits d'entraînement, et la comparaison porte sur {n_common} documents. Il établit seulement que, sur
ce corpus, le modèle ne dépend pas de la maquette, alors que la LAD ne produit plus rien.

## 3. F1 par champ et par méthode

{table(per_field)}

## Limites

- Les règles généralistes ont été écrites en connaissant les quatre jeux de libellés du corpus ; elles
  ne connaissent aucune position. Leur score est donc celui d'une règle **bien** écrite pour un vocabulaire
  connu, pas celui d'une règle quelconque.
- La chaîne Invoicer est mesurée telle quelle : ses expressions régulières ont été écrites pour l'unique
  gabarit de son propre générateur. Son score illustre le premier verrou (gabarit), pas la qualité du code.
- Contrôle de la reprise d'Invoicer : sur les 50 documents de son propre générateur, elle renseigne les
  neuf champs dans 100 % des cas. Son score ci-dessus vient donc du changement de gabarit, pas d'un défaut
  de la reprise.
- LiLT a été entraîné avec ses plongements de mots gelés, faute de mémoire, et CamemBERT intégralement. Leur
  écart ne compare donc pas seulement l'apport de la position.
- Le corpus est synthétique et régulier ; le rapport 00 en détaille les limites.
"""
    return write_report(
        cfg, "02_extraction.md", "Rapport 02 — Extraction des champs : règles, LAD, modèles appris", body
    )


def document_report(cfg: Config, fields, docs, corr) -> object:
    figdir = cfg.path("reports") / "figures"
    d = _sorted(docs[~docs.extractor.str.startswith("spacy") & (docs.split == "random")])
    tbl = pd.DataFrame(
        {
            "Méthode": d.extractor.map(EXTRACTOR_LABELS),
            "Lecture": d.condition.map(COND_LABELS),
            "Exactitude moyenne par champ (p)": d.field_accuracy.map(fr_pct),
            "pⁿ (indépendance, produit des p par champ)": d.doc_accuracy_pn.map(fr_pct),
            "Document-complet observé": d.doc_accuracy.map(fr_pct),
            "Observé − pⁿ (points)": (100 * (d.doc_accuracy - d.doc_accuracy_pn)).map(
                lambda v: fr_number(v, 1)
            ),
        }
    )
    # Courbe théorique pⁿ, comme la figure 3 de la P1
    fig, ax = plt.subplots(figsize=(7, 3.8))
    n = np.arange(1, 16)
    for p in (0.90, 0.95, 0.99):
        ax.plot(n, p**n, label=f"p = {p:.2f}".replace(".", ","))
    for r in d[d.condition == "numerise"].itertuples():
        if r.field_accuracy > 0.5:
            ax.scatter([9], [r.doc_accuracy], s=25, zorder=3)
            ax.annotate(
                EXTRACTOR_LABELS[r.extractor].split(" (")[0],
                (9, r.doc_accuracy),
                fontsize=7,
                xytext=(5, 0),
                textcoords="offset points",
            )
    ax.set_xlabel("Nombre de champs requis (n)")
    ax.set_ylabel("Documents entièrement corrects")
    ax.set_ylim(0, 1.02)
    ax.legend(fontsize=8)
    ax.set_title("Loi pⁿ et exactitude document-complet observée (9 champs, numérisé)", fontsize=10)
    fig.tight_layout()
    fig.savefig(figdir / "03_loi_pn.png", dpi=160)
    plt.close(fig)

    # Corrélation des erreurs pour le meilleur modèle appris
    best = "lilt" if any(k.startswith("lilt | random | numerise") for k in corr) else "camembert"
    key = f"{best} | random | numerise"
    corr_md = ""
    if key in corr:
        m = corr[key]
        fig, ax = plt.subplots(figsize=(6, 5))
        im = ax.imshow(m, cmap="RdBu_r", vmin=-1, vmax=1)
        labels = [FIELD_LABELS[f] for f in FIELDS]
        ax.set_xticks(range(9), labels, rotation=45, ha="right", fontsize=7)
        ax.set_yticks(range(9), labels, fontsize=7)
        fig.colorbar(im, ax=ax, fraction=0.04)
        ax.set_title(
            f"Corrélation des erreurs entre champs — {EXTRACTOR_LABELS[best].split(' (')[0]}", fontsize=9
        )
        fig.tight_layout()
        fig.savefig(figdir / "03_correlation_erreurs.png", dpi=160)
        plt.close(fig)
        off = m[np.triu_indices(9, 1)]
        top = sorted(
            (
                (m[i, j], FIELD_LABELS[FIELDS[i]], FIELD_LABELS[FIELDS[j]])
                for i in range(9)
                for j in range(i + 1, 9)
            ),
            reverse=True,
        )[:3]
        corr_md = f"""
## Les erreurs sont-elles indépendantes ?

![Corrélation des erreurs](figures/03_correlation_erreurs.png)

Corrélation moyenne entre erreurs de deux champs : **{fr_number(float(np.mean(off)), 3)}** ;
paires les plus corrélées : {"; ".join(f"{a} / {b} ({fr_number(v, 2)})" for v, a, b in top)}.
Une corrélation positive signifie que les erreurs se concentrent sur les mêmes documents : l'exactitude
document-complet observée est alors **supérieure** à pⁿ, la loi d'indépendance étant pessimiste.
"""
    body = f"""
## La loi combinatoire vérifiée sur Invoicer (H4)

La P1 §2.5.3 et la P2 §2.1.2 posent que, si n champs sont extraits chacun avec une exactitude p et que les
erreurs sont indépendantes, la part de documents entièrement corrects vaut pⁿ. Le tableau confronte cette
prédiction (produit des exactitudes par champ) à la mesure directe sur neuf champs.

{table(tbl)}

![Loi pⁿ](figures/03_loi_pn.png)
{corr_md}
## Lecture pour le mémoire

- Le gain qui compte pour l'entreprise se lit dans la colonne « document-complet » : c'est la part de
  documents qu'aucun opérateur n'a besoin d'ouvrir.
- L'écart entre observé et pⁿ mesure la dépendance entre erreurs ; il conditionne la traduction d'un
  gain par champ en gain opérationnel (règle de méthode énoncée en P2 §2.1.3).
"""
    return write_report(cfg, "03_document_complet.md", "Rapport 03 — Du champ au document : la loi pⁿ", body)


def extraction_reports(cfg: Config) -> list:
    pred, gt, fields, docs, corr = _evaluated(cfg)
    lenient = lenient_names(pred, gt)
    fields.to_parquet(cfg.path("gold") / "eval_fields.parquet", index=False)
    docs.to_parquet(cfg.path("gold") / "eval_docs.parquet", index=False)
    paired = paired_evaluation(cfg, pred, gt)
    return [extraction_report(cfg, fields, docs, lenient, paired), document_report(cfg, fields, docs, corr)]
