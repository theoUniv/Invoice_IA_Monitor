"""Rapport 00 — description du corpus (Partie 3, Ch. 1 : périmètre)."""

from __future__ import annotations

import json

import pandas as pd

from gedbench.config import Config
from gedbench.reporting.markdown import fr_pct, table, write_report

FIELD_LABELS = {
    "invoice_number": "Numéro de facture",
    "issue_date": "Date d'émission",
    "supplier_siret": "SIRET du fournisseur",
    "supplier_vat": "N° de TVA du fournisseur",
    "supplier_name": "Raison sociale du fournisseur",
    "client_name": "Nom du client",
    "total_ht": "Total HT",
    "total_tva": "Montant de TVA",
    "total_ttc": "Total TTC",
}


def corpus_report(cfg: Config):
    bronze = cfg.path("bronze")
    manifest = pd.read_parquet(bronze / "manifest.parquet")
    gt = pd.read_parquet(bronze / "ground_truth.parquet")
    tpls = pd.read_parquet(bronze / "templates.parquet")
    card = json.loads((bronze / "corpus_card.json").read_text())
    df = manifest.merge(
        gt[["doc_id", "siret_valid", "amounts_consistent", "n_items", "vat_rate"]], on="doc_id"
    )

    overview = pd.DataFrame(
        [
            ("Documents", f"{len(df)}"),
            (
                "dont factures / devis",
                f"{(df.doc_type == 'facture').sum()} / {(df.doc_type == 'devis').sum()}",
            ),
            ("Gabarits de mise en page", f"{card['n_templates']}"),
            ("Émetteurs (fournisseurs)", f"{df.supplier_id.nunique()}"),
            ("Champs évalués par document", f"{len(cfg['fields'])}"),
            (
                "SIRET volontairement invalides (clé de Luhn)",
                f"{(~df.siret_valid).sum()} ({fr_pct((~df.siret_valid).mean())})",
            ),
            (
                "Factures dont TTC ≠ HT + TVA",
                f"{(~df.amounts_consistent).sum()} ({fr_pct((~df.amounts_consistent).mean())})",
            ),
            ("Lignes d'articles par document (moyenne)", f"{df.n_items.mean():.1f}".replace(".", ",")),
            ("Volume total des PDF", f"{df.bytes.sum() / 1e6:.1f} Mo".replace(".", ",")),
        ],
        columns=["Indicateur", "Valeur"],
    )

    per_tpl = (
        df.groupby("template_id")
        .agg(
            documents=("doc_id", "count"),
            emetteurs=("supplier_id", "nunique"),
            decoupage_gabarit=("split_template", "first"),
        )
        .reset_index()
        .merge(tpls, on="template_id")
    )
    per_tpl = per_tpl[
        [
            "template_id",
            "documents",
            "emetteurs",
            "decoupage_gabarit",
            "font",
            "supplier_pos",
            "meta_style",
            "table_style",
            "totals_style",
            "date_format",
            "amount_format",
            "number_pattern",
        ]
    ]
    per_tpl.columns = [
        "Gabarit",
        "Docs",
        "Émetteurs",
        "Découpage par gabarit",
        "Police",
        "Bloc émetteur",
        "Numéro/date",
        "Tableau",
        "Totaux",
        "Format de date",
        "Format de montant",
        "Motif du numéro",
    ]

    splits = pd.DataFrame(
        [
            (
                "Aléatoire (gabarits vus)",
                (df.split_random == "train").sum(),
                (df.split_random == "test").sum(),
            ),
            (
                "Par gabarit (gabarits jamais vus)",
                (df.split_template == "train").sum(),
                (df.split_template == "test").sum(),
            ),
        ],
        columns=["Découpage", "Entraînement", "Test"],
    )
    fields = pd.DataFrame([(k, v) for k, v in FIELD_LABELS.items()], columns=["Champ", "Libellé"])
    profiles = pd.DataFrame(
        [(name, json.dumps(p, ensure_ascii=False)) for name, p in cfg["degradation"]["profiles"].items()],
        columns=["Profil", "Paramètres"],
    )

    body = f"""
## Synthèse

Le corpus **SYNTH-FR** est un ensemble de factures et de devis français générés avec une vérité terrain
exacte, conçu pour reproduire les conditions décrites dans les parties 1 et 2 du mémoire : neuf champs à
extraire (P1 §2.5.3), une diversité de maquettes contrôlée (un émetteur = un gabarit, hypothèse de
CloudScan, P2 §1.2.3), et des anomalies injectées que seules des règles déterministes peuvent détecter
(P2 §2.4).

{table(overview)}

## Champs évalués

{table(fields)}

## Gabarits

Chaque gabarit combine une géométrie et des conventions d'écriture différentes. Les gabarits marqués
`test` dans la colonne « Découpage par gabarit » ne sont jamais vus à l'entraînement : ils servent à
mesurer la généralisation à une maquette inconnue.

{table(per_tpl)}

## Découpages entraînement / test

{table(splits)}

## Profils de dégradation

Les dégradations sont recalculées à la volée, de façon déterministe, à partir des PDF de la couche bronze.

{table(profiles)}

## Limites

- Un corpus synthétique est plus régulier qu'un flux réel : les performances absolues mesurées ici sont
  une borne haute. Les **écarts** entre méthodes et entre conditions sont l'objet de la mesure.
- Les documents sont d'une seule page et ne contiennent ni écriture manuscrite ni tampon.
- Les factures sont nativement numériques : le profil `clean_300` correspond à un PDF imprimé puis
  numérisé proprement, cas qui représente environ 45 % des documents numérisés selon l'AIIM (P1 §1.2.1).
"""
    return write_report(cfg, "00_corpus.md", "Rapport 00 — Le corpus SYNTH-FR", body)
