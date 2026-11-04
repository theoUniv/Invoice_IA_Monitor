# PILOTAGE — Banc d'essai IA pour la GED (support de la Partie 3 du mémoire)

> Document de pilotage. Il fixe le cadrage, l'architecture, le plan de travail et l'avancement.
> Il est mis à jour à chaque étape. Statut actuel : **benchmarks H1–H6 terminés le 2026-11-04 ; voir `reports/SYNTHESE.md`. Restent : REEL-FR, déploiement Airflow, lot L7.**

---

## 1. Objet

Mémoire : *L'intelligence artificielle au service du traitement documentaire au sein d'un système de GED.*
Problématique : *Comment l'IA peut-elle améliorer l'automatisation du traitement documentaire au sein d'une GED ?*

Ce dépôt est le **support expérimental de la Partie 3** (« Cas d'étude pratique – Analyse de l'application Invoicer »),
dont il doit alimenter les trois chapitres :

| Chapitre du mémoire | Ce que ce projet produit |
|---|---|
| Ch. 1 — Présentation du projet applicatif et périmètre | Audit de la chaîne Invoicer actuelle (§3), périmètre des documents et des champs (§4) |
| Ch. 2 — Implémentation et intégration du pipeline | Pipeline big data reproductible (§6), intégrable à Invoicer |
| Ch. 3 — Évaluation des performances et résultats | Rapports de benchmark `reports/*.md`, rédigés pour être repris tels quels |

Ce projet ne remplace pas Invoicer : il **mesure** sa chaîne actuelle (qui sert de référence « LAD/règles »)
et la compare à des modèles appris, puis à une chaîne **hybride** (modèle pour la couverture, règles pour le contrôle),
qui est la thèse annoncée en conclusion de la Partie 2.

## 2. Hypothèses à tester (engagements pris dans les Parties 1 et 2)

Chaque hypothèse renvoie au passage du mémoire qui annonce sa vérification en Partie 3.

