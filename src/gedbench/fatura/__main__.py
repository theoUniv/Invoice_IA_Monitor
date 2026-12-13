"""Point d'entrée : `python -m gedbench.fatura --json-logs <étape>`."""

from __future__ import annotations

import sys

from gedbench import logs


def main(argv: list[str]) -> None:
    args = [a for a in argv if a != "--json-logs"]
    logs.configure(json_output="--json-logs" in argv)
    step, rest = args[0], args[1:]
    from gedbench.config import load_config

    cfg = load_config(None)
    if step == "prepare":
        from gedbench.fatura.data import build_manifest, ocr_all

        ocr_all(build_manifest(cfg.seed))
    elif step == "train":
        from gedbench.fatura.experiment import run_all

        run_all(cfg, models=rest or None)
    elif step == "report":
        from gedbench.fatura.report import write_report

        write_report(cfg)
    else:
        raise SystemExit(f"étape inconnue : {step}")


if __name__ == "__main__":
    main(sys.argv[1:])
