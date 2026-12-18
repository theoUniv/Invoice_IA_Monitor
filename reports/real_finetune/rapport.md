# Ajustement sur factures réelles, cinq champs : résultats agrégés

> **Provenance**  
> Généré le : `2026-12-16 12:57 UTC`  
> Commit : `4caf16b`  
> Empreinte de configuration : `97e9a9bc3ce2`  
> Graine : `20261215`  
> Empreinte du découpage et des étiquettes : `4d37b9f7c8d1`  
> Empreintes des poids : CamemBERT `19d1aab8e672`, LiLT `f0d4be36d98f`  

## Protocole

- **Cible** : cinq champs du XML (numéro, date, total HT, montant de TVA, total TTC), avoirs probables écartés comme en 3.8.
- **Lecture** : toutes les pages ; couche texte du PDF si la page en a une, sinon Tesseract (300 ppp, Sauvola). L'essai 3.8 ne lisait que la première page et son résultat principal passait par Tesseract : ses chiffres ne sont pas directement comparables à ceux-ci. Toutes les méthodes sont donc refaites ici sur la même lecture et le même test.
- **Étiquetage faible** : chaque valeur du XML est cherchée dans les mots lus ; si elle apparaît plusieurs fois, l'occurrence dont le libellé correspond le mieux est retenue et les autres sont ignorées par la perte. Aucune étiquette n'a été vérifiée à la main.
- **Découpage par fournisseur** : 60 % des fournisseurs à l'entraînement, 20 % au réglage, 20 % au test. Les références qui partagent un même SIREN rare sont réunies avant le tirage.
- **Modèles** : mêmes hyperparamètres que sur SYNTH-FR (10 époques, plongements de mots de LiLT gelés), une seule graine. Le réglage ne sert qu'aux seuils de routage, pas au choix du modèle.
- **Incertitude** : intervalles à 95 % par bootstrap sur les fournisseurs (2 000 tirages), communs à toutes les méthodes pour les comparaisons appariées.

| Jeu | Factures | Fournisseurs | D'une page | Au moins une valeur retrouvée | Les cinq retrouvées |
|---|---|---|---|---|---|
| Entraînement | 652 | 238 | 370 | 99,7 % | 71,3 % |
| Réglage | 242 | 79 | 151 | 98,3 % | 67,4 % |
| Test | 223 | 79 | 122 | 100,0 % | 80,7 % |

Valeur retrouvée à l'entraînement, par champ : Numéro 87,4 %, Date 88,7 %, Total HT 96,2 %, Montant de TVA 86,2 %, Total TTC 96,8 %.

## Test, toutes les factures (223 factures, 79 fournisseurs)

Plafond de lecture, cinq valeurs présentes dans le texte lu : 87,0 % [75,0 ; 93,8].

| Méthode | F1 sur 5 champs | Cinq champs justes | Après réparation du numéro |
|---|---|---|---|
| Invoicer, chaîne actuelle | 0,118 [0,034 ; 0,185] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| Règles généralistes | 0,637 [0,472 ; 0,756] | 3,6 % [0,9 ; 8,8] | 3,6 % [0,9 ; 8,8] |
| CamemBERT ajusté sur SYNTH-FR | 0,381 [0,314 ; 0,427] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| LiLT ajusté sur SYNTH-FR | 0,323 [0,250 ; 0,427] | 0,4 % [0,0 ; 1,8] | 0,4 % [0,0 ; 1,8] |
| CamemBERT ajusté sur factures réelles | 0,893 [0,825 ; 0,938] | 59,6 % [38,8 ; 75,8] | 57,8 % [36,6 ; 75,1] |
| LiLT ajusté sur factures réelles | 0,552 [0,386 ; 0,692] | 14,8 % [0,5 ; 29,4] | 14,8 % [0,5 ; 29,4] |

