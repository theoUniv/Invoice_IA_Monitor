# Rapport 01 — Lecture : prétraitement, résolution, moteurs

> **Provenance**  
> Généré le : `2026-11-04 21:40 UTC`  
> Commit : `1fb6c0a`  
> Empreinte de configuration : `2b22066bfeb1`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## 1. Prétraitement et résolution (H1)

**Protocole.** 300 documents tirés à parts égales dans les 12 gabarits, lus par Tesseract 5
(`fra`, `--psm 3`) dans 6 conditions de numérisation × 4 binarisations, soit
7200 lectures, réparties par Spark. La référence textuelle est la couche texte du PDF d'origine.

Deux mesures complémentaires :
- le **CER indépendant de l'ordre de lecture** (mots triés), pour ne pas pénaliser un moteur qui lit juste
  mais découpe les blocs autrement que la référence ;
- la **lisibilité des champs** : la valeur imprimée de chaque champ figure-t-elle telle quelle dans le texte
  lu ? C'est une borne supérieure de ce qu'un extracteur, quel qu'il soit, pourra retrouver. La mesure qui
  compte est la part de documents dont **les neuf champs** sont lisibles (logique document-complet, P2 §2.1.2).

![Lisibilité selon le prétraitement](figures/01_lisibilite_pretraitement.png)

### Meilleure binarisation par condition, comparée au seuil fixe d'Invoicer

| Condition            | Meilleure binarisation   | Documents 9/9 lisibles   | Avec le seuil fixe d'Invoicer   | Écart (points)   |
|:---------------------|:-------------------------|:-------------------------|:--------------------------------|:-----------------|
| Propre 300 dpi       | Aucune                   | 71,3 %                   | 68,3 %                          | 3,0              |
| Propre 200 dpi       | Aucune                   | 76,3 %                   | 62,0 %                          | 14,3             |
| Propre 150 dpi       | Aucune                   | 68,7 %                   | 47,3 %                          | 21,3             |
| Numérisé 300 dpi     | Sauvola                  | 73,0 %                   | 62,7 %                          | 10,3             |
| Numérisé 150 dpi     | Aucune                   | 67,3 %                   | 33,3 %                          | 34,0             |
| Photographié 300 dpi | Sauvola                  | 58,7 %                   | 14,7 %                          | 44,0             |

La configuration actuelle d'Invoicer (rendu `pdf2image` à 200 dpi, seuil fixe à 150) donne
**62,0 %** de documents entièrement lisibles sur un document propre.

### Effet de la résolution

| Comparaison                         | Prétraitement             | 300 dpi   | 150 dpi   | Perte (points)   |
|:------------------------------------|:--------------------------|:----------|:----------|:-----------------|
| Propre 300 dpi → Propre 150 dpi     | meilleure binarisation    | 71,3 %    | 68,7 %    | 2,7              |
| Propre 300 dpi → Propre 150 dpi     | seuil fixe 150 (Invoicer) | 68,3 %    | 47,3 %    | 21,0             |
| Numérisé 300 dpi → Numérisé 150 dpi | meilleure binarisation    | 73,0 %    | 67,3 %    | 5,7              |
| Numérisé 300 dpi → Numérisé 150 dpi | seuil fixe 150 (Invoicer) | 62,7 %    | 33,3 %    | 29,3             |

### Lisibilité par champ avec le prétraitement d'Invoicer

| Condition (seuil fixe 150)   | Numéro de facture   | Date d'émission   | SIRET du fournisseur   | N° de TVA du fournisseur   | Raison sociale du fournisseur   | Nom du client   | Total HT   | Montant de TVA   | Total TTC   |
|:-----------------------------|:--------------------|:------------------|:-----------------------|:---------------------------|:--------------------------------|:----------------|:-----------|:-----------------|:------------|
| Propre 300 dpi               | 83,7 %              | 98,7 %            | 97,0 %                 | 93,3 %                     | 100,0 %                         | 99,0 %          | 97,3 %     | 96,3 %           | 97,3 %      |
| Propre 200 dpi               | 75,0 %              | 96,7 %            | 85,3 %                 | 91,3 %                     | 100,0 %                         | 99,0 %          | 97,3 %     | 95,0 %           | 97,7 %      |
| Propre 150 dpi               | 79,7 %              | 96,3 %            | 90,0 %                 | 89,0 %                     | 100,0 %                         | 99,3 %          | 91,7 %     | 84,3 %           | 94,3 %      |
| Numérisé 300 dpi             | 78,7 %              | 98,0 %            | 95,7 %                 | 90,3 %                     | 99,7 %                          | 98,7 %          | 98,0 %     | 98,0 %           | 97,7 %      |
| Numérisé 150 dpi             | 67,7 %              | 89,3 %            | 88,7 %                 | 83,0 %                     | 98,7 %                          | 96,0 %          | 81,3 %     | 83,7 %           | 89,3 %      |
| Photographié 300 dpi         | 44,7 %              | 62,7 %            | 52,3 %                 | 53,3 %                     | 70,7 %                          | 68,7 %          | 74,0 %     | 77,7 %           | 70,0 %      |

