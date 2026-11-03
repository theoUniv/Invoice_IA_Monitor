# Rapport 00 — Le corpus SYNTH-FR

> **Provenance**  
> Généré le : `2026-11-03 17:22 UTC`  
> Commit : `9b7485c-dirty`  
> Empreinte de configuration : `b5adeb092f6d`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## Synthèse

Le corpus **SYNTH-FR** est un ensemble de factures et de devis français générés avec une vérité terrain
exacte, conçu pour reproduire les conditions décrites dans les parties 1 et 2 du mémoire : neuf champs à
extraire (P1 §2.5.3), une diversité de maquettes contrôlée (un émetteur = un gabarit, hypothèse de
CloudScan, P2 §1.2.3), et des anomalies injectées que seules des règles déterministes peuvent détecter
(P2 §2.4).

| Indicateur                                   | Valeur     |
|:---------------------------------------------|:-----------|
| Documents                                    | 2000       |
| dont factures / devis                        | 1556 / 444 |
| Gabarits de mise en page                     | 12         |
| Émetteurs (fournisseurs)                     | 150        |
| Champs évalués par document                  | 9          |
| SIRET volontairement invalides (clé de Luhn) | 97 (4,9 %) |
| Factures dont TTC ≠ HT + TVA                 | 74 (3,7 %) |
| Lignes d'articles par document (moyenne)     | 4,5        |
| Volume total des PDF                         | 48,3 Mo    |

## Champs évalués

| Champ          | Libellé                       |
|:---------------|:------------------------------|
| invoice_number | Numéro de facture             |
| issue_date     | Date d'émission               |
| supplier_siret | SIRET du fournisseur          |
| supplier_vat   | N° de TVA du fournisseur      |
| supplier_name  | Raison sociale du fournisseur |
| client_name    | Nom du client                 |
| total_ht       | Total HT                      |
| total_tva      | Montant de TVA                |
| total_ttc      | Total TTC                     |

## Gabarits

Chaque gabarit combine une géométrie et des conventions d'écriture différentes. Les gabarits marqués
`test` dans la colonne « Découpage par gabarit » ne sont jamais vus à l'entraînement : ils servent à
mesurer la généralisation à une maquette inconnue.

|   Gabarit |   Docs |   Émetteurs | Découpage par gabarit   | Police   | Bloc émetteur   | Numéro/date   | Tableau   | Totaux      | Format de date   | Format de montant   | Motif du numéro     |
|----------:|-------:|------------:|:------------------------|:---------|:----------------|:--------------|:----------|:------------|:-----------------|:--------------------|:--------------------|
|         0 |    195 |          13 | train                   | sans     | top_left        | kv_lines      | zebra     | box_right   | long             | fr_space_euro       | FAC-{y}-{n:05d}     |
|         1 |    177 |          13 | train                   | serif    | top_right       | kv_lines      | plain     | lines_right | dmy_slash        | fr_dot_eur          | F{y}{m:02d}-{n:04d} |
|         2 |    173 |          13 | train                   | mono     | footer          | meta_table    | grid      | full_width  | dmy_dot          | fr_space            | {y}/{n:06d}         |
|         3 |    200 |          13 | train                   | sans     | top_left        | meta_table    | zebra     | box_right   | iso              | fr_space_euro       | INV{n:07d}          |
|         4 |    167 |          13 | train                   | serif    | footer          | inline        | plain     | full_width  | long             | plain_euro          | FA{n:06d}           |
|         5 |    176 |          13 | train                   | mono     | top_left        | inline        | grid      | box_right   | dmy_slash        | fr_space            | FAC-{y}-{n:05d}     |
|         6 |    139 |          12 | train                   | sans     | top_right       | kv_lines      | zebra     | lines_right | dmy_dot          | fr_dot_eur          | F{y}{m:02d}-{n:04d} |
|         7 |    162 |          12 | train                   | serif    | footer          | kv_lines      | plain     | full_width  | iso              | plain_euro          | {y}/{n:06d}         |
|         8 |    143 |          12 | train                   | mono     | top_right       | meta_table    | grid      | lines_right | long             | fr_space_euro       | INV{n:07d}          |
|         9 |    152 |          12 | test                    | sans     | footer          | meta_table    | zebra     | full_width  | dmy_slash        | fr_dot_eur          | FA{n:06d}           |
|        10 |    152 |          12 | test                    | serif    | top_left        | inline        | plain     | box_right   | dmy_dot          | fr_space            | FAC-{y}-{n:05d}     |
|        11 |    164 |          12 | test                    | mono     | top_right       | inline        | grid      | lines_right | iso              | fr_space_euro       | F{y}{m:02d}-{n:04d} |

## Découpages entraînement / test

| Découpage                         |   Entraînement |   Test |
|:----------------------------------|---------------:|-------:|
| Aléatoire (gabarits vus)          |           1500 |    500 |
| Par gabarit (gabarits jamais vus) |           1532 |    468 |

## Profils de dégradation

Les dégradations sont recalculées à la volée, de façon déterministe, à partir des PDF de la couche bronze.

| Profil    | Paramètres                                                                                              |
|:----------|:--------------------------------------------------------------------------------------------------------|
| clean_300 | {"dpi": 300}                                                                                            |
| clean_200 | {"dpi": 200}                                                                                            |
| clean_150 | {"dpi": 150}                                                                                            |
| scan_300  | {"dpi": 300, "rotate_deg": 1.5, "blur": 0.8, "noise_std": 8, "jpeg_quality": 70}                        |
| scan_150  | {"dpi": 150, "rotate_deg": 1.5, "blur": 0.8, "noise_std": 8, "jpeg_quality": 70}                        |
| photo_300 | {"dpi": 300, "rotate_deg": 3.0, "blur": 1.2, "noise_std": 12, "jpeg_quality": 55, "illumination": 0.45} |

## Limites

- Un corpus synthétique est plus régulier qu'un flux réel : les performances absolues mesurées ici sont
  une borne haute. Les **écarts** entre méthodes et entre conditions sont l'objet de la mesure.
- Les documents sont d'une seule page et ne contiennent ni écriture manuscrite ni tampon.
- Les factures sont nativement numériques : le profil `clean_300` correspond à un PDF imprimé puis
  numérisé proprement, cas qui représente environ 45 % des documents numérisés selon l'AIIM (P1 §1.2.1).
