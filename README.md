# gedbench — Banc d'essai des gains de l'IA sur la GED

Support expérimental de la **Partie 3** du mémoire *« L'intelligence artificielle au service du traitement
documentaire au sein d'un système de Gestion Électronique des Documents »* (M2 IPSSI), cas d'étude **Invoicer**.

Le projet mesure, sur un corpus de factures françaises à vérité terrain connue, ce que l'apprentissage
apporte par rapport à une chaîne à règles (la chaîne actuelle d'Invoicer), et ce qu'une chaîne **hybride**
(modèle pour la couverture, règles pour le contrôle) permet d'automatiser sans intervention humaine.

- Cadrage, architecture, plan de travail, avancement : [`PILOTAGE.md`](PILOTAGE.md)
- Rapports de benchmark, rédigés pour être repris dans le mémoire : [`reports/`](reports/)
- Règles de contribution et git flow : [`CONTRIBUTING.md`](CONTRIBUTING.md)

## Démarrage

Prérequis : macOS ou Linux, [uv](https://docs.astral.sh/uv/), Tesseract avec le pack `fra`, poppler, Java 17+ (pour Spark).

```bash
make install        # environnement verrouillé (uv.lock), dépendances de base + dev
make test           # tests unitaires
make corpus         # génère le corpus SYNTH-FR (bronze)
make bench          # rejoue tous les benchmarks et régénère reports/
```

## Architecture en une phrase

Bronze (documents bruts + manifeste haché) → Silver (texte OCR et boîtes, Parquet) → Gold (champs extraits,
scores, contrôles, décision de routage), traitement par Spark, orchestration Airflow, contrats de qualité
pandera à chaque frontière, suivi des runs dans MLflow. Détails dans `PILOTAGE.md` §6.