| Champ (F1) | Valeur lisible | Invoicer, chaîne actuelle | Règles généralistes | CamemBERT ajusté sur SYNTH-FR | LiLT ajusté sur SYNTH-FR | CamemBERT ajusté sur factures réelles | LiLT ajusté sur factures réelles |
|---|---|---|---|---|---|---|---|
| Numéro | 97,3 % | 0,000 | 0,470 | 0,501 | 0,186 | 0,887 | 0,615 |
| Date | 97,8 % | 0,000 | 0,624 | 0,460 | 0,425 | 0,940 | 0,840 |
| Total HT | 95,5 % | 0,432 | 0,699 | 0,172 | 0,385 | 0,880 | 0,355 |
| Montant de TVA | 92,4 % | 0,000 | 0,581 | 0,303 | 0,284 | 0,798 | 0,334 |
| Total TTC | 97,8 % | 0,009 | 0,791 | 0,475 | 0,330 | 0,957 | 0,600 |

## Test, factures d'une page (122 factures, 44 fournisseurs)

Plafond de lecture, cinq valeurs présentes dans le texte lu : 91,0 % [72,5 ; 97,4].

| Méthode | F1 sur 5 champs | Cinq champs justes | Après réparation du numéro |
|---|---|---|---|
| Invoicer, chaîne actuelle | 0,166 [0,029 ; 0,231] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| Règles généralistes | 0,752 [0,537 ; 0,838] | 5,7 % [1,1 ; 19,0] | 5,7 % [1,1 ; 19,0] |
| CamemBERT ajusté sur SYNTH-FR | 0,422 [0,323 ; 0,474] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| LiLT ajusté sur SYNTH-FR | 0,284 [0,212 ; 0,464] | 0,8 % [0,0 ; 4,4] | 0,8 % [0,0 ; 4,4] |
| CamemBERT ajusté sur factures réelles | 0,931 [0,836 ; 0,968] | 71,3 % [36,4 ; 86,1] | 69,7 % [33,9 ; 85,3] |
| LiLT ajusté sur factures réelles | 0,668 [0,402 ; 0,787] | 25,4 % [0,0 ; 40,1] | 25,4 % [0,0 ; 40,1] |

| Champ (F1) | Valeur lisible | Invoicer, chaîne actuelle | Règles généralistes | CamemBERT ajusté sur SYNTH-FR | LiLT ajusté sur SYNTH-FR | CamemBERT ajusté sur factures réelles | LiLT ajusté sur factures réelles |
|---|---|---|---|---|---|---|---|
| Numéro | 99,2 % | 0,000 | 0,353 | 0,564 | 0,198 | 0,929 | 0,728 |
| Date | 97,5 % | 0,000 | 0,783 | 0,402 | 0,285 | 0,945 | 0,899 |
| Total HT | 100,0 % | 0,551 | 0,838 | 0,200 | 0,289 | 0,922 | 0,505 |
| Montant de TVA | 92,6 % | 0,000 | 0,755 | 0,353 | 0,194 | 0,868 | 0,540 |
| Total TTC | 100,0 % | 0,016 | 0,911 | 0,606 | 0,468 | 0,988 | 0,653 |

## Test, factures de plusieurs pages (101 factures, 42 fournisseurs)

Plafond de lecture, cinq valeurs présentes dans le texte lu : 82,2 % [67,1 ; 92,5].

| Méthode | F1 sur 5 champs | Cinq champs justes | Après réparation du numéro |
|---|---|---|---|
| Invoicer, chaîne actuelle | 0,053 [0,016 ; 0,099] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| Règles généralistes | 0,489 [0,381 ; 0,610] | 1,0 % [0,0 ; 3,7] | 1,0 % [0,0 ; 3,7] |
| CamemBERT ajusté sur SYNTH-FR | 0,332 [0,285 ; 0,388] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| LiLT ajusté sur SYNTH-FR | 0,370 [0,289 ; 0,443] | 0,0 % [0,0 ; 0,0] | 0,0 % [0,0 ; 0,0] |
| CamemBERT ajusté sur factures réelles | 0,847 [0,783 ; 0,896] | 45,5 % [30,5 ; 59,8] | 43,6 % [28,0 ; 57,8] |
| LiLT ajusté sur factures réelles | 0,407 [0,334 ; 0,488] | 2,0 % [0,0 ; 5,7] | 2,0 % [0,0 ; 5,7] |

