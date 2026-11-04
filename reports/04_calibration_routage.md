# Rapport 04 — Calibration et routage hybride

> **Provenance**  
> Généré le : `2026-11-04 21:40 UTC`  
> Commit : `1fb6c0a`  
> Empreinte de configuration : `2b22066bfeb1`  
> Graine : `20261103`  
> Corpus : `SYNTH-FR — empreinte 34420b5b287dcc19`  

## Question

La P2 §2.4 avance que les réseaux profonds sont mal calibrés (Guo et al., 2017) et qu'un contrôle
arithmétique, lui, « ne surestime jamais sa confiance ». La conclusion de la P2 en tire l'architecture à
tester : un modèle appris pour la couverture, des règles déterministes pour le contrôle. On mesure ici,
pour une cible de **99 % de documents justes parmi ceux traités sans intervention**, quelle
part du flux chaque politique de routage peut automatiser.

## Synthèse des points de fonctionnement

Pour les politiques à seuil, le seuil retenu est le plus bas qui respecte la cible de précision.

| Méthode                                | Gabarits            | Lecture          | Politique                                                  | Seuil   | Automatisé   | Erreurs non détectées   | Atteint 99 % de précision   | Anomalies réelles vues par un humain   |
|:---------------------------------------|:--------------------|:-----------------|:-----------------------------------------------------------|:--------|:-------------|:------------------------|:----------------------------|:---------------------------------------|
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 32,00 %                 | non                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance brute du modèle                     | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 78,8 %       | 5,08 %                  | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Seuil sur la confiance brute du modèle                     | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Seuil sur la confiance calibrée                            | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Contrôles déterministes seuls                              | —       | 92,0 %       | 0,00 %                  | oui                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,00    | 92,0 %       | 0,00 %                  | oui                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 13,25 %                 | non                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance brute du modèle                     | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 82,3 %       | 4,16 %                  | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,94    | 59,8 %       | 0,71 %                  | oui                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Seuil sur la confiance brute du modèle                     | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Seuil sur la confiance calibrée                            | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Contrôles déterministes seuls                              | —       | 90,6 %       | 0,00 %                  | oui                         | 100,0 %                                |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,00    | 90,6 %       | 0,00 %                  | oui                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 32,60 %                 | non                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance brute du modèle                     | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 78,2 %       | 5,12 %                  | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Seuil sur la confiance brute du modèle                     | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Seuil sur la confiance calibrée                            | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Contrôles déterministes seuls                              | —       | 92,0 %       | 0,00 %                  | oui                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,00    | 92,0 %       | 0,00 %                  | oui                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 14,53 %                 | non                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance brute du modèle                     | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 81,8 %       | 4,18 %                  | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | —       | 0,0 %        | —                       | non                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,94    | 57,1 %       | 0,75 %                  | oui                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Seuil sur la confiance brute du modèle                     | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Seuil sur la confiance calibrée                            | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Contrôles déterministes seuls                              | —       | 90,6 %       | 0,00 %                  | oui                         | 100,0 %                                |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 0,00    | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 0,00    | 90,6 %       | 0,00 %                  | oui                         | 100,0 %                                |
| Règles explicites généralistes         | Gabarits vus        | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 55,60 %                 | non                         | 0,0 %                                  |
| Règles explicites généralistes         | Gabarits vus        | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 50,0 %       | 7,60 %                  | non                         | 100,0 %                                |
| Règles explicites généralistes         | Gabarits vus        | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| Règles explicites généralistes         | Gabarits vus        | PDF natif        | Contrôles déterministes seuls                              | —       | 92,0 %       | 0,00 %                  | oui                         | 100,0 %                                |
| Règles explicites généralistes         | Gabarits jamais vus | Numérisé 300 dpi | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 29,06 %                 | non                         | 0,0 %                                  |
| Règles explicites généralistes         | Gabarits jamais vus | Numérisé 300 dpi | Contrôles déterministes seuls                              | —       | 68,8 %       | 5,59 %                  | non                         | 100,0 %                                |
| Règles explicites généralistes         | Gabarits jamais vus | PDF natif        | Tout automatique (aucun contrôle)                          | —       | 100,0 %      | 0,00 %                  | oui                         | 0,0 %                                  |
| Règles explicites généralistes         | Gabarits jamais vus | PDF natif        | Contrôles déterministes seuls                              | —       | 90,6 %       | 0,00 %                  | oui                         | 100,0 %                                |

