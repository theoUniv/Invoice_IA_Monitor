"""Aiguillage des rapports."""

from __future__ import annotations

from pathlib import Path

from gedbench.config import Config


def build(cfg: Config, name: str) -> list[Path]:
    out = []
    if name in ("corpus", "all"):
        from gedbench.reporting.corpus_report import corpus_report

        out.append(corpus_report(cfg))
    if name in ("ocr", "all"):
        from gedbench.reporting.ocr_report import ocr_report

        out.append(ocr_report(cfg))
    if name in ("extraction", "all"):
        from gedbench.reporting.extraction_report import extraction_reports

        out += extraction_reports(cfg)
    if name in ("calibration", "all"):
        from gedbench.reporting.calibration_report import calibration_report

        out.append(calibration_report(cfg))
    if name in ("couts", "all"):
        from gedbench.reporting.cost_report import cost_report

        out.append(cost_report(cfg))
    return out