### Détail complet

| Condition            | Binarisation              |   Pages | CER (ordre indépendant)   | Champs lisibles   | Documents 9/9 lisibles [IC 95 %]   | s / page   |
|:---------------------|:--------------------------|--------:|:--------------------------|:------------------|:-----------------------------------|:-----------|
| Propre 300 dpi       | Aucune                    |     300 | 5,76 %                    | 96,1 %            | 71,3 % [66,3 % ; 76,3 %]           | 1,40       |
| Propre 300 dpi       | Seuil fixe 150 (Invoicer) |     300 | 5,67 %                    | 95,9 %            | 68,3 % [63,0 % ; 73,7 %]           | 1,38       |
| Propre 300 dpi       | Otsu                      |     300 | 5,61 %                    | 96,0 %            | 69,3 % [64,7 % ; 74,3 %]           | 1,37       |
| Propre 300 dpi       | Sauvola                   |     300 | 11,66 %                   | 96,1 %            | 71,0 % [66,3 % ; 76,0 %]           | 2,16       |
| Propre 200 dpi       | Aucune                    |     300 | 3,56 %                    | 97,0 %            | 76,3 % [71,7 % ; 80,7 %]           | 1,14       |
| Propre 200 dpi       | Seuil fixe 150 (Invoicer) |     300 | 4,32 %                    | 93,0 %            | 62,0 % [55,7 % ; 67,3 %]           | 1,12       |
| Propre 200 dpi       | Otsu                      |     300 | 4,41 %                    | 93,0 %            | 60,7 % [55,0 % ; 65,7 %]           | 1,11       |
| Propre 200 dpi       | Sauvola                   |     300 | 8,91 %                    | 95,7 %            | 70,7 % [65,7 % ; 75,7 %]           | 1,47       |
| Propre 150 dpi       | Aucune                    |     300 | 5,11 %                    | 95,6 %            | 68,7 % [64,2 % ; 73,7 %]           | 0,97       |
| Propre 150 dpi       | Seuil fixe 150 (Invoicer) |     300 | 6,92 %                    | 91,6 %            | 47,3 % [41,5 % ; 52,8 %]           | 0,98       |
| Propre 150 dpi       | Otsu                      |     300 | 6,65 %                    | 91,6 %            | 49,0 % [44,0 % ; 53,8 %]           | 0,96       |
| Propre 150 dpi       | Sauvola                   |     300 | 10,78 %                   | 92,6 %            | 55,7 % [50,3 % ; 61,0 %]           | 1,12       |
| Numérisé 300 dpi     | Aucune                    |     300 | 7,73 %                    | 95,7 %            | 68,7 % [63,3 % ; 73,8 %]           | 2,09       |
| Numérisé 300 dpi     | Seuil fixe 150 (Invoicer) |     300 | 6,30 %                    | 95,0 %            | 62,7 % [57,3 % ; 68,0 %]           | 1,62       |
| Numérisé 300 dpi     | Otsu                      |     300 | 6,85 %                    | 94,9 %            | 64,3 % [58,7 % ; 70,0 %]           | 1,61       |
| Numérisé 300 dpi     | Sauvola                   |     300 | 13,76 %                   | 96,4 %            | 73,0 % [68,5 % ; 77,8 %]           | 2,41       |
| Numérisé 150 dpi     | Aucune                    |     300 | 6,68 %                    | 95,0 %            | 67,3 % [61,7 % ; 72,2 %]           | 1,10       |
| Numérisé 150 dpi     | Seuil fixe 150 (Invoicer) |     300 | 10,35 %                   | 86,4 %            | 33,3 % [28,3 % ; 38,7 %]           | 1,01       |
| Numérisé 150 dpi     | Otsu                      |     300 | 8,89 %                    | 88,7 %            | 38,0 % [32,0 % ; 43,5 %]           | 0,99       |
| Numérisé 150 dpi     | Sauvola                   |     300 | 14,33 %                   | 90,2 %            | 44,0 % [38,7 % ; 50,3 %]           | 1,15       |
| Photographié 300 dpi | Aucune                    |     300 | 61,18 %                   | 42,7 %            | 9,0 % [5,7 % ; 12,0 %]             | 2,38       |
| Photographié 300 dpi | Seuil fixe 150 (Invoicer) |     300 | 41,78 %                   | 63,8 %            | 14,7 % [10,8 % ; 18,8 %]           | 2,17       |
| Photographié 300 dpi | Otsu                      |     300 | 61,51 %                   | 40,6 %            | 6,3 % [3,7 % ; 9,0 %]              | 2,19       |
| Photographié 300 dpi | Sauvola                   |     300 | 17,16 %                   | 93,6 %            | 58,7 % [53,3 % ; 63,7 %]           | 2,59       |

