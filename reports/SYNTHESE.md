# Synthèse des résultats pour la Partie 3 du mémoire

Ce document résume les rapports 00 à 05 et dit, hypothèse par hypothèse, ce qui est confirmé, nuancé ou non
établi. Les chiffres viennent de ces rapports, qui donnent le protocole, les intervalles de confiance et la
provenance. Toutes les mesures portent sur le corpus synthétique SYNTH-FR : les niveaux absolus sont une borne
haute, les écarts entre méthodes sont l'objet de la mesure.

## Le résultat central

Sur des factures numérisées, la chaîne hybride (LiLT pour localiser, réparation déterministe du numéro,
confiance du modèle et de l'OCR, contrôles déterministes) traite sans intervention **69,6 % des documents
[58,3 ; 72,8] pour une précision visée de 98 %**, seuils réglés hors des documents mesurés (rapport 07 ; 72,8 %
avec des seuils choisis sur le test). Sur 500 factures neuves, la chaîne figée en traite 75,6 % à 96,3 % de
précision : les seuils perdent un à deux points de précision hors de leur jeu de réglage. Elle envoie vers un
humain 100 % des factures réellement défectueuses. Sans routage, 32,0 % des
documents contiennent au moins un champ faux. La chaîne actuelle d'Invoicer ne produit aucun document
entièrement juste sur ces gabarits.

Aucune brique seule n'atteint ce point : sur ce jeu, la confiance calibrée du modèle plafonne à 72,4 % de
précision, la confiance du modèle et de l'OCR à 93,1 %, et les contrôles seuls à 94,9 %. C'est la thèse annoncée en
conclusion de la Partie 2 : la question n'est pas de choisir entre règles et apprentissage, mais de placer chacun.

## Hypothèse par hypothèse

| Id | Annoncé dans le mémoire | Verdict | Mesure | Rapport |
|---|---|---|---|---|
| H1 | Le prétraitement pèse lourd (P2 §1.5.2) | Confirmé, avec une nuance | Page photographiée : 14,7 % de documents lisibles avec le seuil fixe d'Invoicer, 58,7 % avec Sauvola | 01 |
| H2 | Une règle simple bat un modèle de langue généraliste (P2 §1.5.3) | Confirmé | Raison sociale, numérisé : F1 de 0,034 (spaCy sm) et 0,129 (lg), contre 0,978 pour la règle | 02 |
| H3 | Le gain de l'apprentissage est un gain de couverture (P2 §1.2.3) | Confirmé pour la LAD ; écart de 5 points non reproduit | À documents identiques, LAD : F1 de 0,918 à 0,010. Modèles appris : 0,985 dans les deux cas | 02 |
| H4 | L'exactitude document-complet est bien inférieure à celle par champ (P2 §2.1.2) | Confirmé ; pⁿ est pessimiste | LiLT : 95,7 % par champ, 68,0 % par document, pⁿ prédit 65,5 %. Règles : 44,4 % observé, 27,8 % prédit | 03 |
| H5 | Modèles surconfiants, contrôles déterministes utiles (P2 §2.4) | Confirmé | LiLT : confiance proche de 1,00 pour 96 % d'exactitude, ECE 0,042 puis 0,008 après calibration | 04 |
| H6 | Le coût marginal par page est faible (P2 §1.4) | Confirmé, coûts à sourcer | Tesseract 1,1 s/page, LiLT 0,07 s/page sur MacBook Air M2 | 05 |
| — | Contre-épreuve externe (FATURA, 50 gabarits) | Confirme H3 et H4 | Gabarits jamais vus : LiLT 63,2 %, XLM-R 58,8 %, règles 27,2 % de factures entièrement justes | 06 |
| H7 | Classification et recherche sémantique | Non traité | Lot optionnel non réalisé | — |

## Ce qu'il faut écrire avec prudence

Ces points nuancent ou contredisent ce que les parties 1 et 2 laissent attendre.

1. **Résolution (P2 §1.5.2).** Le mémoire cite une perte de 12 à 25 points sous 150 dpi. On mesure une perte de
   21 à 29 points avec le seuil fixe d'Invoicer, mais de 3 à 6 points seulement avec le meilleur prétraitement.
   L'effet dépend donc de la binarisation.
2. **Binariser n'est pas toujours utile.** Sur un document propre, ne rien faire est le meilleur choix, surtout à
   basse résolution. Sauvola gagne sur les pages numérisées et photographiées, au prix d'un CER plus élevé
   (13,8 % contre 6,3 % avec le seuil fixe, en numérisé 300 dpi).
3. **Les moteurs profonds ne dominent pas partout (P2 §2.3.1).** Sur page propre, Tesseract reste devant en
   documents lisibles (70,0 % contre 43,3 % pour docTR), et il est 10 à 40 fois plus rapide. docTR est stable
   sur page photographiée (56,7 %), mais Tesseract avec Sauvola atteint 58,7 %, sur un échantillon différent.
4. **Gabarits jamais vus (P2 §1.2.3).** Sur SYNTH-FR, la perte mesurée est nulle ; sur FATURA (50 gabarits,
   rapport 06), elle est de 8,9 points pour XLM-R et de 4,6 points pour LiLT, ce qui rejoint les cinq points de la
   partie 2. Sur SYNTH-FR seul, la perte était nulle, pas de cinq points. Ne l'écris pas comme une
   généralisation parfaite : trois gabarits écartés seulement, un vocabulaire de libellés partagé avec
   l'entraînement, et 108 documents appariés. Le corpus est trop régulier pour trancher ce point.
5. **Sur SYNTH-FR, LiLT n'apporte rien de mesurable face à CamemBERT** (+0,6 point, p = 0,38). Sur FATURA, où la
   mise en page varie davantage, LiLT bat XLM-R (même vocabulaire, texte seul) de 4,5 points [0,7 ; 8,7].
   Sur SYNTH-FR : 68,0 % contre 67,4 %, intervalles qui se recouvrent. Les
   deux touchent le plafond de lecture sur les documents appariés. Par ailleurs, LiLT a été entraîné avec ses
   plongements gelés, faute de mémoire. On ne peut donc pas conclure sur l'apport de la position.
6. **Le facteur limitant est la lecture, pas l'extraction.** Sur le jeu de test, 71,8 % des documents ont leurs neuf
   valeurs correctement lues : c'est le plafond de tout extracteur. Le champ le plus touché est le numéro de
   facture (O lu pour 0, filet de tableau collé).
7. **La confiance du modèle ne voit pas les erreurs de lecture.** Sur le numéro de facture, LiLT affiche 1,000 que
   le champ soit juste ou faux, car il trouve la bonne zone même quand l'OCR y a mal lu. La confiance de l'OCR,
   elle, distingue les deux cas (0,875 contre 0,638). Cet argument pour la combinaison n'est pas dans le mémoire.
8. **Ne compare pas directement à Ardent Partners.** Les 32,6 % de la P2 §2.1.3 incluent des causes métier
   (commandes introuvables, litiges) absentes d'un corpus synthétique. Le chiffre de 72,8 % n'est pas un gain de
   40 points sur le marché.
9. **Invoicer à 0 % ne veut pas dire que son code est mauvais.** Sur ses 50 documents, la chaîne renseigne ses neuf
   champs dans 100 % des cas. Elle échoue parce que ses expressions régulières sont écrites pour un seul gabarit :
   c'est l'illustration du premier verrou.

## Points de fonctionnement de la chaîne hybride

Lecture numérisée, part des documents traités sans intervention. Les deux lignes portent sur des jeux de test
différents et ne se comparent pas entre elles.

| Modèle et jeu de test | 95 % de précision | 98 % | 99 % |
|---|---|---|---|
| LiLT, 12 gabarits vus | 78,4 % | 72,8 % | cible non atteinte |
| LiLT, 3 gabarits jamais vus | 82,3 % | 78,6 % | 59,8 % |
| CamemBERT, 12 gabarits vus | 77,8 % | 71,8 % | cible non atteinte |
| CamemBERT, 3 gabarits jamais vus | 81,8 % | 78,2 % | 57,1 % |

Ces points sont un peu optimistes : les seuils sont choisis sur le jeu de test. Le rapport 07 les recalcule avec
des seuils réglés à part (69,6 % au lieu de 72,8 % à 98 %) et vérifie sur 500 factures neuves que la réparation
du numéro, écrite après examen des erreurs, généralise (68,4 % → 81,8 % de documents justes).

## Correspondance avec le plan de la Partie 3

- **Chapitre 1, présentation et périmètre** : rapport 00, `PILOTAGE.md` §3 (audit de la chaîne Invoicer).
- **Chapitre 2, implémentation du pipeline** : `PILOTAGE.md` §6 et §11, code `src/gedbench`, `dags/gedbench_pipeline.py`.
- **Chapitre 3, évaluation** : rapports 01 à 05, figures dans `figures/`.

## Limites à reprendre dans « Bilan et perspectives »

- Aucune facture réelle n'a été évaluée (choix de confidentialité). FATURA, jeu externe lui aussi généré, sert de
  contre-épreuve (rapport 06). C'est la limite principale.
- Documents d'une page, sans écriture manuscrite ni tampon.
- Les coûts du rapport 05 reposent sur des hypothèses à sourcer (`configs/default.yaml`, section `cost`).
- Spark tourne en mode local sur une seule machine : le passage à l'échelle est prévu par le code, pas mesuré.
- Le DAG Airflow est écrit mais n'a pas été exécuté.
- Les scores annoncés de spaCy (81,3 et 83,9) viennent du mémoire ; les modèles mesurés sont en version 3.8.0.
