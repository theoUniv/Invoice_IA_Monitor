# Rapport 02 — Extraction des champs : règles, LAD, modèles appris

> **Provenance**  
> Généré le : `2026-11-04 21:40 UTC`  
> Commit : `1fb6c0a`  
> Empreinte de configuration : `2b22066bfeb1`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## Synthèse

| Méthode                                   | Gabarits            | Lecture          |   Docs |   F1 micro (champs) | Exactitude par champ   | Exactitude document-complet [IC 95 %]   |
|:------------------------------------------|:--------------------|:-----------------|-------:|--------------------:|:-----------------------|:----------------------------------------|
| Invoicer (chaîne actuelle)                | Gabarits vus        | PDF natif        |    500 |               0,125 | 7,1 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer (chaîne actuelle)                | Gabarits vus        | Numérisé 300 dpi |    500 |               0,118 | 6,7 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer (chaîne actuelle)                | Gabarits jamais vus | PDF natif        |    468 |               0,132 | 7,6 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer (chaîne actuelle)                | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,131 | 7,5 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer, étape silver (regex + spaCy sm) | Gabarits vus        | PDF natif        |    500 |               0,145 | 11,0 %                 | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer, étape silver (regex + spaCy sm) | Gabarits vus        | Numérisé 300 dpi |    500 |               0,148 | 11,1 %                 | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer, étape silver (regex + spaCy sm) | Gabarits jamais vus | PDF natif        |    468 |               0,191 | 14,9 %                 | 0,0 % [0,0 % ; 0,0 %]                   |
| Invoicer, étape silver (regex + spaCy sm) | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,195 | 15,1 %                 | 0,0 % [0,0 % ; 0,0 %]                   |
| LAD à gabarits (paramétrage par émetteur) | Gabarits vus        | PDF natif        |    500 |               0,988 | 98,4 %                 | 87,0 % [83,8 % ; 90,2 %]                |
| LAD à gabarits (paramétrage par émetteur) | Gabarits vus        | Numérisé 300 dpi |    500 |               0,863 | 83,4 %                 | 24,6 % [21,0 % ; 28,4 %]                |
| LAD à gabarits (paramétrage par émetteur) | Gabarits jamais vus | PDF natif        |    468 |               0,018 | 0,9 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| LAD à gabarits (paramétrage par émetteur) | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,010 | 0,5 %                  | 0,0 % [0,0 % ; 0,0 %]                   |
| Règles explicites généralistes            | Gabarits vus        | PDF natif        |    500 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| Règles explicites généralistes            | Gabarits vus        | Numérisé 300 dpi |    500 |               0,920 | 87,4 %                 | 44,4 % [39,8 % ; 48,8 %]                |
| Règles explicites généralistes            | Gabarits jamais vus | PDF natif        |    468 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| Règles explicites généralistes            | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,956 | 92,6 %                 | 70,9 % [66,9 % ; 75,2 %]                |
| CamemBERT ajusté (texte seul)             | Gabarits vus        | PDF natif        |    500 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| CamemBERT ajusté (texte seul)             | Gabarits vus        | Numérisé 300 dpi |    500 |               0,955 | 95,4 %                 | 67,4 % [62,6 % ; 71,4 %]                |
| CamemBERT ajusté (texte seul)             | Gabarits jamais vus | PDF natif        |    468 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| CamemBERT ajusté (texte seul)             | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,982 | 98,1 %                 | 85,5 % [82,3 % ; 88,7 %]                |
| LiLT-InfoXLM ajusté (texte + position)    | Gabarits vus        | PDF natif        |    500 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| LiLT-InfoXLM ajusté (texte + position)    | Gabarits vus        | Numérisé 300 dpi |    500 |               0,958 | 95,7 %                 | 68,0 % [63,6 % ; 72,0 %]                |
| LiLT-InfoXLM ajusté (texte + position)    | Gabarits jamais vus | PDF natif        |    468 |               1,000 | 100,0 %                | 100,0 % [100,0 % ; 100,0 %]             |
| LiLT-InfoXLM ajusté (texte + position)    | Gabarits jamais vus | Numérisé 300 dpi |    468 |               0,985 | 98,5 %                 | 86,8 % [83,8 % ; 90,0 %]                |

## 1. Ce que vaut un modèle de langue généraliste sur une facture (H2)

