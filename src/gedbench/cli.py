"""Point d'entrée en ligne de commande : `gedbench <étape>`."""

from __future__ import annotations

import typer

from gedbench import logs
from gedbench.config import load_config, seed_everything

app = typer.Typer(no_args_is_help=True, help="Banc d'essai IA pour la GED (Partie 3 du mémoire).")


@app.callback()
def main(json_logs: bool = typer.Option(False, help="Journaux au format JSON")) -> None:
    logs.configure(json_output=json_logs)


@app.command()
def info(config: str = typer.Option(None, help="Fichier de configuration")) -> None:
    """Affiche la configuration résolue et son empreinte."""
    cfg = load_config(config)
    typer.echo(f"config: {cfg.source}  empreinte: {cfg.fingerprint}  graine: {cfg.seed}")


@app.command()
def corpus(
    config: str = typer.Option(None), n: int = typer.Option(None, help="Surcharge du nombre de documents")
) -> None:
    """Génère le corpus SYNTH-FR dans la couche bronze."""
    from gedbench.corpus.build import build_corpus

    cfg = load_config(config)
    seed_everything(cfg.seed)
    build_corpus(cfg, n_documents=n)
    from gedbench.reporting.corpus_report import corpus_report

    typer.echo(f"rapport : {corpus_report(cfg)}")


@app.command()
def ocr(
    experiment: str = typer.Argument(..., help="Nom d'une expérience de `ocr_experiments`"),
    config: str = typer.Option(None),
    runner: str = typer.Option("spark", help="spark | local"),
    cores: int = typer.Option(None, help="Nombre de cœurs (défaut : tous)"),
) -> None:
    """Étape bronze → silver : lecture des documents selon une expérience."""
    from gedbench.pipeline.ocr_stage import run_experiment

    cfg = load_config(config)
    seed_everything(cfg.seed)
    out = run_experiment(cfg, experiment, cfg["ocr_experiments"][experiment], runner=runner, cores=cores)
    typer.echo(f"silver : {out}")


@app.command()
def extract(
    extractors: list[str] = typer.Argument(
        ..., help="invoicer, invoicer_silver, rules, lad_gabarits, spacy_sm, spacy_lg, camembert, lilt"
    ),
    config: str = typer.Option(None),
    split: list[str] = typer.Option(None, help="random | template (défaut : les deux)"),
    retrain: bool = typer.Option(False, help="Réentraîne les modèles même s'ils existent"),
) -> None:
    """Étape silver → gold : extraction des champs par une ou plusieurs méthodes."""
    from gedbench.pipeline.extract_stage import run_extractor

    cfg = load_config(config)
    for name in extractors:
        seed_everything(cfg.seed)
        run_extractor(cfg, name, split or None, reuse_models=not retrain)


@app.command()
def report(
    name: str = typer.Argument(..., help="corpus | ocr | extraction | calibration | couts | all"),
    config: str = typer.Option(None),
) -> None:
    """Régénère un rapport `.md` à partir des couches silver et gold."""
    from gedbench.reporting import build

    cfg = load_config(config)
    for path in build.build(cfg, name):
        typer.echo(f"rapport : {path}")


if __name__ == "__main__":
    app()
