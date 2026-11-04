# Rapport 05 — Débit et coût par page

> **Provenance**  
> Généré le : `2026-11-04 21:40 UTC`  
> Commit : `1fb6c0a`  
> Empreinte de configuration : `2b22066bfeb1`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## Débit mesuré

Machine : MacBook Air M2, 8 cœurs CPU, 16 Go, sans GPU. Temps par page mesurés tâche par tâche (un processus par cœur), médiane.
Les conversions supposent les 8 cœurs occupés en parallèle.

| Étape                              |   s / page | Pages / heure (8 cœurs)   | Heures machine / M pages   | € / M pages (électricité)   |   € / M pages (cloud) |
|:-----------------------------------|-----------:|:--------------------------|:---------------------------|:----------------------------|----------------------:|
| docTR (DBNet + CRNN) — clean_300   |     11,352 | 2 536                     | 394,2                      | 1,97                        |                   118 |
| docTR (DBNet + CRNN) — photo_300   |     11,194 | 2 572                     | 388,7                      | 1,94                        |                   117 |
| docTR (DBNet + CRNN) — scan_300    |     10,791 | 2 668                     | 374,7                      | 1,87                        |                   112 |
| EasyOCR (CRAFT + CRNN) — clean_300 |     29,307 | 982                       | 1017,6                     | 5,09                        |                   305 |
| EasyOCR (CRAFT + CRNN) — photo_300 |     32,863 | 876                       | 1141,1                     | 5,71                        |                   342 |
| EasyOCR (CRAFT + CRNN) — scan_300  |     33,165 | 868                       | 1151,6                     | 5,76                        |                   345 |
| Couche texte PDF (sans OCR)        |      0,024 | 1 190 873                 | 0,8                        | 0,00                        |                     0 |
| Tesseract 5 (fra) — clean_300      |      0,719 | 40 066                    | 25,0                       | 0,12                        |                     7 |
| Tesseract 5 (fra) — photo_300      |      1,272 | 22 647                    | 44,2                       | 0,22                        |                    13 |
| Tesseract 5 (fra) — scan_300       |      1,071 | 26 897                    | 37,2                       | 0,19                        |                    11 |
| Tesseract 5 (fra) — clean_150      |      0,993 | 28 989                    | 34,5                       | 0,17                        |                    10 |
| Tesseract 5 (fra) — clean_200      |      1,179 | 24 427                    | 40,9                       | 0,20                        |                    12 |
| Tesseract 5 (fra) — scan_150       |      1,061 | 27 142                    | 36,8                       | 0,18                        |                    11 |
| Extraction — camembert             |      0,042 | 681 825                   | 1,5                        | 0,01                        |                     0 |
| Extraction — invoicer              |      0,000 | 551 639 970               | 0,0                        | 0,00                        |                     0 |
| Extraction — invoicer_silver       |      0,016 | 1 776 037                 | 0,6                        | 0,00                        |                     0 |
| Extraction — lad_gabarits          |      0,000 | 69 744 129                | 0,0                        | 0,00                        |                     0 |
| Extraction — lilt                  |      0,066 | 435 138                   | 2,3                        | 0,01                        |                     1 |
| Extraction — rules                 |      0,000 | 190 308 177               | 0,0                        | 0,00                        |                     0 |
| Extraction — spacy_lg              |      0,038 | 761 035                   | 1,3                        | 0,01                        |                     0 |
| Extraction — spacy_sm              |      0,021 | 1 382 359                 | 0,7                        | 0,00                        |                     0 |

### Exécutions Spark complètes

| Expérience    |   Lectures |   Durée murale (s) | Pages / s mesurées   |   Cœurs | Exécuteur   |
|:--------------|-----------:|-------------------:|:---------------------|--------:|:------------|
| engines       |       1200 |               6575 | 0,18                 |       3 | spark       |
| production    |       4000 |                882 | 4,54                 |       8 | spark       |
| preprocessing |       7200 |               1403 | 5,13                 |       8 | spark       |

## Ordres de grandeur

- Traitement manuel (P1 §2.1.1, 8 à 15 minutes par document, 30 €/h chargés) :
  **4,00 à 7,50 € par document**, soit
  4 à 8 millions d'euros par million de pages.
- Référence publiée (P2 §1.4, olmOCR) : 190 $ par million de pages sur GPU L40S ou H100.

## Hypothèses (à sourcer avant citation)

| Paramètre | Valeur |
|---|---|
| Consommation machine sous charge | 20 W |
| Prix de l'électricité | 0,25 €/kWh |
| Instance cloud équivalente | 0,30 €/h |
| Coût horaire opérateur | 30 €/h |

## Lecture pour le mémoire

Le coût de calcul d'une chaîne locale est de plusieurs ordres de grandeur inférieur au coût humain : le
poste de coût qui reste est la reprise manuelle des documents non automatisés (rapport 04). C'est la
traduction, sur Invoicer, du déplacement du coût décrit en P2 §1.4 : d'un coût humain récurrent vers un coût
fixe d'entraînement, ici mesuré dans la colonne `fit_seconds` des extractions.