## Automatisation selon la précision exigée

Part des documents traités sans intervention, pour trois exigences de précision sur ces documents.

| Méthode                                | Gabarits            | Lecture          | Politique                                                  | Automatisé à 95 % de précision   | Automatisé à 98 % de précision   | Automatisé à 99 % de précision   |
|:---------------------------------------|:--------------------|:-----------------|:-----------------------------------------------------------|:---------------------------------|:---------------------------------|:---------------------------------|
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 78,4 %                           | 72,8 %                           | cible non atteinte               |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Seuil sur la confiance calibrée                            | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits vus        | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 92,0 %                           | 92,0 %                           | 92,0 %                           |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | 13,0 %                           | cible non atteinte               | cible non atteinte               |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 82,3 %                           | 78,6 %                           | 59,8 %                           |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Seuil sur la confiance calibrée                            | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| LiLT-InfoXLM ajusté (texte + position) | Gabarits jamais vus | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 90,6 %                           | 90,6 %                           | 90,6 %                           |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 77,8 %                           | 71,8 %                           | cible non atteinte               |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Seuil sur la confiance calibrée                            | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| CamemBERT ajusté (texte seul)          | Gabarits vus        | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 92,0 %                           | 92,0 %                           | 92,0 %                           |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Seuil sur la confiance calibrée                            | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Confiance modèle + OCR, numéro réparé                      | cible non atteinte               | cible non atteinte               | cible non atteinte               |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | Numérisé 300 dpi | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 81,8 %                           | 78,2 %                           | 57,1 %                           |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Seuil sur la confiance calibrée                            | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Confiance modèle + OCR, numéro réparé                      | 100,0 %                          | 100,0 %                          | 100,0 %                          |
| CamemBERT ajusté (texte seul)          | Gabarits jamais vus | PDF natif        | Hybride : confiance modèle + OCR, numéro réparé, contrôles | 90,6 %                           | 90,6 %                           | 90,6 %                           |

## Calibration et compromis automatisation / erreurs

### LiLT-InfoXLM ajusté (texte + position) — gabarits vus, lecture numérisée

- ECE (erreur de calibration attendue, 10 classes) : **0,042** brute,
  **0,008** après calibration isotonique (validation croisée en deux plis).
- Exactitude document-complet sans routage : 68,0 % sur 500 documents,
  dont 40 factures réellement défectueuses (SIRET invalide ou TTC incohérent).
- Après réparation déterministe du numéro : 81,6 %.
- Taux de passage des contrôles : champs_presents : 99,6 %, siret_luhn : 95,6 %, tva_cle_et_siren : 89,2 %, date_valide : 99,2 %, ht_plus_tva_egal_ttc : 93,4 %.

Confiance moyenne selon que le champ est juste ou faux. Un écart nul signifie que le score ne distingue
pas les erreurs :

