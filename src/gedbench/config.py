"""Chargement de la configuration et empreinte de reproductibilité."""

from __future__ import annotations

import hashlib
import json
import random
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "configs" / "default.yaml"


@dataclass(frozen=True)
class Config:
    raw: dict[str, Any]
    source: Path

    def __getitem__(self, key: str) -> Any:
        return self.raw[key]

    def path(self, name: str) -> Path:
        p = Path(self.raw["paths"][name])
        return p if p.is_absolute() else ROOT / p

    @property
    def seed(self) -> int:
        return int(self.raw["seed"])

    @property
    def fingerprint(self) -> str:
        """Empreinte courte de la configuration, citée dans chaque rapport."""
        canonical = json.dumps(self.raw, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode()).hexdigest()[:12]


def load_config(path: str | Path | None = None) -> Config:
    source = Path(path) if path else DEFAULT_CONFIG
    with source.open(encoding="utf-8") as f:
        return Config(raw=yaml.safe_load(f), source=source)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:  # torch est optionnel
        import torch

        torch.manual_seed(seed)
    except ImportError:
        pass


def git_revision() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        )
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", ".", ":!reports"], cwd=ROOT, capture_output=True, text=True
        )
        return out.stdout.strip() + ("-dirty" if dirty.stdout.strip() else "")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"