## 2. Moteurs de lecture

**Protocole.** 120 documents (10 par gabarit), trois conditions, chaque moteur avec son
prétraitement interne (aucune binarisation ajoutée). Temps mesurés sur un MacBook Air M2 (CPU), un
processus par cœur.

| Moteur                      | Condition            |   Pages | CER (ordre indépendant)   | Documents 9/9 lisibles [IC 95 %]   | Confiance moyenne   | s / page   |
|:----------------------------|:---------------------|--------:|:--------------------------|:-----------------------------------|:--------------------|:-----------|
| Couche texte PDF (sans OCR) | —                    |     120 | 0,00 %                    | 100,0 % [100,0 % ; 100,0 %]        | 1,00                | 0,03       |
| Tesseract 5 (fra)           | Propre 300 dpi       |     120 | 5,48 %                    | 70,0 % [60,8 % ; 78,3 %]           | 0,92                | 0,73       |
| Tesseract 5 (fra)           | Numérisé 300 dpi     |     120 | 7,15 %                    | 65,0 % [56,7 % ; 73,3 %]           | 0,91                | 1,08       |
| Tesseract 5 (fra)           | Photographié 300 dpi |     120 | 58,85 %                   | 10,8 % [5,8 % ; 17,1 %]            | 0,86                | 1,29       |
| docTR (DBNet + CRNN)        | Propre 300 dpi       |     120 | 3,06 %                    | 43,3 % [35,0 % ; 51,7 %]           | 0,92                | 11,60      |
| docTR (DBNet + CRNN)        | Numérisé 300 dpi     |     120 | 2,42 %                    | 59,2 % [50,8 % ; 67,5 %]           | 0,93                | 11,27      |
| docTR (DBNet + CRNN)        | Photographié 300 dpi |     120 | 2,62 %                    | 56,7 % [47,9 % ; 65,0 %]           | 0,93                | 11,51      |
| EasyOCR (CRAFT + CRNN)      | Propre 300 dpi       |     120 | 6,00 %                    | 44,2 % [35,0 % ; 53,3 %]           | 0,88                | 29,72      |
| EasyOCR (CRAFT + CRNN)      | Numérisé 300 dpi     |     120 | 5,63 %                    | 49,2 % [40,8 % ; 58,3 %]           | 0,88                | 35,78      |
| EasyOCR (CRAFT + CRNN)      | Photographié 300 dpi |     120 | 6,38 %                    | 45,0 % [36,7 % ; 55,0 %]           | 0,88                | 33,48      |

## Lecture pour le mémoire

- Le chiffre utile n'est pas le CER moyen mais la part de documents dont tous les champs sont lisibles :
  quelques caractères faux suffisent à rendre un document inexploitable.
- Les écarts entre binarisations sont faibles sur un document propre et deviennent décisifs dès que
  l'éclairage n'est pas uniforme : c'est la situation pour laquelle Sauvola a été conçu (P2 §1.5.2).
- Le corpus est synthétique : les niveaux absolus sont optimistes, les écarts entre conditions sont l'objet
  de la mesure.
