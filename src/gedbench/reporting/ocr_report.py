"""Rapport 01 — prétraitement, résolution et moteurs de lecture (H1, P2 §1.5.2 et §2.3.1)."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gedbench.config import Config
from gedbench.evaluation.metrics import bootstrap_ci
from gedbench.reporting.corpus_report import FIELD_LABELS
from gedbench.reporting.markdown import fr_number, fr_pct, table, write_report

BIN_LABELS = {"none": "Aucune", "fixed150": "Seuil fixe 150 (Invoicer)", "otsu": "Otsu", "sauvola": "Sauvola"}
PROFILE_LABELS = {
    "clean_300": "Propre 300 dpi",
    "clean_200": "Propre 200 dpi",
    "clean_150": "Propre 150 dpi",
    "scan_300": "Numérisé 300 dpi",
    "scan_150": "Numérisé 150 dpi",
    "photo_300": "Photographié 300 dpi",
}
ENGINE_LABELS = {
    "pdftext": "Couche texte PDF (sans OCR)",
    "tesseract": "Tesseract 5 (fra)",
    "doctr": "docTR (DBNet + CRNN)",
    "easyocr": "EasyOCR (CRAFT + CRNN)",
}


def load_ocr(cfg: Config, experiment: str) -> pd.DataFrame:
    path = cfg.path("silver") / "ocr" / f"experiment={experiment}"
    # Une expérience n'est lisible qu'une fois terminée (marqueur Spark ou écriture locale complète)
    if not ((path / "_SUCCESS").exists() or (path / "part-local.parquet").exists()):
        raise FileNotFoundError(path)
    df = pd.read_parquet(path)
    df = df[df["error"].isna()].copy()
    readable = df["fields_readable"].map(json.loads)
    df["all_readable"] = readable.map(lambda d: all(d.values()))
    df["share_readable"] = readable.map(lambda d: np.mean(list(d.values())))
    for f in FIELD_LABELS:
        df[f"readable_{f}"] = readable.map(lambda d, f=f: d[f])
    return df


def _ci(values, seed) -> str:
    p, lo, hi = bootstrap_ci(np.asarray(values, dtype=float), np.mean, n_resamples=500, seed=seed)
    return f"{fr_pct(p)} [{fr_pct(lo)} ; {fr_pct(hi)}]"


def _heatmap(pivot: pd.DataFrame, title: str, path, fmt=lambda v: f"{100 * v:.0f}") -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    im = ax.imshow(pivot.values, cmap="viridis", vmin=0, vmax=1, aspect="auto")
    ax.set_xticks(
        range(pivot.shape[1]), [BIN_LABELS[c].replace(" (Invoicer)", "\n(Invoicer)") for c in pivot.columns]
    )
    ax.set_yticks(range(pivot.shape[0]), [PROFILE_LABELS[r] for r in pivot.index])
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            v = pivot.values[i, j]
            ax.text(j, i, fmt(v), ha="center", va="center", color="white" if v < 0.6 else "black", fontsize=9)
    ax.set_title(title, fontsize=10)
    fig.colorbar(im, ax=ax, fraction=0.03)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def preprocessing_section(cfg: Config) -> str:
    df = load_ocr(cfg, "preprocessing")
    order_p = [p for p in PROFILE_LABELS if p in set(df.profile)]
    order_b = [b for b in BIN_LABELS if b in set(df.binarization)]
    figdir = cfg.path("reports") / "figures"
    figdir.mkdir(parents=True, exist_ok=True)

    pivot_all = df.pivot_table(index="profile", columns="binarization", values="all_readable").loc[
        order_p, order_b
    ]
    _heatmap(
        pivot_all,
        "Part des documents dont les 9 champs sont lisibles (Tesseract)",
        figdir / "01_lisibilite_pretraitement.png",
    )

    rows = []
    for p in order_p:
        for b in order_b:
            g = df[(df.profile == p) & (df.binarization == b)]
            rows.append(
                {
                    "Condition": PROFILE_LABELS[p],
                    "Binarisation": BIN_LABELS[b],
                    "Pages": len(g),
                    "CER (ordre indépendant)": fr_pct(g.cer_bow.mean(), 2),
                    "Champs lisibles": fr_pct(g.share_readable.mean()),
                    "Documents 9/9 lisibles [IC 95 %]": _ci(g.all_readable, cfg.seed),
                    "s / page": fr_number(g.seconds.mean(), 2),
                }
            )
    detail = pd.DataFrame(rows)

    best = pivot_all.idxmax(axis=1)
    best_rows = []
    for p in order_p:
        b = best[p]
        best_rows.append(
            {
                "Condition": PROFILE_LABELS[p],
                "Meilleure binarisation": BIN_LABELS[b],
                "Documents 9/9 lisibles": fr_pct(pivot_all.loc[p, b]),
                "Avec le seuil fixe d'Invoicer": fr_pct(pivot_all.loc[p, "fixed150"]),
                "Écart (points)": fr_number(100 * (pivot_all.loc[p, b] - pivot_all.loc[p, "fixed150"]), 1),
            }
        )
    best_tbl = pd.DataFrame(best_rows)

    res_rows = []
    for hi, lo in [("clean_300", "clean_150"), ("scan_300", "scan_150")]:
        if hi in pivot_all.index and lo in pivot_all.index:
            for label, a, z in (
                ("meilleure binarisation", pivot_all.loc[hi].max(), pivot_all.loc[lo].max()),
                ("seuil fixe 150 (Invoicer)", pivot_all.loc[hi, "fixed150"], pivot_all.loc[lo, "fixed150"]),
            ):
                res_rows.append(
                    {
                        "Comparaison": f"{PROFILE_LABELS[hi]} → {PROFILE_LABELS[lo]}",
                        "Prétraitement": label,
                        "300 dpi": fr_pct(a),
                        "150 dpi": fr_pct(z),
                        "Perte (points)": fr_number(100 * (a - z), 1),
                    }
                )
    res_tbl = pd.DataFrame(res_rows)

    per_field = (
        df[df.binarization == "fixed150"]
        .groupby("profile")[[f"readable_{f}" for f in FIELD_LABELS]]
        .mean()
        .loc[order_p]
    )
    per_field.columns = [FIELD_LABELS[c.removeprefix("readable_")] for c in per_field.columns]
    per_field.index = [PROFILE_LABELS[p] for p in per_field.index]
    per_field = per_field.map(fr_pct).reset_index(names="Condition (seuil fixe 150)")

    invoicer = pivot_all.loc["clean_200", "fixed150"] if "clean_200" in pivot_all.index else float("nan")
    return f"""
