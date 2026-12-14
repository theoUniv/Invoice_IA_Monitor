# 06. Jeu externe FATURA : gabarits jamais vus, seuils fixés hors du test

Commit `87a75db`, graine 20261103. FATURA (Limam, Dhiaf et Kessentini, 2023, CC BY 4.0) : 2500 factures en anglais, 50 gabarits × 50 exemplaires tirés au hasard (un quart du jeu). Sept champs d'Invoicer (pas de SIRET ni de TVA intracommunautaire dans FATURA). Lecture Tesseract 5 (`eng`) après agrandissement ×3 des images à 72 dpi : 0.46 s par page.

## Protocole

- **Gabarits jamais vus** : validation croisée en 5 plis de 10 gabarits. Dans chaque pli, 32 gabarits servent à l'entraînement, 8 à la validation (choix des seuils), 10 au test. Chaque facture est prédite une fois, par un modèle qui n'a jamais vu son gabarit.
- **Gabarits vus** : découpage d'origine des auteurs (protocole 1), restreint à notre quart.
- **Incertitude** : intervalles à 95 % par bootstrap sur les gabarits (2 000 tirages), et non sur les documents, qui ne sont pas indépendants au sein d'un gabarit.
- **Modèles** : règles écrites à la main (libellé + motif) ; XLM-R base (texte seul) ; LiLT-InfoXLM (texte + position). Même vocabulaire pour les deux modèles, plongements de mots gelés pour les deux (contrainte mémoire du Mac), 10 époques, une graine par pli.
- **Vérité** : valeur extraite du texte annoté de chaque zone ; un champ absent du gabarit doit être laissé vide, et compte comme juste s'il l'est.

## Exactitude, gabarits jamais vus

| Modèle | F1 par champ | Exactitude par champ | Exactitude document complet | Par pli (min – max) |
|---|---|---|---|---|
| Règles | 90,1 % [88,3 ; 92,0] | 87,5 % [85,1 ; 89,8] | 27,2 % [15,8 ; 39,4] | 19,2 – 38,8 % |
| XLM-R (texte seul) | 91,6 % [89,8 ; 93,3] | 92,4 % [90,1 ; 94,3] | 58,8 % [50,3 ; 66,5] | 45,8 – 72,4 % |
| LiLT (texte + position) | 92,7 % [91,1 ; 94,1] | 93,8 % [92,2 ; 95,2] | 63,2 % [55,4 ; 70,4] | 56,8 – 70,0 % |

### Par champ (exactitude, gabarits jamais vus)

| Champ | Règles | XLM-R (texte seul) | LiLT (texte + position) |
|---|---|---|---|
| `invoice_number` | 94,6 % | 97,2 % | 97,0 % |
| `issue_date` | 96,1 % | 97,2 % | 97,1 % |
| `supplier_name` | 32,0 % | 91,0 % | 94,4 % |
| `client_name` | 99,8 % | 72,6 % | 74,5 % |
| `total_ht` | 97,9 % | 98,0 % | 98,0 % |
| `total_tva` | 94,4 % | 94,8 % | 96,9 % |
| `total_ttc` | 97,3 % | 95,8 % | 98,9 % |

## Gabarits vus contre jamais vus, sur les mêmes factures

Les 325 factures de test du protocole 1 sont aussi prédites, dans la validation croisée, par un modèle qui n'a pas vu leur gabarit : la comparaison est appariée.

| Modèle | Gabarits vus | Jamais vus | Écart [IC 95 %] |
|---|---|---|---|
| Règles | 25,2 % | 25,2 % | 0,0 points [0,0 ; 0,0] |
| XLM-R (texte seul) | 68,6 % | 59,7 % | 8,9 points [2,8 ; 16,1] |
| LiLT (texte + position) | 68,9 % | 64,3 % | 4,6 points [0,6 ; 10,5] |

![Généralisation FATURA](figures/06_fatura_generalisation.png)


## Comparaisons appariées (exactitude document complet, gabarits jamais vus)

