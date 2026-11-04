# Rapport 03 — Du champ au document : la loi pⁿ

> **Provenance**  
> Généré le : `2026-11-04 21:40 UTC`  
> Commit : `1fb6c0a`  
> Empreinte de configuration : `2b22066bfeb1`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## La loi combinatoire vérifiée sur Invoicer (H4)

La P1 §2.5.3 et la P2 §2.1.2 posent que, si n champs sont extraits chacun avec une exactitude p et que les
erreurs sont indépendantes, la part de documents entièrement corrects vaut pⁿ. Le tableau confronte cette
prédiction (produit des exactitudes par champ) à la mesure directe sur neuf champs.

| Méthode                                   | Lecture          | Exactitude moyenne par champ (p)   | pⁿ (indépendance, produit des p par champ)   | Document-complet observé   | Observé − pⁿ (points)   |
|:------------------------------------------|:-----------------|:-----------------------------------|:---------------------------------------------|:---------------------------|:------------------------|
| Invoicer (chaîne actuelle)                | PDF natif        | 7,1 %                              | 0,0 %                                        | 0,0 %                      | 0,0                     |
| Invoicer (chaîne actuelle)                | Numérisé 300 dpi | 6,7 %                              | 0,0 %                                        | 0,0 %                      | 0,0                     |
| Invoicer, étape silver (regex + spaCy sm) | PDF natif        | 11,0 %                             | 0,0 %                                        | 0,0 %                      | 0,0                     |
| Invoicer, étape silver (regex + spaCy sm) | Numérisé 300 dpi | 11,1 %                             | 0,0 %                                        | 0,0 %                      | 0,0                     |
| LAD à gabarits (paramétrage par émetteur) | PDF natif        | 98,4 %                             | 86,5 %                                       | 87,0 %                     | 0,5                     |
| LAD à gabarits (paramétrage par émetteur) | Numérisé 300 dpi | 83,4 %                             | 18,3 %                                       | 24,6 %                     | 6,3                     |
| Règles explicites généralistes            | PDF natif        | 100,0 %                            | 100,0 %                                      | 100,0 %                    | 0,0                     |
| Règles explicites généralistes            | Numérisé 300 dpi | 87,4 %                             | 27,8 %                                       | 44,4 %                     | 16,6                    |
| CamemBERT ajusté (texte seul)             | PDF natif        | 100,0 %                            | 100,0 %                                      | 100,0 %                    | 0,0                     |
| CamemBERT ajusté (texte seul)             | Numérisé 300 dpi | 95,4 %                             | 63,8 %                                       | 67,4 %                     | 3,6                     |
| LiLT-InfoXLM ajusté (texte + position)    | PDF natif        | 100,0 %                            | 100,0 %                                      | 100,0 %                    | 0,0                     |
| LiLT-InfoXLM ajusté (texte + position)    | Numérisé 300 dpi | 95,7 %                             | 65,5 %                                       | 68,0 %                     | 2,5                     |

![Loi pⁿ](figures/03_loi_pn.png)

## Les erreurs sont-elles indépendantes ?

![Corrélation des erreurs](figures/03_correlation_erreurs.png)

Corrélation moyenne entre erreurs de deux champs : **0,010** ;
paires les plus corrélées : Numéro de facture / N° de TVA du fournisseur (0,18); Numéro de facture / Total TTC (0,12); N° de TVA du fournisseur / Nom du client (0,11).
Une corrélation positive signifie que les erreurs se concentrent sur les mêmes documents : l'exactitude
document-complet observée est alors **supérieure** à pⁿ, la loi d'indépendance étant pessimiste.

## Lecture pour le mémoire

- Le gain qui compte pour l'entreprise se lit dans la colonne « document-complet » : c'est la part de
  documents qu'aucun opérateur n'a besoin d'ouvrir.
- L'écart entre observé et pⁿ mesure la dépendance entre erreurs ; il conditionne la traduction d'un
  gain par champ en gain opérationnel (règle de méthode énoncée en P2 §2.1.3).
