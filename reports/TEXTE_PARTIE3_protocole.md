# Partie 3 : texte de remplacement pour le protocole d'évaluation et la validation externe

Ce texte remplace, dans le chapitre 3 (évaluation), la présentation du protocole et les passages qui
citent les points de fonctionnement de la chaîne hybride. Il ajoute une section sur le jeu externe
FATURA et complète les limites. Les chiffres viennent des rapports `02`, `04`, `06_fatura` et
`07_protocole` ; chaque valeur est suivie de son intervalle de confiance à 95 % entre crochets. La mise
en forme (numérotation, renvois, tableaux) reste à adapter au document final.

## Où placer chaque bloc dans le mémoire (version Drive du 13/12)

| Bloc de ce fichier | Emplacement dans le mémoire | Action |
|---|---|---|
| 3.x Protocole d'évaluation | P3, ch. 3, **3.1 Protocole et métriques** | Ajouter après le paragraphe existant |
| 3.x+1, tableau et commentaire des seuils | P3, ch. 3, **3.5 Calibration et routage** | Remplacer la phrase « 72,8 % » du début, la ligne « Hybride » du tableau et le paragraphe « H5 est confirmée, avec trois réserves » |
| 3.x+1, comparaisons appariées | P3, ch. 3, **3.3 L'extraction** | Remplacer le paragraphe « Enfin, LiLT n'apporte rien de mesurable face à CamemBERT » |
| 3.x+2 Chaîne figée, factures neuves | P3, ch. 3, **fin de 3.5** | Ajouter comme dernière sous-partie |
| 3.x+3 FATURA | **Nouvelle section 3.6**, avant « Débit et coût par page » | Insérer ; renuméroter 3.6 → 3.7 et 3.7 Synthèse → 3.8 |
| Phrase « La perte de cinq points mesurée par CloudScan… nulle » | P3, ch. 3, 3.3 | Garder, et ajouter : « Sur FATURA (section 3.6), avec 50 gabarits, cette perte est bien mesurée : 4,6 à 8,9 points. » |
| Synthèse | 3.7 (futur 3.8) | Ligne H3 : « Confirmée ; perte reproduite sur FATURA (4,6 à 8,9 points) » ; ligne H5 et ligne « Précision du routage » : « Hybride : 69,6 % du flux à 98 % visés (seuils hors test) » ; ajouter une ligne FATURA |
| Limites | Bilan, **Les limites de l'étude** | Remplacer le paragraphe « La deuxième limite tient au protocole » ; compléter la première limite avec la phrase sur FATURA |
| Difficultés rencontrées | Bilan, **Les difficultés rencontrées** | Fusionner avec le texte existant (éviter les doublons sur les 16 Go et la veille) |
| Perspectives | Bilan, **Perspectives** | Retirer « avec des seuils fixés sur un jeu de validation distinct » (c'est fait) ; garder « réentraîner LiLT sans geler ses plongements » |
| Notes 1 à 3 | Notes de bas de page | Note 1 aussi dans la bibliographie |
| Glossaire | **Glossaire** en fin de mémoire | Ajouter les 11 entrées |

Le chiffre 72,8 % apparaît aussi dans le **Résumé**, l'**Abstract**, l'introduction du **Bilan** et la
**Conclusion** : le remplacer par « près de 70 % des documents pour une précision visée de 98 %, seuils
fixés hors du jeu de test » (en anglais : « about 70% of documents at a 98% target precision, with
thresholds set outside the test set »).

---

## 3.x Protocole d'évaluation

### Deux jeux de documents, deux rôles

L'évaluation repose sur deux corpus aux rôles distincts.

**SYNTH-FR** est le corpus construit pour ce mémoire : 2 000 documents en français (1 556 factures et
444 devis), 12 gabarits, 150 émetteurs, avec la vérité terrain de chaque champ et sa position. Parce
qu'il est généré, il permet de faire varier un seul facteur à la fois (résolution, dégradation,
binarisation, gabarit) et de connaître la réponse exacte. C'est l'outil des mesures contrôlées : effet
du prétraitement, comparaison des moteurs de lecture, des méthodes d'extraction et des politiques de
routage. Les données de l'entreprise n'ont pas été utilisées, pour des raisons de confidentialité.