spaCy annonce un F1 entités de **81,3** (`fr_core_news_sm`) et **83,9** (`fr_core_news_lg`) sur WikiNER
(P2 §1.2.1). Appliqués à la recherche des raisons sociales sur nos factures, avec la règle d'Invoicer
(première entité ORG = fournisseur). L'exactitude « souple » accepte une similarité de Levenshtein
normalisée d'au moins 0,8, pour ne pas compter comme fausse une forme juridique omise :

| Méthode                                   | Lecture          |   Raison sociale du fournisseur — F1 exact | Raison sociale du fournisseur — exactitude souple   |   Nom du client — F1 exact | Nom du client — exactitude souple   |
|:------------------------------------------|:-----------------|-------------------------------------------:|:----------------------------------------------------|---------------------------:|:------------------------------------|
| Invoicer (chaîne actuelle)                | PDF natif        |                                      0,000 | 0,0 %                                               |                      0,000 | 0,0 %                               |
| Invoicer (chaîne actuelle)                | Numérisé 300 dpi |                                      0,000 | 0,0 %                                               |                      0,000 | 0,0 %                               |
| Invoicer, étape silver (regex + spaCy sm) | PDF natif        |                                      0,016 | 8,6 %                                               |                      0,000 | 0,0 %                               |
| Invoicer, étape silver (regex + spaCy sm) | Numérisé 300 dpi |                                      0,034 | 10,4 %                                              |                      0,000 | 0,0 %                               |
| LAD à gabarits (paramétrage par émetteur) | PDF natif        |                                      0,969 | 94,0 %                                              |                      0,984 | 100,0 %                             |
| LAD à gabarits (paramétrage par émetteur) | Numérisé 300 dpi |                                      0,697 | 72,6 %                                              |                      0,900 | 92,8 %                              |
| Règles explicites généralistes            | PDF natif        |                                      1,000 | 100,0 %                                             |                      1,000 | 100,0 %                             |
| Règles explicites généralistes            | Numérisé 300 dpi |                                      0,978 | 99,4 %                                              |                      0,993 | 99,4 %                              |
| spaCy fr_core_news_sm (noms seulement)    | PDF natif        |                                      0,016 | 8,6 %                                               |                      0,092 | 18,6 %                              |
| spaCy fr_core_news_sm (noms seulement)    | Numérisé 300 dpi |                                      0,034 | 10,4 %                                              |                      0,085 | 17,8 %                              |
| spaCy fr_core_news_lg (noms seulement)    | PDF natif        |                                      0,056 | 37,8 %                                              |                      0,188 | 47,2 %                              |
| spaCy fr_core_news_lg (noms seulement)    | Numérisé 300 dpi |                                      0,129 | 41,2 %                                              |                      0,188 | 46,4 %                              |
| CamemBERT ajusté (texte seul)             | PDF natif        |                                      1,000 | 100,0 %                                             |                      1,000 | 100,0 %                             |
| CamemBERT ajusté (texte seul)             | Numérisé 300 dpi |                                      0,998 | 99,6 %                                              |                      0,992 | 100,0 %                             |
| LiLT-InfoXLM ajusté (texte + position)    | PDF natif        |                                      1,000 | 100,0 %                                             |                      1,000 | 100,0 %                             |
| LiLT-InfoXLM ajusté (texte + position)    | Numérisé 300 dpi |                                      0,998 | 99,6 %                                              |                      0,992 | 100,0 %                             |