## 1. Prétraitement et résolution (H1)

**Protocole.** {df.doc_id.nunique()} documents tirés à parts égales dans les 12 gabarits, lus par Tesseract 5
(`fra`, `--psm 3`) dans {len(order_p)} conditions de numérisation × {len(order_b)} binarisations, soit
{len(df)} lectures, réparties par Spark. La référence textuelle est la couche texte du PDF d'origine.

Deux mesures complémentaires :
- le **CER indépendant de l'ordre de lecture** (mots triés), pour ne pas pénaliser un moteur qui lit juste
  mais découpe les blocs autrement que la référence ;
- la **lisibilité des champs** : la valeur imprimée de chaque champ figure-t-elle telle quelle dans le texte
  lu ? C'est une borne supérieure de ce qu'un extracteur, quel qu'il soit, pourra retrouver. La mesure qui
  compte est la part de documents dont **les neuf champs** sont lisibles (logique document-complet, P2 §2.1.2).

![Lisibilité selon le prétraitement](figures/01_lisibilite_pretraitement.png)

### Meilleure binarisation par condition, comparée au seuil fixe d'Invoicer

{table(best_tbl)}

La configuration actuelle d'Invoicer (rendu `pdf2image` à 200 dpi, seuil fixe à 150) donne
**{fr_pct(invoicer)}** de documents entièrement lisibles sur un document propre.

### Effet de la résolution

{table(res_tbl)}

### Lisibilité par champ avec le prétraitement d'Invoicer

{table(per_field)}

### Détail complet

{table(detail)}
"""


def engines_section(cfg: Config) -> str:
    try:
        df = load_ocr(cfg, "engines")
    except FileNotFoundError:
        return "\n## 2. Moteurs de lecture\n\n*Expérience `engines` non encore exécutée.*\n"
    rows = []
    for e in [e for e in ENGINE_LABELS if e in set(df.engine)]:
        for p in [p for p in PROFILE_LABELS if p in set(df.profile)]:
            g = df[(df.engine == e) & (df.profile == p)]
            if g.empty:
                continue
            rows.append(
                {
                    "Moteur": ENGINE_LABELS[e],
                    "Condition": "—" if e == "pdftext" else PROFILE_LABELS[p],
                    "Pages": len(g),
                    "CER (ordre indépendant)": fr_pct(g.cer_bow.mean(), 2),
                    "Documents 9/9 lisibles [IC 95 %]": _ci(g.all_readable, cfg.seed),
                    "Confiance moyenne": fr_number(g.mean_conf.mean(), 2),
                    "s / page": fr_number(g.seconds.mean(), 2),
                }
            )
    return f"""
## 2. Moteurs de lecture

**Protocole.** {df.doc_id.nunique()} documents (10 par gabarit), trois conditions, chaque moteur avec son
prétraitement interne (aucune binarisation ajoutée). Temps mesurés sur un MacBook Air M2 (CPU), un
processus par cœur.

{table(pd.DataFrame(rows))}
"""


def ocr_report(cfg: Config):
    body = (
        preprocessing_section(cfg)
        + engines_section(cfg)
        + """
## Lecture pour le mémoire

- Le chiffre utile n'est pas le CER moyen mais la part de documents dont tous les champs sont lisibles :
  quelques caractères faux suffisent à rendre un document inexploitable.
- Les écarts entre binarisations sont faibles sur un document propre et deviennent décisifs dès que
  l'éclairage n'est pas uniforme : c'est la situation pour laquelle Sauvola a été conçu (P2 §1.5.2).
- Le corpus est synthétique : les niveaux absolus sont optimistes, les écarts entre conditions sont l'objet
  de la mesure.
"""
    )
    return write_report(
        cfg, "01_ocr_pretraitement.md", "Rapport 01 — Lecture : prétraitement, résolution, moteurs", body
    )
