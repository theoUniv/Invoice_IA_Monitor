"""Construction du corpus SYNTH-FR dans la couche bronze.

Sorties (toutes déterministes pour une graine donnée) :
- `bronze/pdf/<doc_id>.pdf`                 documents nativement numériques
- `bronze/ground_truth.parquet`              vérité terrain : valeurs imprimées, valeurs canoniques, boîtes
- `bronze/manifest.parquet`                  empreinte SHA-256, gabarit, émetteur, découpages
- `bronze/referential_{suppliers,clients}.parquet`, `bronze/templates.parquet`
- `bronze/corpus_card.json`                  fiche du corpus (configuration, empreintes, effectifs)
"""

from __future__ import annotations

import hashlib
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from gedbench.config import Config, git_revision
from gedbench.corpus.referential import build_referential
from gedbench.corpus.render import render_document
from gedbench.corpus.templates import build_templates
from gedbench.logs import get_logger
from gedbench.validation.rules import amounts_consistent, siret_valid

log = get_logger(__name__)

GENERATOR_VERSION = "1.0"

ITEMS = [
    "Prestation de conseil",
    "Développement logiciel",
    "Maintenance annuelle",
    "Licence logicielle",
    "Formation équipe",
    "Audit de sécurité",
    "Hébergement serveur",
    "Support technique",
    "Fournitures de bureau",
    "Ramettes de papier A4",
    "Cartouches d'encre",
    "Câbles réseau",
    "Écran 27 pouces",
    "Ordinateur portable",
    "Location de véhicule",
    "Transport de marchandises",
    "Nettoyage des locaux",
    "Traduction de documents",
    "Conception graphique",
    "Rédaction de contenu",
    "Installation électrique",
    "Réparation plomberie",
    "Matériaux de construction",
    "Peinture façade",
    "Repas d'affaires",
    "Frais de déplacement",
    "Abonnement mensuel",
    "Gestion de paie",
]
PAYMENT_TERMS = [
    "Paiement à 30 jours fin de mois. Pénalités de retard : 3 fois le taux d'intérêt légal.",
    "Règlement par virement à réception. Indemnité forfaitaire pour frais de recouvrement : 40 €.",
    "Conditions de paiement : 45 jours date de facture. Pas d'escompte pour paiement anticipé.",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _corrupt_siret(siret: str, rng: random.Random) -> str:
    """Change le dernier chiffre : le SIRET devient invalide au sens de Luhn."""
    last = int(siret[-1])
    return siret[:-1] + str((last + rng.randint(1, 9)) % 10)


def make_document(i: int, supplier, client, tpl, cfg: Config, rng: random.Random) -> tuple[dict, dict]:
    """Renvoie (valeurs formatées pour le rendu, vérité terrain canonique)."""
    c = cfg["corpus"]
    doc_type = rng.choices(list(c["doc_type_weights"]), weights=list(c["doc_type_weights"].values()))[0]
    issue = date(2023, 1, 1) + timedelta(days=rng.randint(0, 3 * 365))
    vat_rate = rng.choice(c["vat_rates"])
    n_items = rng.randint(1, 8)

    items, total_ht = [], 0
    for _ in range(n_items):
        qty = rng.randint(1, 20)
        unit = rng.randint(500, 200_000)  # centimes
        line = qty * unit
        total_ht += line
        items.append(
            {
                "description": rng.choice(ITEMS),
                "quantity": qty,
                "unit_price": tpl.fmt_amount(unit),
                "vat_rate": f"{vat_rate * 100:g} %".replace(".", ","),
                "total": tpl.fmt_amount(line),
            }
        )
    total_tva = round(total_ht * vat_rate)
    total_ttc = total_ht + total_tva
    arithmetic_error = rng.random() < c["arithmetic_error_rate"]
    if arithmetic_error:  # erreur d'émetteur : le TTC imprimé ne vaut pas HT + TVA
        total_ttc += rng.choice([-1, 1]) * rng.randint(100, 5000)

    siret = supplier.siret
    if rng.random() < c["invalid_siret_rate"]:
        siret = _corrupt_siret(siret, rng)
    seq = rng.randint(1, 99_999)
    number = tpl.fmt_number(issue, seq, doc_type == "devis")

    printed = {
        "doc_type": doc_type,
        "invoice_number": number,
        "issue_date": tpl.fmt_date(issue),
        "supplier": {
            "name": supplier.name,
            "street": supplier.street,
            "postcode": supplier.postcode,
            "city": supplier.city,
            "siret": tpl.fmt_siret(siret),
            "vat": tpl.fmt_vat(supplier.vat),
        },
        "client": {
            "name": client.name,
            "street": client.street,
            "postcode": client.postcode,
            "city": client.city,
        },
        "items": items,
        "total_ht": tpl.fmt_amount(total_ht),
        "total_tva": tpl.fmt_amount(total_tva),
        "total_ttc": tpl.fmt_amount(total_ttc),
        "payment_terms": rng.choice(PAYMENT_TERMS),
    }
    truth = {
        "doc_id": f"DOC{i:05d}",
        "doc_type": doc_type,
        "template_id": tpl.template_id,
        "supplier_id": supplier.company_id,
        "client_id": client.company_id,
        # Valeurs canoniques (comparées après normalisation)
        "invoice_number": number,
        "issue_date": issue.isoformat(),
        "supplier_siret": siret,
        "supplier_vat": supplier.vat,
        "supplier_name": supplier.name,
        "client_name": client.name,
        "total_ht": total_ht / 100,
        "total_tva": total_tva / 100,
        "total_ttc": total_ttc / 100,
        # Valeurs telles qu'imprimées (comparaison stricte)
        "printed": json.dumps(
            {k: printed[k] for k in ("invoice_number", "issue_date", "total_ht", "total_tva", "total_ttc")}
            | {
                "supplier_siret": printed["supplier"]["siret"],
                "supplier_vat": printed["supplier"]["vat"],
                "supplier_name": supplier.name,
                "client_name": client.name,
            },
            ensure_ascii=False,
        ),
        "vat_rate": vat_rate,
        "n_items": n_items,
        # Étiquettes de contrôle : ce que les règles déterministes doivent détecter
        "siret_valid": siret_valid(siret),
        "amounts_consistent": amounts_consistent(total_ht / 100, total_tva / 100, total_ttc / 100),
        "injected_arithmetic_error": arithmetic_error,
    }
    return printed, truth


def assign_splits(manifest: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    rng = random.Random(cfg.seed + 1)
    frac = cfg["splits"]["test_fraction"]
    held = set(cfg["splits"]["held_out_templates"])
    ids = sorted(manifest["doc_id"])
    rng.shuffle(ids)
    test_random = set(ids[: int(len(ids) * frac)])
    manifest["split_random"] = manifest["doc_id"].map(lambda d: "test" if d in test_random else "train")
    manifest["split_template"] = manifest["template_id"].map(lambda t: "test" if t in held else "train")
    return manifest


def build_corpus(cfg: Config, n_documents: int | None = None) -> Path:
    c = cfg["corpus"]
    n = n_documents or c["n_documents"]
    bronze = cfg.path("bronze")
    pdf_dir = bronze / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)

    templates = build_templates(c["n_templates"])
    suppliers, clients = build_referential(c["n_suppliers"], c["n_clients"], c["n_templates"], cfg.seed)
    rng = random.Random(cfg.seed)

    truths, rows = [], []
    for i in range(n):
        supplier = suppliers[rng.randrange(len(suppliers))]
        client = clients[rng.randrange(len(clients))]
        tpl = templates[supplier.template_id]
        printed, truth = make_document(i, supplier, client, tpl, cfg, rng)
        path = pdf_dir / f"{truth['doc_id']}.pdf"
        boxes = render_document(printed, tpl, path)
        missing = set(cfg["fields"]) - set(boxes)
        if missing:
            raise RuntimeError(f"{truth['doc_id']}: boîtes manquantes pour {sorted(missing)}")
        truth["boxes"] = json.dumps(boxes)
        truths.append(truth)
        rows.append(
            {
                "doc_id": truth["doc_id"],
                "path": str(path.relative_to(bronze)),
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
                "template_id": tpl.template_id,
                "supplier_id": supplier.company_id,
                "doc_type": truth["doc_type"],
                "source": "SYNTH-FR",
            }
        )
        if (i + 1) % 250 == 0:
            log.info("corpus.progress", generated=i + 1, total=n)

    manifest = assign_splits(pd.DataFrame(rows), cfg)
    from gedbench.quality.contracts import validate_bronze

    validate_bronze(manifest)
    gt = pd.DataFrame(truths)
    manifest.to_parquet(bronze / "manifest.parquet", index=False)
    gt.to_parquet(bronze / "ground_truth.parquet", index=False)
    pd.DataFrame([s.as_dict() for s in suppliers]).to_parquet(
        bronze / "referential_suppliers.parquet", index=False
    )
    pd.DataFrame([s.as_dict() for s in clients]).to_parquet(
        bronze / "referential_clients.parquet", index=False
    )
    pd.DataFrame([t.as_dict() for t in templates]).to_parquet(bronze / "templates.parquet", index=False)

    corpus_hash = hashlib.sha256("".join(sorted(manifest["sha256"])).encode()).hexdigest()[:16]
    card = {
        "name": "SYNTH-FR",
        "generator_version": GENERATOR_VERSION,
        "git": git_revision(),
        "config_fingerprint": cfg.fingerprint,
        "seed": cfg.seed,
        "corpus_sha256": corpus_hash,
        "n_documents": n,
        "n_templates": len(templates),
        "n_suppliers": len(suppliers),
        "n_clients": len(clients),
        "invalid_siret": int((~gt["siret_valid"]).sum()),
        "arithmetic_errors": int(gt["injected_arithmetic_error"].sum()),
    }
    (bronze / "corpus_card.json").write_text(json.dumps(card, indent=2, ensure_ascii=False))
    log.info("corpus.done", **card)
    return bronze