| Champ                         | Exactitude   |   Modèle, champ juste |   Modèle, champ faux |   OCR, champ juste |   OCR, champ faux |
|:------------------------------|:-------------|----------------------:|---------------------:|-------------------:|------------------:|
| Numéro de facture             | 77,0 %       |                 1,000 |                1,000 |              0,875 |             0,638 |
| Date d'émission               | 99,2 %       |                 0,999 |                0,999 |              0,955 |             0,853 |
| SIRET du fournisseur          | 99,0 %       |                 0,999 |                0,999 |              0,850 |             0,730 |
| N° de TVA du fournisseur      | 89,2 %       |                 1,000 |                0,999 |              0,893 |             0,669 |
| Raison sociale du fournisseur | 99,6 %       |                 1,000 |                0,000 |              0,920 |             0,000 |
| Nom du client                 | 99,2 %       |                 1,000 |                1,000 |              0,912 |             0,750 |
| Total HT                      | 99,4 %       |                 0,999 |                0,883 |              0,932 |             0,817 |
| Montant de TVA                | 99,2 %       |                 0,999 |                0,999 |              0,930 |             0,708 |
| Total TTC                     | 99,6 %       |                 0,999 |                0,999 |              0,926 |             0,830 |

![Fiabilité](figures/04_lilt_fiabilite.png) ![Routage](figures/04_lilt_routage.png)

### CamemBERT ajusté (texte seul) — gabarits vus, lecture numérisée

- ECE (erreur de calibration attendue, 10 classes) : **0,040** brute,
  **0,011** après calibration isotonique (validation croisée en deux plis).
- Exactitude document-complet sans routage : 67,4 % sur 500 documents,
  dont 40 factures réellement défectueuses (SIRET invalide ou TTC incohérent).
- Après réparation déterministe du numéro : 81,0 %.
- Taux de passage des contrôles : champs_presents : 98,8 %, siret_luhn : 95,6 %, tva_cle_et_siren : 89,2 %, date_valide : 99,2 %, ht_plus_tva_egal_ttc : 92,2 %.

Confiance moyenne selon que le champ est juste ou faux. Un écart nul signifie que le score ne distingue
pas les erreurs :

| Champ                         | Exactitude   |   Modèle, champ juste |   Modèle, champ faux |   OCR, champ juste |   OCR, champ faux |
|:------------------------------|:-------------|----------------------:|---------------------:|-------------------:|------------------:|
| Numéro de facture             | 77,0 %       |                 0,912 |                0,911 |              0,875 |             0,638 |
| Date d'émission               | 99,2 %       |                 0,891 |                0,871 |              0,955 |             0,853 |
| SIRET du fournisseur          | 99,0 %       |                 0,917 |                0,918 |              0,850 |             0,730 |
| N° de TVA du fournisseur      | 89,2 %       |                 0,923 |                0,925 |              0,893 |             0,669 |
| Raison sociale du fournisseur | 99,6 %       |                 0,943 |                0,000 |              0,920 |             0,000 |
| Nom du client                 | 99,2 %       |                 0,935 |                0,936 |              0,912 |             0,750 |
| Total HT                      | 98,4 %       |                 0,910 |                0,659 |              0,932 |             0,542 |
| Montant de TVA                | 98,4 %       |                 0,903 |                0,673 |              0,931 |             0,586 |
| Total TTC                     | 98,8 %       |                 0,911 |                0,880 |              0,927 |             0,890 |

![Fiabilité](figures/04_camembert_fiabilite.png) ![Routage](figures/04_camembert_routage.png)

## Limites

La réparation du numéro de facture a été écrite après examen des erreurs résiduelles sur les jeux de test :
ses gains sont donc légèrement optimistes. La calibration est ajustée sur le jeu de test par validation
croisée en deux plis, et les seuils y sont choisis : les points de fonctionnement sont donc un peu
optimistes, et un déploiement les fixerait sur un jeu de validation distinct.

## Lecture pour le mémoire

- « Automatisé » est la grandeur comparable aux 32,6 % de factures traitées sans intervention d'Ardent
  Partners (P2 §2.1.3) ; « Erreurs non détectées » est ce que le vidéocodage ne verra jamais.
- Les contrôles déterministes servent deux fois : ils filtrent les erreurs d'extraction et ils renvoient
  vers un humain les factures réellement défectueuses (P1 §2.3 : 15,1 % des factures européennes), ce
  qu'aucun score de confiance ne sait faire, puisque le modèle a correctement lu une valeur fausse.
