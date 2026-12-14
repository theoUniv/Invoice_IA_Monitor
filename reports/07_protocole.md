# 07. Protocole sans fuite : seuils hors du test et comparaisons appariées

Commit `7ccdcfa`, graine 20261103. Mêmes prédictions que les rapports 02 à 04 (lecture numérisée, aucun réentraînement) ; seule la façon de fixer les seuils et de comparer change.

## 1. Chaîne hybride, seuils fixés sans les documents mesurés

Validation croisée répétée sur le jeu de test (20 répétitions × 5 plis) : la combinaison confiance du modèle + confiance de l'OCR et le seuil sont réglés sur 4/5 des documents, puis appliqués au 1/5 restant. Chaque document est donc accepté ou renvoyé par un seuil fixé sans lui. « Cible tenue » : part des répétitions où la précision mesurée atteint la cible. La colonne du rapport 04 rappelle le chiffre obtenu en choisissant le seuil sur le test.

| Modèle | Gabarits | Cible | Rapport 04 (seuil sur le test) | Sans intervention, seuil réglé à part [2,5 – 97,5 %] | Précision obtenue | Cible tenue |
|---|---|---|---|---|---|---|
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus | 95 % | 78,4 % | 78,3 % [77,7 % – 78,8 %] | 95,2 % | 85 % |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus | 98 % | 72,8 % | 69,6 % [58,3 % – 72,8 %] | 98,0 % | 60 % |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus | 99 % | non atteinte | 40,6 % [18,8 % – 59,5 %] | 98,5 % | 10 % |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | 95 % | 82,3 % | 82,3 % [82,3 % – 82,3 %] | 95,8 % | 100 % |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | 98 % | 78,6 % | 76,1 % [62,7 % – 78,5 %] | 98,5 % | 100 % |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | 99 % | 59,8 % | 31,2 % [7,2 % – 62,0 %] | 98,0 % | 10 % |
| CamemBERT ajusté (texte seul) | Gabarits vus | 95 % | 77,8 % | 77,7 % [77,1 % – 78,2 %] | 95,2 % | 85 % |
| CamemBERT ajusté (texte seul) | Gabarits vus | 98 % | 71,8 % | 68,4 % [57,2 % – 71,6 %] | 98,0 % | 55 % |
| CamemBERT ajusté (texte seul) | Gabarits vus | 99 % | non atteinte | 39,4 % [19,6 % – 58,9 %] | 98,5 % | 10 % |
| CamemBERT ajusté (texte seul) | Gabarits jamais vus | 95 % | 81,8 % | 81,8 % [81,8 % – 81,8 %] | 95,8 % | 100 % |
| CamemBERT ajusté (texte seul) | Gabarits jamais vus | 98 % | 78,2 % | 75,5 % [62,4 % – 78,1 %] | 98,5 % | 100 % |
| CamemBERT ajusté (texte seul) | Gabarits jamais vus | 99 % | 57,1 % | 22,9 % [0,0 % – 56,3 %] | 97,9 % | 20 % |

## 2. Comparaisons appariées (exactitude document complet, lecture numérisée)

Mêmes documents pour les deux extracteurs. « Seul A juste » : documents entièrement justes pour A et pas pour B. Test de McNemar exact (bilatéral) ; intervalle par bootstrap apparié sur les documents. Sur le découpage par gabarits, le jeu de test ne compte que 3 gabarits : l'intervalle porte sur ces documents, il ne dit rien d'autres gabarits.

| Gabarits | A − B | Écart [IC 95 %] | Seul A juste | Seul B juste | p (McNemar) | Documents |
|---|---|---|---|---|---|---|
| Gabarits vus | LiLT-InfoXLM ajusté (texte + position) − CamemBERT ajusté (texte seul) | +0,6 pt [-0,2 pt ; +1,6 pt] | 4 | 1 | 0.375 | 500 |
| Gabarits vus | LiLT-InfoXLM ajusté (texte + position) − Règles explicites généralistes | +23,6 pt [+19,8 pt ; +27,4 pt] | 118 | 0 | 6.02e-36 | 500 |
| Gabarits vus | CamemBERT ajusté (texte seul) − Règles explicites généralistes | +23,0 pt [+19,4 pt ; +26,8 pt] | 115 | 0 | 4.81e-35 | 500 |
| Gabarits vus | Règles explicites généralistes − Invoicer (chaîne actuelle) | +44,4 pt [+40,0 pt ; +48,8 pt] | 222 | 0 | 2.97e-67 | 500 |
| Gabarits jamais vus | LiLT-InfoXLM ajusté (texte + position) − CamemBERT ajusté (texte seul) | +1,3 pt [+0,4 pt ; +2,4 pt] | 6 | 0 | 0.0312 | 468 |
| Gabarits jamais vus | LiLT-InfoXLM ajusté (texte + position) − Règles explicites généralistes | +15,8 pt [+12,6 pt ; +19,0 pt] | 74 | 0 | 1.06e-22 | 468 |
| Gabarits jamais vus | CamemBERT ajusté (texte seul) − Règles explicites généralistes | +14,5 pt [+11,5 pt ; +17,7 pt] | 68 | 0 | 6.78e-21 | 468 |
| Gabarits jamais vus | Règles explicites généralistes − Invoicer (chaîne actuelle) | +70,9 pt [+67,1 pt ; +75,2 pt] | 332 | 0 | 2.29e-100 | 468 |

## 3. Chaîne figée face à 500 factures neuves

Nouvelle graine (21261103) : nouveaux émetteurs et clients, mêmes 12 gabarits. Lecture comme en production (1.05 s par page). Modèles du découpage « gabarits vus », réparation du numéro, combinaison des confiances et seuils réglés sur l'ancien jeu de test : rien n'est ajusté sur ces documents.

| Modèle | Document complet juste, brut | Après réparation du numéro | Cible | Sans intervention | Précision obtenue | Erreurs passées |
|---|---|---|---|---|---|---|
| lilt | 68,4 % | 81,8 % | 95,0 % | 82,0 % | 94,1 % | 24 / 410 |
| | | | 98,0 % | 75,6 % | 96,3 % | 14 / 378 |
| | | | 99,0 % | 19,8 % | 100,0 % | 0 / 99 |
| camembert | 67,4 % | 81,2 % | 95,0 % | 81,2 % | 94,3 % | 23 / 406 |
| | | | 98,0 % | 74,4 % | 96,5 % | 13 / 372 |
| | | | 99,0 % | 19,6 % | 100,0 % | 0 / 98 |