**FATURA** (Limam, Dhiaf et Kessentini, 2023 ; licence CC BY 4.0)[^1] est un jeu public de 10 000 factures
en anglais réparties en 50 gabarits. Il sert de contre-épreuve : ses gabarits ont été conçus par
d'autres, ce qui répond à l'objection principale contre un corpus synthétique maison, à savoir que
l'auteur aurait choisi lui-même la difficulté de son propre test. Un quart en est retenu (50
exemplaires tirés au hasard dans chacun des 50 gabarits, soit 2 500 factures) et les sept champs
d'Invoicer qu'il contient[^2] ; il ne porte ni SIRET ni numéro de TVA intracommunautaire.

### Ce qui sépare l'entraînement, le réglage et la mesure

Trois règles encadrent toutes les mesures.

1. **Les seuils ne sont jamais choisis sur les documents qui servent à les mesurer.** La chaîne
   hybride accepte un document si la probabilité estimée que tous ses champs soient justes dépasse un
   seuil. Ce seuil, et la combinaison des confiances qui produit cette probabilité, sont réglés sur une
   partie des documents, puis appliqués tels quels à une autre. Sur SYNTH-FR, faute de jeu de
   validation dédié, la procédure retenue est une validation croisée répétée sur le jeu de test (5 plis, 20
   répétitions) : chaque document est accepté ou renvoyé par un seuil fixé sans lui. Sur FATURA, le
   seuil est réglé sur des gabarits de validation distincts de ceux du test.
2. **Les gabarits de test sont disjoints de ceux de l'entraînement** quand la mesure porte sur la
   généralisation. Sur FATURA, une validation croisée en 5 plis de 10 gabarits fait que chaque facture
   est prédite une fois, par un modèle qui n'a jamais vu son gabarit ; dans chaque pli, 32 gabarits
   servent à l'entraînement et 8 à la validation.
3. **Une règle écrite après examen des erreurs est évaluée sur des documents neufs.** La réparation
   déterministe du numéro de facture a été mise au point en regardant les erreurs du jeu de test. La
   chaîne complète, figée, est donc appliquée à 500 factures générées après coup, avec une autre graine
   (section 3.x+2).

### Incertitude et comparaisons

Chaque proportion est accompagnée d'un intervalle de confiance à 95 % obtenu par rééchantillonnage
(bootstrap). Sur FATURA, ce sont les gabarits qui sont rééchantillonnés, et non les documents : deux factures d'un même
gabarit ne sont pas deux observations indépendantes, et traiter les documents comme indépendants
donnerait des intervalles trop étroits. Quand deux méthodes sont comparées, elles le sont sur les mêmes
documents : test de McNemar exact sur SYNTH-FR, bootstrap apparié par gabarit sur FATURA. Un écart n'est
commenté comme une différence que si son intervalle exclut zéro.

---

## 3.x+1 Ce que change un réglage des seuils séparé du test

La version précédente de ce chapitre choisissait le seuil de la chaîne hybride sur le jeu de test, puis
lisait sur ce même jeu la part de documents traités sans intervention. Le chiffre obtenu est optimiste
par construction : le seuil est ajusté aux documents qu'il juge. Le tableau suivant reprend ces points de
fonctionnement avec un seuil réglé à part (LiLT, gabarits vus, lecture numérisée, 500 documents).

| Précision visée | Seuil choisi sur le test (ancienne mesure) | Seuil réglé à part : sans intervention | Précision obtenue | Répétitions où la cible est tenue |
|---|---|---|---|---|
| 95 % | 78,4 % | 78,3 % [77,7 ; 78,8] | 95,2 % | 85 % |
| 98 % | 72,8 % | 69,6 % [58,3 ; 72,8] | 98,0 % | 60 % |
| 99 % | non atteinte | 40,6 % [18,8 ; 59,5] | 98,5 % | 10 % |

Trois enseignements en découlent. À 95 % de précision visée, le réglage séparé ne change presque rien :
ce point de fonctionnement est robuste. À 98 %, la part traitée sans intervention passe de 72,8 % à
**69,6 %**, et surtout elle varie fortement selon les documents qui ont servi au réglage (de 58 % à
73 %) ; la précision visée n'est tenue que dans 60 % des répétitions, la précision moyenne restant à
98,0 %. À 99 %, la cible n'est pas tenue de façon fiable. Quelques centaines de documents ne
permettent pas de garantir une précision de 99 % : il faudrait davantage de documents de réglage, ou accepter une
part plus faible de traitement automatique.