La règle explicite (« la ligne d'en-tête qui se termine par une forme juridique ») est écrite en quelques
lignes. Elle ne comprend rien à la langue ; elle exploite une convention du document.

## 2. Gabarits vus et jamais vus (H3, protocole CloudScan)

Deux découpages du même corpus : aléatoire (chaque gabarit apparaît à l'entraînement et au test) et par
gabarit (les gabarits 9, 10, 11 ne sont jamais vus à
l'entraînement, ni par les modèles appris, ni par le paramétrage LAD).

**Mesure appariée.** Les tableaux ci-dessous portent sur les **mêmes 108 documents** dans les deux
colonnes : ceux des gabarits écartés présents dans les deux jeux de test. Seul change le fait que le
gabarit ait été vu ou non. Le tableau de synthèse du haut de ce rapport ne permet pas cette comparaison,
car ses deux jeux de test ne contiennent pas les mêmes gabarits.

![Généralisation, lecture numérisée](figures/02_generalisation_numerise.png)

### Synthèse — lecture numérisée

| Méthode                                   |   F1 micro — vus |   F1 micro — jamais vus |   Écart F1 | Couverture — jamais vus   | Doc. complet — vus   | Doc. complet — jamais vus   |
|:------------------------------------------|-----------------:|------------------------:|-----------:|:--------------------------|:---------------------|:----------------------------|
| Invoicer (chaîne actuelle)                |            0,117 |                   0,117 |      0,000 | 69,4 %                    | 0,0 %                | 0,0 %                       |
| Invoicer, étape silver (regex + spaCy sm) |            0,193 |                   0,193 |      0,000 | 100,0 %                   | 0,0 %                | 0,0 %                       |
| LAD à gabarits (paramétrage par émetteur) |            0,918 |                   0,010 |     -0,908 | 7,4 %                     | 47,2 %               | 0,0 %                       |
| Règles explicites généralistes            |            0,955 |                   0,955 |      0,000 | 100,0 %                   | 72,2 %               | 72,2 %                      |
| CamemBERT ajusté (texte seul)             |            0,985 |                   0,985 |      0,000 | 100,0 %                   | 86,1 %               | 86,1 %                      |
| LiLT-InfoXLM ajusté (texte + position)    |            0,985 |                   0,985 |      0,000 | 100,0 %                   | 86,1 %               | 86,1 %                      |

### Synthèse — PDF natif

| Méthode                                   |   F1 micro — vus |   F1 micro — jamais vus |   Écart F1 | Couverture — jamais vus   | Doc. complet — vus   | Doc. complet — jamais vus   |
|:------------------------------------------|-----------------:|------------------------:|-----------:|:--------------------------|:---------------------|:----------------------------|
| Invoicer (chaîne actuelle)                |            0,119 |                   0,119 |      0,000 | 61,1 %                    | 0,0 %                | 0,0 %                       |
| Invoicer, étape silver (regex + spaCy sm) |            0,190 |                   0,190 |      0,000 | 100,0 %                   | 0,0 %                | 0,0 %                       |
| LAD à gabarits (paramétrage par émetteur) |            0,990 |                   0,014 |     -0,975 | 7,4 %                     | 90,7 %               | 0,0 %                       |
| Règles explicites généralistes            |            1,000 |                   1,000 |      0,000 | 100,0 %                   | 100,0 %              | 100,0 %                     |
| CamemBERT ajusté (texte seul)             |            1,000 |                   1,000 |      0,000 | 100,0 %                   | 100,0 %              | 100,0 %                     |
| LiLT-InfoXLM ajusté (texte + position)    |            1,000 |                   1,000 |      0,000 | 100,0 %                   | 100,0 %              | 100,0 %                     |

### Par champ, meilleur modèle appris (LiLT-InfoXLM ajusté (texte + position), lecture numérisée)

Format identique au tableau CloudScan de la P2 §1.2.3.

| Champ                         |   Gabarits vus |   Gabarits jamais vus |   Écart |
|:------------------------------|---------------:|----------------------:|--------:|
| Numéro de facture             |          0,954 |                 0,954 |   0,000 |
| Date d'émission               |          0,995 |                 0,995 |   0,000 |
| SIRET du fournisseur          |          0,991 |                 0,991 |   0,000 |
| N° de TVA du fournisseur      |          0,935 |                 0,935 |   0,000 |
| Raison sociale du fournisseur |          1,000 |                 1,000 |   0,000 |
| Nom du client                 |          0,991 |                 0,991 |   0,000 |
| Total HT                      |          1,000 |                 1,000 |   0,000 |
| Montant de TVA                |          1,000 |                 1,000 |   0,000 |
| Total TTC                     |          1,000 |                 1,000 |   0,000 |

### Par champ, LAD à gabarits (lecture numérisée)

| Champ                         |   Gabarits vus |   Gabarits jamais vus |   Écart |
|:------------------------------|---------------:|----------------------:|--------:|
| Numéro de facture             |          0,889 |                 0,000 |  -0,889 |
| Date d'émission               |          0,991 |                 0,018 |  -0,972 |
| SIRET du fournisseur          |          0,901 |                 0,018 |  -0,883 |
| N° de TVA du fournisseur      |          0,919 |                 0,000 |  -0,919 |
| Raison sociale du fournisseur |          0,778 |                 0,052 |  -0,726 |
| Nom du client                 |          0,889 |                 0,000 |  -0,889 |
| Total HT                      |          0,963 |                 0,000 |  -0,963 |
| Montant de TVA                |          0,981 |                 0,000 |  -0,981 |
| Total TTC                     |          0,953 |                 0,000 |  -0,953 |

### Le plafond de lecture

Les modèles appris sont arrivés à la limite de ce que l'OCR leur transmet. Le plafond ci-dessous est la part
de documents dont les neuf valeurs figurent exactement dans le texte lu par Tesseract :

| Périmètre             |   Documents | Plafond de lecture   | Règles explicites généralistes   | CamemBERT ajusté   | LiLT-InfoXLM ajusté   |
|:----------------------|------------:|:---------------------|:---------------------------------|:-------------------|:----------------------|
| Jeu de test aléatoire |         500 | 71,8 %               | 44,4 %                           | 67,4 %             | 68,0 %                |
| Documents appariés    |         108 | 86,1 %               | 72,2 %                           | 86,1 %             | 86,1 %                |

Sur les documents appariés, CamemBERT et LiLT touchent ce plafond, que leur gabarit ait été vu ou non. C'est
pourquoi leurs scores sont identiques : les prédictions ne diffèrent que sur 3 documents au plus. Une fois le
modèle entraîné, le facteur limitant n'est plus l'extraction mais la lecture.

Ce résultat ne reproduit pas l'écart de cinq points de CloudScan (P2 §1.2.3), et il ne faut pas le lire comme
une généralisation parfaite : les gabarits écartés ne sont que trois, ils partagent les quatre jeux de libellés
des gabarits d'entraînement, et la comparaison porte sur 108 documents. Il établit seulement que, sur
ce corpus, le modèle ne dépend pas de la maquette, alors que la LAD ne produit plus rien.

## 3. F1 par champ et par méthode

| Champ (F1, numérisé, gabarits vus)   |   Invoicer |   Invoicer, étape silver |   LAD à gabarits |   Règles explicites généralistes |   CamemBERT ajusté |   LiLT-InfoXLM ajusté |
|:-------------------------------------|-----------:|-------------------------:|-----------------:|---------------------------------:|-------------------:|----------------------:|
| Numéro de facture                    |      0,000 |                    0,000 |            0,713 |                            0,794 |              0,770 |                 0,770 |
| Date d'émission                      |      0,302 |                    0,585 |            0,945 |                            0,984 |              0,996 |                 0,996 |
| SIRET du fournisseur                 |      0,592 |                    0,611 |            0,853 |                            0,990 |              0,990 |                 0,990 |
| N° de TVA du fournisseur             |      0,000 |                    0,000 |            0,820 |                            0,941 |              0,892 |                 0,892 |
| Raison sociale du fournisseur        |      0,000 |                    0,034 |            0,697 |                            0,978 |              0,998 |                 0,998 |
| Nom du client                        |      0,000 |                    0,000 |            0,900 |                            0,993 |              0,992 |                 0,992 |
| Total HT                             |      0,003 |                    0,005 |            0,947 |                            0,868 |              0,986 |                 0,996 |
| Montant de TVA                       |      0,000 |                    0,000 |            0,973 |                            0,871 |              0,986 |                 0,992 |
| Total TTC                            |      0,000 |                    0,007 |            0,918 |                            0,835 |              0,988 |                 0,996 |

## Limites

- Les règles généralistes ont été écrites en connaissant les quatre jeux de libellés du corpus ; elles
  ne connaissent aucune position. Leur score est donc celui d'une règle **bien** écrite pour un vocabulaire
  connu, pas celui d'une règle quelconque.
- La chaîne Invoicer est mesurée telle quelle : ses expressions régulières ont été écrites pour l'unique
  gabarit de son propre générateur. Son score illustre le premier verrou (gabarit), pas la qualité du code.
- Contrôle de la reprise d'Invoicer : sur les 50 documents de son propre générateur, elle renseigne les
  neuf champs dans 100 % des cas. Son score ci-dessus vient donc du changement de gabarit, pas d'un défaut
  de la reprise.
- LiLT a été entraîné avec ses plongements de mots gelés, faute de mémoire, et CamemBERT intégralement. Leur
  écart ne compare donc pas seulement l'apport de la position.
- Le corpus est synthétique et régulier ; le rapport 00 en détaille les limites.
