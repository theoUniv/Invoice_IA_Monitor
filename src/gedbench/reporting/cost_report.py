"""Rapport 05 — débit et coût par page (H6, P2 §1.4)."""

from __future__ import annotations

import json

import pandas as pd

from gedbench.config import Config
from gedbench.reporting.markdown import fr_number, table, write_report
from gedbench.reporting.ocr_report import ENGINE_LABELS, load_ocr


def _runs(cfg: Config) -> dict:
    out = {}
    for p in (cfg.path("silver") / "ocr" / "_runs").glob("*.json"):
        out[p.stem] = json.loads(p.read_text())
    return out


def cost_report(cfg: Config):
    c = cfg["cost"]
    cores = 8
    rows = []
    for exp in ("engines", "preprocessing", "production"):
        try:
            df = load_ocr(cfg, exp)
        except FileNotFoundError:
            continue
        for (engine, profile), g in df.groupby(["engine", "profile"]):
            if engine == "pdftext" and any(r["Étape"].startswith(ENGINE_LABELS["pdftext"]) for r in rows):
                continue
            s = float(g.seconds.median())
            rows.append(
                {
                    "Étape": ENGINE_LABELS[engine] + ("" if engine == "pdftext" else f" — {profile}"),
                    "Expérience": exp,
                    "s / page (1 cœur, médiane)": s,
                }
            )
    ocr = pd.DataFrame(rows).drop_duplicates("Étape")

    ext_rows = []
    ext_dir = cfg.path("gold") / "extractions"
    for p in sorted(ext_dir.glob("*.parquet")) if ext_dir.exists() else []:
        df = pd.read_parquet(p)
        if "seconds" in df:
            ext_rows.append(
                {
                    "Étape": f"Extraction — {p.stem}",
                    "Expérience": "extraction",
                    "s / page (1 cœur, médiane)": float(df.seconds.median()),
                }
            )
    steps = pd.concat([ocr, pd.DataFrame(ext_rows)], ignore_index=True)

    def per_million(sec):
        hours = sec * 1e6 / 3600 / cores  # machine entière, cœurs en parallèle
        energy = hours * c["machine_power_watts"] / 1000 * c["electricity_eur_per_kwh"]
        cloud = hours * c["cloud_eur_per_hour"]
        return hours, energy, cloud

    tbl = []
    for r in steps.itertuples():
        sec = r[3]
        hours, energy, cloud = per_million(sec)
        tbl.append(
            {
                "Étape": r.Étape,
                "s / page": fr_number(sec, 3),
                "Pages / heure (8 cœurs)": f"{int(3600 * cores / max(sec, 1e-6)):,}".replace(",", " "),
                "Heures machine / M pages": fr_number(hours, 1),
                "€ / M pages (électricité)": fr_number(energy, 2),
                "€ / M pages (cloud)": fr_number(cloud, 0),
            }
        )
    lo, hi = c["manual_minutes_per_document"]
    manual = [m / 60 * c["operator_eur_per_hour"] * 1e6 for m in (lo, hi)]
    runs = _runs(cfg)
    runs_tbl = pd.DataFrame(
        [
            {
                "Expérience": k,
                "Lectures": v["tasks"],
                "Durée murale (s)": fr_number(v["wall_seconds"], 0),
                "Pages / s mesurées": fr_number(v["pages_per_second"], 2),
                "Cœurs": v["cores"],
                "Exécuteur": v["runner"],
            }
            for k, v in runs.items()
        ]
    )
    body = f"""
## Débit mesuré

Machine : {c["machine"]}. Temps par page mesurés tâche par tâche (un processus par cœur), médiane.
Les conversions supposent les {cores} cœurs occupés en parallèle.

{table(pd.DataFrame(tbl))}

### Exécutions Spark complètes

{table(runs_tbl) if len(runs_tbl) else "*Aucune exécution enregistrée.*"}

## Ordres de grandeur

- Traitement manuel (P1 §2.1.1, {lo} à {hi} minutes par document, {c["operator_eur_per_hour"]} €/h chargés) :
  **{fr_number(manual[0] / 1e6, 2)} à {fr_number(manual[1] / 1e6, 2)} € par document**, soit
  {fr_number(manual[0] / 1e6, 0)} à {fr_number(manual[1] / 1e6, 0)} millions d'euros par million de pages.
- Référence publiée (P2 §1.4, olmOCR) : 190 $ par million de pages sur GPU L40S ou H100.

## Hypothèses (à sourcer avant citation)

| Paramètre | Valeur |
|---|---|
| Consommation machine sous charge | {c["machine_power_watts"]} W |
| Prix de l'électricité | {fr_number(c["electricity_eur_per_kwh"], 2)} €/kWh |
| Instance cloud équivalente | {fr_number(c["cloud_eur_per_hour"], 2)} €/h |
| Coût horaire opérateur | {c["operator_eur_per_hour"]} €/h |

## Lecture pour le mémoire

Le coût de calcul d'une chaîne locale est de plusieurs ordres de grandeur inférieur au coût humain : le
poste de coût qui reste est la reprise manuelle des documents non automatisés (rapport 04). C'est la
traduction, sur Invoicer, du déplacement du coût décrit en P2 §1.4 : d'un coût humain récurrent vers un coût
fixe d'entraînement, ici mesuré dans la colonne `fit_seconds` des extractions.
"""
    return write_report(cfg, "05_couts.md", "Rapport 05 — Débit et coût par page", body)