Le chiffre à retenir pour le cas Invoicer est donc : **sur des gabarits connus, environ 70 % des
factures numérisées peuvent être traitées sans intervention pour une précision visée de 98 %**, avec une
incertitude de plusieurs points qui dépend de la taille du jeu de réglage. Le constat qualitatif du
chapitre est inchangé : aucune brique seule n'atteint ce niveau, et c'est la combinaison de la
confiance du modèle, de la confiance de l'OCR et des contrôles déterministes qui le permet.

Les comparaisons appariées précisent aussi le rapport 02. Sur les gabarits vus, l'écart entre LiLT et
CamemBERT n'est pas significatif (+0,6 point [−0,2 ; +1,6] ; 4 documents justes pour LiLT seul, 1 pour
CamemBERT seul ; p = 0,38). Sur les trois gabarits écartés, LiLT fait mieux (+1,3 point [+0,4 ; +2,4] ;
6 documents contre 0 ; p = 0,03), mais trois gabarits ne permettent pas de généraliser : c'est l'objet
de la section suivante. Les écarts entre modèles appris et règles (+23,6 points sur les gabarits vus,
+15,8 sur les gabarits jamais vus) et entre règles généralistes et chaîne actuelle d'Invoicer (+44,4 et
+70,9 points) sont, eux, très largement établis (p < 10⁻²⁰).

---

## 3.x+2 La chaîne figée face à des documents neufs

Deux éléments de la chaîne hybride ont été mis au point en regardant le jeu de test : la réparation
déterministe du numéro de facture, et le réglage des seuils. Pour vérifier qu'ils ne sont pas taillés
sur mesure pour ces documents, 500 factures neuves ont été générées après coup, avec une autre graine
(nouveaux émetteurs, nouveaux clients, mêmes 12 gabarits), lues dans les conditions de production. La chaîne
leur a été appliquée sans aucune retouche : modèles déjà entraînés, réparation inchangée,
combinaison des confiances et seuils réglés sur l'ancien jeu de test.

**La réparation du numéro tient.** Avec LiLT, la part de factures entièrement justes passe de 68,4 % à
**81,8 %** [78,4 ; 85,1] sur les documents neufs, contre 68,0 % puis 81,6 % sur le jeu où la règle a
été écrite. Le gain de 13 points n'était donc pas un artefact du jeu de test. CamemBERT donne le même
résultat (67,4 % puis 81,2 %).

**Les seuils perdent un à deux points de précision.** Réglée pour 98 % de précision, la chaîne traite
sans intervention **75,6 %** des factures neuves, mais la précision obtenue est de **96,3 %** [93,9 ;
97,8] : 14 factures fausses passent sur 378 acceptées. Réglée pour 95 %, elle obtient 94,1 % [91,4 ;
96,0]. Réglée pour 99 %, elle ne laisse passer aucune erreur (99 factures acceptées sur 99 justes) mais
ne traite plus que 19,8 % des factures. Ce glissement est attendu : un seuil réglé sur 500 documents
porte l'incertitude de ces 500 documents. Pour un déploiement, la conséquence est simple : il faut
viser une précision un peu au-dessus de celle qui doit être garantie, ou régler les seuils sur un jeu plus
grand, et surveiller la précision réelle sur un échantillon contrôlé par un humain.

---

## 3.x+3 Contre-épreuve sur un jeu externe : FATURA

### Résultats sur des gabarits jamais vus

| Méthode | F1 par champ | Factures entièrement justes | Selon le pli |
|---|---|---|---|
| Règles (libellé + motif) | 90,1 % [88,3 ; 92,0] | 27,2 % [15,8 ; 39,4] | 19 – 39 % |
| XLM-R (texte seul) | 91,6 % [89,8 ; 93,3] | 58,8 % [50,3 ; 66,5] | 46 – 72 % |
| LiLT (texte et position) | 92,7 % [91,1 ; 94,1] | 63,2 % [55,4 ; 70,4] | 57 – 70 % |

