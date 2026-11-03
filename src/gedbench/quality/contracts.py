"""Contrats de qualité aux frontières de couches (pandera).

Principe : une ligne non conforme n'est ni corrigée ni supprimée en silence ; elle est
écrite en quarantaine avec la raison du rejet, et comptée dans les journaux du run.
"""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa

from gedbench.config import Config

BRONZE_MANIFEST = pa.DataFrameSchema(
    {
        "doc_id": pa.Column(str, unique=True, checks=pa.Check.str_matches(r"^DOC\d{5}$")),
        "sha256": pa.Column(str, checks=pa.Check.str_length(64, 64)),
        "bytes": pa.Column(int, checks=pa.Check.gt(0)),
        "template_id": pa.Column(int, checks=pa.Check.ge(0)),
        "split_random": pa.Column(str, checks=pa.Check.isin(["train", "test"])),
        "split_template": pa.Column(str, checks=pa.Check.isin(["train", "test"])),
    },
    strict=False,
)

SILVER_OCR = pa.DataFrameSchema(
    {
        "doc_id": pa.Column(str),
        "engine": pa.Column(str),
        "profile": pa.Column(str),
        "binarization": pa.Column(str),
        "text": pa.Column(str, nullable=False),
        "cer": pa.Column(float, checks=pa.Check.ge(0)),
        "seconds": pa.Column(float, checks=pa.Check.gt(0)),
    },
    strict=False,
)


def validate_bronze(manifest: pd.DataFrame) -> pd.DataFrame:
    return BRONZE_MANIFEST.validate(manifest, lazy=True)


def quarantine_ocr(cfg: Config, experiment: str, df: pd.DataFrame) -> int:
    """Valide la sortie OCR ; écrit les lignes rejetées en quarantaine ; renvoie leur nombre."""
    bad = df[df["error"].notna()].assign(reason=lambda d: d["error"])
    ok = df[df["error"].isna()]
    try:
        SILVER_OCR.validate(ok, lazy=True)
    except pa.errors.SchemaErrors as exc:
        idx = exc.failure_cases["index"].dropna().unique()
        bad = pd.concat([bad, ok.loc[ok.index.isin(idx)].assign(reason="contrat SILVER_OCR")])
    if len(bad):
        out = cfg.path("quarantine") / "ocr" / f"{experiment}.parquet"
        out.parent.mkdir(parents=True, exist_ok=True)
        bad.to_parquet(out, index=False)
    return len(bad)
