"""Écriture des rapports `.md` repris dans le mémoire.

Chaque rapport commence par un bloc de provenance (commit, empreinte de configuration et
de corpus, date) : un chiffre cité dans le mémoire doit pouvoir être rejoué à l'identique.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from gedbench.config import Config, git_revision


def fr_number(x: float, digits: int = 3) -> str:
    """Nombre au format français (virgule décimale), comme dans le mémoire."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{x:.{digits}f}".replace(".", ",")


def fr_pct(x: float, digits: int = 1) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "—"
    return f"{100 * x:.{digits}f} %".replace(".", ",")


def table(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False)


def provenance(cfg: Config, extra: dict | None = None) -> str:
    card_path = cfg.path("bronze") / "corpus_card.json"
    card = json.loads(card_path.read_text()) if card_path.exists() else {}
    rows = {
        "Généré le": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "Commit": git_revision(),
        "Empreinte de configuration": cfg.fingerprint,
        "Graine": cfg.seed,
        "Corpus": f"{card.get('name', '?')} — empreinte {card.get('corpus_sha256', '?')}",
    } | (extra or {})
    lines = ["> **Provenance**  ", *[f"> {k} : `{v}`  " for k, v in rows.items()]]
    return "\n".join(lines)


def write_report(cfg: Config, name: str, title: str, body: str, extra: dict | None = None) -> Path:
    out = cfg.path("reports") / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"# {title}\n\n{provenance(cfg, extra)}\n\n{body.strip()}\n", encoding="utf-8")
    return out