XLM-R et LiLT partagent le même vocabulaire et ont été entraînés dans les mêmes conditions (dix
époques, plongements de mots gelés pour les deux) : seule l'information de position les distingue.
Les règles sont fortes champ par champ, car les libellés de FATURA varient peu (« Date », « Invoice
Date », « TOTAL »), mais elles ne trouvent pas le fournisseur, qui n'a pas de libellé sur la plupart des
gabarits : c'est ce champ qui fait chuter leur exactitude au document.

### Trois constats

**1. La position apporte un gain mesurable quand la mise en page change.** Sur les mêmes factures, LiLT
fait mieux que XLM-R de **4,5 points** [0,7 ; 8,7] (p = 0,02). Sur SYNTH-FR, l'écart entre LiLT et
CamemBERT n'était pas significatif ; avec 50 gabarits au lieu de 12, il le devient. Ce résultat confirme,
dans un cadre contrôlé, l'argument de la partie 2 en faveur des modèles qui apprennent la mise en page.

**2. Un gabarit jamais vu coûte des points, comme l'annonçait la partie 2.** Les 325 factures de test du
découpage d'origine des auteurs (gabarits vus) sont aussi prédites, dans la validation croisée, par un
modèle qui n'a pas vu leur gabarit. XLM-R y perd **8,9 points** [2,8 ; 16,1] et LiLT **4,6 points**
[0,6 ; 10,5]. Sur SYNTH-FR, cette perte n'était pas mesurable, faute de diversité. L'ordre de grandeur
rejoint les cinq points cités en partie 2 (protocole de CloudScan)[^3]. La perte de LiLT est environ deux
fois plus faible que celle du modèle texte seul, mais les deux intervalles se recouvrent : cette
différence entre les pertes n'est pas établie.

**3. Des seuils réglés sur certains gabarits ne se transposent pas exactement à d'autres.** Réglée sur
les 8 gabarits de validation de chaque pli pour viser 95 % de précision, la chaîne hybride à base de
LiLT n'obtient que **93,8 %** [88,5 ; 97,8] sur les gabarits de test, pour **21,3 %** de factures
traitées sans intervention [11,2 ; 31,9]. Deux raisons à cela : la confiance d'un modèle se dérègle sur
une mise en page qu'il ne connaît pas, et le contrôle arithmétique HT + TVA = TTC, pilier de la chaîne
sur SYNTH-FR, est inutilisable sur FATURA, où il n'est vérifié sur aucune facture (remises et arrondis
du générateur). Pour Invoicer, la conséquence est pratique : à l'arrivée d'un nouveau fournisseur, les
seuils réglés sur les fournisseurs connus ne garantissent plus la précision visée, et ses premières
factures doivent passer par une validation humaine.

### Une erreur de lecture, pas d'extraction

Sur les gabarits qui impriment « Bill to:Nom » sans espace, Tesseract lit « to:Patrick » en un seul mot,
et un étiquetage par mot ne peut pas séparer le libellé du nom : le modèle trouve la bonne zone mais
renvoie le libellé avec. En retirant ce préfixe par une règle déterministe, LiLT atteint 84,4 % de
factures entièrement justes [76,6 ; 90,9] et XLM-R 78,0 % [69,1 ; 86,3]. Cette règle ayant été écrite
après avoir vu les erreurs, ces chiffres sont une borne haute. Ils confirment le constat fait sur
SYNTH-FR : le facteur limitant est souvent la lecture, pas l'extraction.

### Situer ces chiffres

Les auteurs de FATURA rapportent[^1], pour leur propre chaîne (détection des zones, EasyOCR, LayoutLMv3), un
F1 de 88 % sur gabarits vus et de 56 % sur gabarits jamais vus. Leur mesure porte sur des zones et inclut
la détection, celle de ce mémoire sur des valeurs de champ : les deux ne se comparent pas directement. Elles
convergent pourtant sur le fond : changer de gabarit coûte, et le coût dépend de la façon dont la
chaîne localise l'information.

---

## Notes