| Champ (F1) | Valeur lisible | Invoicer, chaîne actuelle | Règles généralistes | CamemBERT ajusté sur SYNTH-FR | LiLT ajusté sur SYNTH-FR | CamemBERT ajusté sur factures réelles | LiLT ajusté sur factures réelles |
|---|---|---|---|---|---|---|---|
| Numéro | 95,0 % | 0,000 | 0,580 | 0,426 | 0,170 | 0,835 | 0,476 |
| Date | 98,0 % | 0,000 | 0,432 | 0,530 | 0,593 | 0,933 | 0,762 |
| Total HT | 90,1 % | 0,230 | 0,489 | 0,139 | 0,503 | 0,830 | 0,180 |
| Montant de TVA | 92,1 % | 0,000 | 0,365 | 0,244 | 0,390 | 0,715 | 0,071 |
| Total TTC | 95,0 % | 0,000 | 0,607 | 0,321 | 0,165 | 0,919 | 0,532 |

## Comparaisons appariées (test, 223 factures)

Écart en points, première méthode moins seconde, sur les mêmes factures et les mêmes tirages de fournisseurs. Un intervalle qui exclut zéro indique un écart établi.

| Comparaison | Cinq champs justes | Exactitude par champ |
|---|---|---|
| CamemBERT ajusté sur factures réelles − Règles généralistes | +56,1 [33,5 ; 73,7] | +34,4 [26,3 ; 46,1] |
| LiLT ajusté sur factures réelles − Règles généralistes | +11,2 [-7,0 ; 27,4] | -2,5 [-10,4 ; 3,0] |
| CamemBERT ajusté sur factures réelles − CamemBERT ajusté sur SYNTH-FR | +59,6 [38,8 ; 75,8] | +49,8 [42,7 ; 55,0] |
| LiLT ajusté sur factures réelles − LiLT ajusté sur SYNTH-FR | +14,3 [-0,6 ; 29,3] | +18,9 [-4,0 ; 39,3] |
| LiLT ajusté sur factures réelles − CamemBERT ajusté sur factures réelles | -44,8 [-53,5 ; -36,2] | -37,0 [-49,1 ; -27,4] |

## Routage à cinq champs

Accepter une facture exige les cinq champs, une date valide, HT + TVA = TTC et un score au-dessus du seuil. Ni le SIRET ni le numéro de TVA ne sont exigés, contrairement à la chaîne de 3.8. Combinaison des confiances et seuils appris sur le jeu de réglage seul.

| Méthode | Précision visée | Automatisées (réglage) | Automatisées (test) | Précision obtenue (test) | Erreurs passées / acceptées |
|---|---|---|---|---|---|
| CamemBERT ajusté sur factures réelles | 95 % | 21,5 % | 45,3 % [25,5 ; 60,5] | 89,1 % [67,2 ; 97,9] | 11 / 101 |
| CamemBERT ajusté sur factures réelles | 98 % | 12,8 % | 40,4 % [19,3 ; 57,4] | 90,0 % [65,8 ; 97,8] | 9 / 90 |
| LiLT ajusté sur factures réelles | 95 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |
| LiLT ajusté sur factures réelles | 98 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |
| LiLT ajusté sur SYNTH-FR | 95 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |
| LiLT ajusté sur SYNTH-FR | 98 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |
| CamemBERT ajusté sur SYNTH-FR | 95 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |
| CamemBERT ajusté sur SYNTH-FR | 98 % | aucun seuil n'atteint la cible | 0 % | — | 0 / 0 |

Contrôles seuls (sans seuil de confiance) :

| Méthode | Passent les contrôles | Dont cinq champs justes |
|---|---|---|
| Règles généralistes | 7,6 % [2,8 ; 16,5] | 47,1 % [16,7 ; 90,9] |
| LiLT ajusté sur SYNTH-FR | 2,7 % [0,4 ; 7,2] | 16,7 % [0,0 ; 100,0] |
| CamemBERT ajusté sur factures réelles | 65,0 % [46,0 ; 78,9] | 89,0 % [71,3 ; 97,3] |
| LiLT ajusté sur factures réelles | 17,0 % [1,7 ; 32,3] | 86,8 % [16,7 ; 94,3] |

## Limites

- Le test compte 79 fournisseurs, mais les trois plus gros pèsent 36,8 % des factures : les intervalles sont larges pour cette raison.
- Une seule entreprise destinataire, un seul tirage du découpage, une seule graine d'entraînement.
- La référence est le XML : une erreur de saisie y compte comme une erreur du modèle.
- Les étiquettes d'entraînement sont déduites du XML, pas posées par un annotateur.