| Id | Hypothèse | Ancrage dans le mémoire | Mesure |
|---|---|---|---|
| H1 | Le prétraitement d'image pèse autant que le choix du moteur. Le seuil fixe d'Invoicer (150) est sous-optimal face à Otsu et Sauvola, et la résolution 150 dpi dégrade nettement par rapport à 300 dpi. | P2 §1.5.2 (« la troisième partie mesure l'ampleur de cet effet sur un cas réel ») | CER, WER, exactitude par champ, par niveau de dégradation |
| H2 | Les scores annoncés de spaCy (F1 81–84 sur WikiNER) ne se transposent pas aux factures ; une règle explicite de quelques lignes fait mieux. | P2 §1.5.3 | F1 par champ (raison sociale, client) : spaCy sm / lg vs regex |
| H3 | Le gain de l'apprentissage est un gain de **couverture** : sur des gabarits jamais vus, un modèle « mise en page » se dégrade de quelques points, alors qu'une chaîne à gabarits ne produit rien. | P2 §1.2.3 (protocole CloudScan) | F1 par champ en découpage aléatoire vs découpage par gabarit / émetteur |
| H4 | L'exactitude document-complet est bien inférieure à l'exactitude par champ, et suit approximativement pⁿ. | P1 §2.5.3, P2 §2.1.2 | Exactitude document-complet observée vs pⁿ prédit ; test d'indépendance des erreurs |
| H5 | Les modèles appris sont mal calibrés ; les contrôles déterministes (HT + TVA = TTC, clé de Luhn du SIRET, cohérence n° TVA / SIREN) permettent un routage automatique plus sûr. | P2 §2.4 et conclusion | ECE, diagramme de fiabilité, taux de traitement sans intervention à précision cible (ex. 99 %) |
| H6 | Le coût marginal par page d'un modèle local est faible et mesurable. | P2 §1.4 (olmOCR) | Pages/s, latence p50/p95, coût estimé par million de pages sur la machine de test |
| H7 *(option)* | La classification automatique (RAD) et la recherche sémantique réduisent le coût de la recherche d'information et la dégradation des métadonnées. | P1 §2.1.3 et §2.4 | Exactitude / F1 macro de classification ; nDCG@10, MRR, Recall@k en recherche |

## 3. Point de départ : la chaîne Invoicer (contextualisée via CodeGraph)

Dépôt : `~/Dev/M2_IPSSI/hackathon/Invoicer` (indexé par CodeGraph v1.6.2 : 116 fichiers, 1 036 symboles).

- **Orchestration** : Airflow (`airflow-dags/ocr_service_dag.py`, `ocr_service_turbo_dag.py`), déclenché par l'API Node (`backend/src/lib/airflow.js` → `triggerOcrPipeline`).
- **Stockage** : MinIO en couches `raw` → `silver` (logique médaillon déjà amorcée), MySQL via Prisma.
- **OCR** (`backend/ocr_service/ocr_pipeline.py`) : `pdf2image` → niveaux de gris → **seuil global fixe à 150** → Tesseract `fra`. Résolution par défaut de `pdf2image` (200 dpi).
- **Extraction** (`ocr_processor.py`, `pipeline_processor.py`) : spaCy `fr_core_news_sm` pour la raison sociale (premier `ORG`), regex pour le reste ; un seul contrôle arithmétique (HT + TVA ≈ TTC, tolérance 0,05).
- **Données** : 50 factures/devis synthétiques générés par `generate_documents.py` (Faker `fr_FR`, FPDF), **un seul gabarit** ; `generate_noisy_scans.py` (rotation ±3°, flou) non branché sur les PDF.
- **Constats** (doc. d'architecture existant) : API en lecture non authentifiée, élévation admin via `roleId`, vérification SIRET circulaire, ni tests ni CI.

Conséquence : la chaîne Invoicer est exactement la « chaîne à règles » que la Partie 2 décrit. Elle devient la **référence (baseline)** de tous les benchmarks.

## 4. Périmètre documentaire et vérité terrain

### 4.1 Champs évalués (les neuf champs de la P1 §2.5.3)

`invoice_number`, `issue_date`, `supplier_siret`, `supplier_vat`, `supplier_name`, `client_name`, `total_ht`, `total_tva`, `total_ttc`.
Normalisation avant comparaison : dates ISO, montants en centimes, identifiants sans espaces, noms en casse et accents normalisés (et une variante « stricte » sans normalisation).

### 4.2 Corpus (proposition, à valider — décision D3)

| Jeu | Contenu | Rôle |
|---|---|---|
| **SYNTH-FR** | ~2 000 factures et devis français générés, **12 gabarits** de mise en page, ~150 émetteurs, SIRET valides (Luhn) et une part volontairement invalide ; vérité terrain par construction | H1–H6, entraînement des modèles appris |
| **SYNTH-FR-DEG** | Les mêmes, dégradés de façon contrôlée : 150/200/300 dpi, rotation, flou, bruit, compression JPEG, éclairage non uniforme (simulation photo) | H1, robustesse |
| **REEL-FR** *(si fourni)* | 30 à 60 vraies factures anonymisées, annotées à la main | Validation externe : contrôle que les conclusions tiennent hors synthétique |
| **SROIE** *(option)* | Reçus publics anglophones (ICDAR 2019) | Ancrage aux scores publiés, cité en P2 §2.2 |

Limite à assumer dans le mémoire : un corpus synthétique surestime les performances ; c'est la raison d'être de REEL-FR.

## 5. Modèles comparés (proposition, à valider — décision D2)

| Tâche | Candidats | Rôle dans l'argumentation |
|---|---|---|
| Lecture (OCR) | Couche texte PDF native (aucun OCR) · Tesseract 5 `fra` (référence Invoicer) · docTR · EasyOCR · PaddleOCR (PP-OCR latin) | Gain marginal sur l'imprimé propre (P2 §2.3.1), poids du prétraitement (H1), cas « nativement numérique » (AIIM, P1 §1.2.1) |
| Prétraitement | Seuil fixe 150 (Invoicer) · Otsu · Sauvola · aucun | H1 |
| Extraction | Regex Invoicer (référence) · regex durcies + contrôles · spaCy `sm` / `lg` · CamemBERT (texte seul, ajusté) · LayoutLMv3-base ou LiLT (texte + position, ajustés) · *option* Donut (sans OCR) | H2, H3, H4 ; LiLT fait écho à P2 §1.3.3 |
| Contrôle / routage | Score de confiance brut · confiance calibrée (temperature scaling) · confiance + contrôles déterministes | H5 |
| Classification (RAD) *(option)* | TF-IDF + régression logistique · plongements CamemBERT / multilingual-e5 + LR | H7 |
| Recherche *(option)* | BM25 · dense (multilingual-e5-small) · hybride (RRF) | H7 |

Les grands modèles vision-langage (Qwen2.5-VL, olmOCR 7B) sont **exclus par défaut** : disque et mémoire insuffisants (voir §7). Ils peuvent être évoqués via les chiffres publiés.

## 6. Architecture cible

```
           ┌────────────┐   Airflow (DAG par étape, reprise idempotente)   ┌──────────────┐
 Corpus ──►│  BRONZE    │──► prétraitement ──► OCR ──►│ SILVER │──► extraction ──► contrôles ──►│  GOLD   │──► rapports .md
 générés   │ MinIO/S3   │    (Spark, partitionné)     │Parquet │    (modèles)      (règles)     │Parquet  │
 et réels  │ PDF/PNG +  │                             │ texte, │                                │ champs, │
           │ manifeste  │                             │ boîtes │                                │ scores, │
           └────────────┘                             └────────┘                                │ routage │
                                                                                                └─────────┘
   Qualité : schémas et attentes (pandera) à chaque frontière de couche
   Suivi : MLflow (paramètres, métriques, artefacts de chaque run de benchmark)
   Reproductibilité : versions verrouillées (uv), graines fixées, manifeste de données haché, Makefile, CI
   Observabilité : journaux structurés JSON, métriques par étape (durée, débit, taux d'échec) remontées dans MLflow
```

Bonnes pratiques retenues :

- **Ingestion** idempotente, avec manifeste (empreinte SHA-256, source, gabarit, dégradation), en écho à NF Z42-013 (empreinte, journalisation).
- **Stockage** en couches médaillon (bronze / silver / gold), format colonne Parquet partitionné par jeu et par dégradation. Continuité avec les buckets `raw` / `silver` d'Invoicer.
- **Traitement distribué** : PySpark (mode local sur la machine, même code qu'en cluster) pour le prétraitement et l'OCR en lot ; l'inférence des modèles se fait par partition.
- **Orchestration** : Airflow, pour rester dans la continuité d'Invoicer et rendre l'intégration directe.
- **Qualité des données** : contrats de schéma (pandera) et contrôles métier (Luhn, arithmétique, formats) à chaque frontière ; les lignes en échec sont mises en quarantaine, pas supprimées.
- **Reproductibilité** : une commande (`make bench`) régénère corpus, runs et rapports ; chaque rapport cite le commit, la graine et l'empreinte du corpus.
- **Évaluation** : intervalles de confiance par bootstrap sur toutes les métriques, pour que le mémoire ne commente pas des écarts non significatifs (cf. P2 §2.4 sur la saturation des benchmarks).
- **Tests et CI** : tests unitaires des métriques et des contrôles, CI GitHub Actions sur un mini-corpus.

## 7. Contraintes de la machine de test

MacBook Apple M2, 16 Go de RAM, **≈ 11 Go de disque libre** (95 % occupé), Docker installé (démon arrêté), Java 21, Python 3.13, Tesseract installé avec le français.

Empreinte estimée du projet complet : environnement Python avec PyTorch ≈ 2,5 Go, modèles ≈ 3 Go, images Docker (Airflow, MinIO) ≈ 3 Go, corpus et sorties ≈ 1,5 Go, soit **≈ 10 Go**. C'est à la limite : il faut libérer de l'espace ou alléger (décision D4).

## 8. Plan de travail

| Lot | Contenu | Livrable |
|---|---|---|
| L0 | Cadrage, ce document | `PILOTAGE.md` validé |
| L1 | Squelette du dépôt, environnement verrouillé, Makefile, CI, conventions | Dépôt qui s'installe en une commande |
| L2 | Générateur SYNTH-FR multi-gabarits + dégradations + manifeste | Corpus versionné, `reports/00_corpus.md` |
| L3 | Pipeline bronze → silver : prétraitement × OCR sous Spark, contrôles qualité | `reports/01_ocr_pretraitement.md` (H1) |
| L4 | Extraction : baselines Invoicer, regex durcies, spaCy, CamemBERT, LayoutLMv3/LiLT ; découpages aléatoire et par gabarit | `reports/02_extraction.md` (H2, H3), `reports/03_document_complet.md` (H4) |
| L5 | Calibration, contrôles déterministes, routage automatique / humain | `reports/04_calibration_routage.md` (H5) |
| L6 | Débit et coût par page | `reports/05_couts.md` (H6) |
| L7 *(option)* | Classification et recherche sémantique | `reports/06_classification_recherche.md` (H7) |
| L8 | Orchestration Airflow de bout en bout, observabilité | DAG, `reports/07_pipeline.md` (Ch. 2) |
| L9 | Synthèse pour le mémoire : tableaux et figures finals, limites | `reports/SYNTHESE.md` |

## 9. Décisions à valider par Théo

| Id | Question | Proposition par défaut |
|---|---|---|
| D1 | Emplacement du dépôt | `~/Dev/Perso/Projet_Fin_Annee` (dossier actuel), dépôt git **local** ; pas de dépôt distant ni de PR sans accord |
| D2 | Périmètre des modèles | Tableau §5 sans les options ; Donut, classification et recherche en option |
| D3 | Corpus | SYNTH-FR + SYNTH-FR-DEG ; REEL-FR si Théo fournit des factures réelles anonymisables |
| D4 | Disque et installations lourdes | Libérer ≈ 10 Go (ou disque externe) avant d'installer PyTorch, les modèles et les images Docker |
| D5 | Airflow via Docker (continuité Invoicer) ou orchestrateur léger sans Docker pendant le développement | Développement sans Docker, Airflow en Docker pour la démonstration finale |

## 10. Avancement

| Date | Lot | Étape | Statut |
|---|---|---|---|
| 2026-11-03 | L0 | Lecture du mémoire (version du 3 nov., 49 p.), contextualisation d'Invoicer via CodeGraph, cadrage | Fait, validé par Théo |
| 2026-11-03 | L1 | Socle : uv (Python 3.11 verrouillé), CLI `gedbench`, configuration à empreinte, ruff, pre-commit, CI GitHub Actions, git flow | Fait (`feature/l1-socle` → `develop`) |
| 2026-11-03 | L2 | Corpus SYNTH-FR : 2 000 documents, 12 gabarits, 150 émetteurs, vérité terrain + boîtes, rapport 00 | Fait (`feature/l2-corpus` → `develop`) |
| 2026-11-04 | L3 | Prétraitement (7 200 lectures), corpus complet (4 000), moteurs (1 200), rapport 01 | Fait |
| 2026-11-04 | L4 | Invoicer, LAD, règles, spaCy, CamemBERT et LiLT sur 10 époques, rapports 02 et 03 | Fait |
| 2026-11-04 | L5–L6 | Routage hybride, calibration, coûts, rapports 04 et 05 | Fait ; coûts à sourcer |
| 2026-11-04 | L7 | Classification et recherche sémantique | Non réalisé (option) |
| 2026-11-04 | L8 | DAG `dags/gedbench_pipeline.py` | Écrit, jamais exécuté |
| 2026-11-04 | L9 | `reports/SYNTHESE.md` | Fait |

### Commandes

```bash
make install                         # environnement de base
uv sync --group dev --all-extras     # + Spark, MLflow, OCR profonds, NLP
uv run gedbench corpus               # bronze + rapport 00
uv run gedbench ocr preprocessing    # silver (Spark) — idem engines, production
uv run gedbench extract rules lad_gabarits invoicer camembert lilt
uv run gedbench report all           # régénère reports/*.md
```

## 11. Journal des décisions

| Date | Décision | Raison |
|---|---|---|
| 2026-11-03 | D1–D5 validés tels que proposés | Réponse de Théo |
| 2026-11-03 | Dépôt distant : `github.com/theoUniv/Invoice_IA_Monitor` (créé par Théo) ; git flow `main`/`develop`/`feature/*` | Demande de Théo |
| 2026-11-03 | Python 3.11 (et non 3.13) | Compatibilité de PyTorch, spaCy et docTR |
| 2026-11-03 | PySpark 4.0 (et non 3.5) | Java 21 installé sur la machine, supporté par Spark 4 |
| 2026-11-03 | Dégradations calculées à la volée, non stockées | 2 000 docs × 6 profils ≈ 2,5 Go d'images évités ; bronze reste la seule source de vérité |
| 2026-11-03 | CER « indépendant de l'ordre de lecture » (mots triés) en plus du CER classique | Sur page inclinée, le CER classique mesure surtout l'ordre des blocs, pas la lecture |
| 2026-11-03 | Ajout d'une chaîne **LAD à gabarits** (ancres + zones par émetteur, RAD par identifiants) | Matérialise la chaîne de 1998 décrite en P2 §1.1 et rend mesurable le premier verrou |
| 2026-11-03 | La référence « Invoicer » = `nlp_processor.refine_entities` (couche gold), reprise à l'identique ; `ocr_processor.extract_entities` évaluée à part | C'est la fonction qui écrit les valeurs finales en base (repéré avec CodeGraph) |
| 2026-11-03 | Modèle « mise en page » : LiLT-InfoXLM ; LayoutLMv3 écarté | LiLT est multilingue et cité en P2 §1.3.3 ; LayoutLMv3 est anglophone et sous licence non commerciale |
| 2026-11-03 | PaddleOCR écarté au profit de docTR et EasyOCR | paddlepaddle sur macOS arm64 alourdit l'environnement (~1 Go) pour un apport redondant |
| 2026-11-03 | MLflow en magasin de fichiers local (`MLFLOW_ALLOW_FILE_STORE`) | `mlflow-skinny` sans base SQL ; suffisant pour un poste unique |
| 2026-11-03 | Les coûts du rapport 05 reposent sur des hypothèses explicites (`configs/default.yaml`, `cost`) | Aucun prix n'est vérifié ; à sourcer avant citation |
| 2026-11-04 | Un seul job lourd à la fois, `scripts/guarded_run.sh` (arrêt sous 12 % de mémoire libre), 1 fil PyTorch par processus, lots de 4 avec accumulation de gradient | Le Mac a redémarré le 3 nov. à 19h25 pendant Spark + docTR + EasyOCR + entraînement simultanés (cause probable, non prouvée) |
| 2026-11-04 | 10 époques au lieu de 4 | À 4 époques la perte baissait encore et la confiance restait autour de 0,6 |
| 2026-11-04 | LiLT : plongements de mots gelés, lots de 2, plafond mémoire MPS | Saturation de la mémoire ; limite la comparaison avec CamemBERT, signalée au rapport 02 |
| 2026-11-04 | H3 mesurée sur les mêmes documents dans les deux découpages (108 documents) | Les deux jeux de test ne contenaient pas les mêmes gabarits |
| 2026-11-04 | Confiance OCR et réparation du numéro ajoutées au routage | La confiance du modèle ne distingue pas les erreurs de lecture ; réparation écrite après examen des erreurs, signalé au rapport 04 |
