# Rapports de benchmark — correspondance avec le mémoire

Chaque rapport est régénéré par `uv run gedbench report <nom>` et commence par un bloc de provenance
(commit, empreinte de configuration et de corpus). Les figures sont dans `figures/`.

| Rapport | Hypothèse | Partie 3 du mémoire | Passages des Parties 1–2 qu'il vérifie |
|---|---|---|---|
| [`00_corpus.md`](00_corpus.md) | — | Ch. 1 — périmètre et jeu de données | P1 §1.2 (nature structurelle), P1 §2.5.3 (neuf champs), P2 §2.2 (aucun corpus français) |
| [`01_ocr_pretraitement.md`](01_ocr_pretraitement.md) | H1 | Ch. 3 — évaluation (lecture) | P2 §1.5.2 (binarisation, résolution), P2 §2.3.1 (gain marginal sur l'imprimé propre) |
| [`02_extraction.md`](02_extraction.md) | H2, H3 | Ch. 3 — évaluation (extraction) | P2 §1.2.1 (spaCy vs règles), P2 §1.2.3 (gabarits jamais vus), P2 §1.1.3 (verrou du gabarit) |
| [`03_document_complet.md`](03_document_complet.md) | H4 | Ch. 3 — du champ au document | P1 §2.5.3, P2 §2.1.2 (loi pⁿ) |
| [`04_calibration_routage.md`](04_calibration_routage.md) | H5 | Ch. 2 et 3 — chaîne hybride | P2 §2.4 (calibration), conclusion de la P2 (modèle + règles) |
| [`05_couts.md`](05_couts.md) | H6 | Ch. 3 — coûts | P2 §1.4 (coût marginal par page) |
| [`SYNTHESE.md`](SYNTHESE.md) | H1–H6 | Ch. 3 et bilan | Verdicts, nuances à écrire, limites |
