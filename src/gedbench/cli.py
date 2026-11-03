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


if __name__ == "__main__":
    app()