[^1]: LIMAM M., DHIAF M., KESSENTINI Y., « FATURA: A Multi-Layout Invoice Image Dataset for Document Analysis and Understanding », arXiv:2311.11856, 2023. Données : Zenodo, enregistrement 8261508, licence CC BY 4.0.
[^2]: Numéro de facture, date d'émission, nom du fournisseur, nom du client, total hors taxes, montant de TVA, total toutes taxes comprises.
[^3]: Référence CloudScan déjà citée en partie 2 (reprendre la même entrée bibliographique).

## Glossaire (entrées à ajouter au glossaire du mémoire)

- **Bootstrap** : méthode d'estimation de l'incertitude qui recalcule une mesure sur de nombreux tirages avec remise des observations ; l'intervalle de confiance est lu sur la distribution obtenue.
- **Bootstrap par grappes** : bootstrap qui tire des groupes entiers (ici des gabarits) plutôt que des documents, quand les documents d'un même groupe ne sont pas indépendants.
- **F1** : moyenne harmonique de la précision (part des valeurs renvoyées qui sont justes) et du rappel (part des valeurs attendues qui sont trouvées).
- **Gabarit** : modèle de mise en page d'un émetteur ; tous les documents d'un gabarit partagent la position des zones et les libellés.
- **Graine** : valeur qui fixe le tirage pseudo-aléatoire (initialisation d'un modèle, découpage d'un jeu) et rend une expérience reproductible.
- **Intervalle de confiance à 95 %** : plage de valeurs qui, selon la procédure d'estimation, contient la valeur réelle dans 95 % des cas.
- **Plongements de mots (gelés)** : vecteurs numériques qui représentent chaque mot du vocabulaire d'un modèle ; gelés, ils ne sont pas modifiés pendant l'entraînement, ce qui économise la mémoire.
- **Précision visée** : part minimale de documents entièrement justes exigée parmi ceux traités sans intervention humaine ; elle détermine le seuil de la chaîne hybride.
- **Test de McNemar** : test statistique qui compare deux méthodes sur les mêmes documents, à partir des seuls documents où elles divergent.
- **Validation croisée** : découpage d'un jeu en plusieurs plis ; chaque pli sert tour à tour à la mesure, les autres à l'entraînement ou au réglage.
- **XLM-R** : modèle de langue multilingue de type Transformer, qui ne lit que le texte ; témoin sans information de position face à LiLT.

## Limites (à intégrer au bilan)

- **Aucune facture réelle.** Les deux corpus sont générés. FATURA répond à l'objection « l'auteur a
  choisi la difficulté de ses gabarits », pas à la question « et sur de vraies factures ? ». C'est une
  conséquence assumée du choix de ne pas utiliser de données de l'entreprise.
- **Contrainte matérielle.** Tous les entraînements ont tourné sur un portable de 16 Go sans GPU
  (42 à 48 minutes par modèle et par pli sur FATURA). XLM-R et LiLT ont été entraînés avec leurs
  plongements de mots gelés, et avec une seule graine par pli : la variabilité due à l'initialisation
  n'est pas mesurée, seule celle due aux gabarits l'est. La comparaison entre les deux reste équitable,
  mais il faut écrire « avec ce budget de calcul », et non « en général ».
- **Taille des jeux de réglage.** Quelques centaines de documents ne suffisent pas à garantir une
  précision de 99 % ; les points à 98 % varient de plusieurs points selon les documents de réglage.
- **FATURA est en anglais** : CamemBERT n'y a pas été évalué, et les règles y sont avantagées par des
  libellés peu variés, qu'elles ont été écrites en connaissant.

## Difficultés rencontrées (pour la section du bilan demandée par le guide)

Le banc d'essai a tourné sur un MacBook Air M2 de 16 Go, sans GPU. La machine a redémarré sous charge
le 3 novembre, quand le traitement distribué, deux moteurs de lecture et un entraînement tournaient en
même temps, puis trois heures de calcul ont été perdues le 4 novembre. Il a fallu en tirer des règles de
fonctionnement : un seul calcul lourd à la fois, une garde qui arrête proprement un calcul quand la
mémoire libre passe sous 12 %, des résultats enregistrés sur disque à chaque étape pour reprendre après
une coupure, et une relance automatique pendant les entraînements de nuit. La même contrainte explique
le gel des plongements de LiLT et de XLM-R, faute de mémoire pour les entraîner en entier.