| Comparaison | Écart [IC 95 %] | p bilatéral (bootstrap) |
|---|---|---|
| LiLT (texte + position) − XLM-R (texte seul) | 4,5 points [0,7 ; 8,7] | 0.018 |
| LiLT (texte + position) − Règles | 36,1 points [24,4 ; 47,1] | 0.000 |
| XLM-R (texte seul) − Règles | 31,6 points [20,4 ; 43,1] | 0.000 |

## Avec nettoyage du libellé collé (règle ajoutée après examen des erreurs)

Sur les gabarits « Bill to:Nom », Tesseract lit « to:Patrick » en un seul mot : le modèle renvoie la bonne zone, libellé compris. Une règle déterministe retire ce préfixe, pour tous les extracteurs. Elle a été écrite après avoir vu les erreurs : ces chiffres sont une borne haute.

| Modèle | Exactitude document complet | Nom du client |
|---|---|---|
| Règles | 27,2 % [15,8 ; 39,4] | 99,8 % |
| XLM-R (texte seul) | 78,0 % [69,1 ; 86,3] | 97,4 % |
| LiLT (texte + position) | 84,4 % [76,6 ; 90,9] | 99,6 % |

LiLT − XLM-R après nettoyage : 6,4 points [1,0 ; 12,4], p = 0.018.


## Chaîne hybride : seuils fixés sur la validation

Score d'un document = minimum, sur ses champs, de la probabilité d'être juste (régression logistique sur la confiance du modèle et celle de l'OCR, apprise sur les gabarits de validation), et contrôles de format. Le contrôle HT + TVA = TTC est inutilisable : il n'est vérifié sur aucune facture FATURA (remises et arrondis du générateur). La ligne « seuil choisi sur le test » montre ce qu'aurait annoncé le protocole de la version précédente.

| Modèle | Cible | Seuil choisi sur | Sans intervention | Précision obtenue |
|---|---|---|---|---|
| XLM-R (texte seul) | 95,0 % | validation | 13,4 % [5,6 ; 23,0] | 90,2 % [83,0 ; 96,0] |
| XLM-R (texte seul) | 95,0 % | test | 14,0 % [6,3 ; 23,6] | 97,1 % [94,8 ; 99,0] |
| XLM-R (texte seul) | 98,0 % | validation | 13,4 % [5,6 ; 23,0] | 90,2 % [83,0 ; 96,0] |
| XLM-R (texte seul) | 98,0 % | test | 8,0 % [2,4 ; 15,5] | 98,5 % [96,0 ; 100,0] |
| LiLT (texte + position) | 95,0 % | validation | 21,3 % [11,2 ; 31,9] | 93,8 % [88,5 ; 97,8] |
| LiLT (texte + position) | 95,0 % | test | 20,4 % [11,4 ; 30,8] | 96,3 % [92,7 ; 98,6] |
| LiLT (texte + position) | 98,0 % | validation | 21,3 % [11,2 ; 31,9] | 93,8 % [88,5 ; 97,8] |
| LiLT (texte + position) | 98,0 % | test | 4,9 % [0,6 ; 10,9] | 99,2 % [98,2 ; 100,0] |

## Temps

| Modèle | Entraînement par pli (min) | Inférence (s/page) |
|---|---|---|
| Règles | 0.0 | 0.000 |
| XLM-R (texte seul) | 41.7 | 0.039 |
| LiLT (texte + position) | 48.4 | 0.051 |

## Limites

- FATURA est lui aussi généré : il répond à « tu as choisi la difficulté de tes gabarits », pas à « et sur de vraies factures ? ». Les libellés y varient peu (« Date », « Invoice Date », « TOTAL »).
- Anglais seulement ; CamemBERT n'a donc pas été évalué ici.
- Une graine par pli ; plongements gelés pour XLM-R et LiLT. L'entraînement complet et plusieurs graines sont prévus sur GPU.
- Les règles ont été écrites en regardant les libellés des 50 gabarits : elles sont avantagées sur le protocole « jamais vus ».

