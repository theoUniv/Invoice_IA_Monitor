# Mémoire : passages à remplacer ou à insérer, dans l'ordre du document

Base : `Memoire_IPSSI_LEMAIRE_THEO.docx`, version Drive du 13 décembre 2026. Chaque bloc indique
**où** il se place (section et premiers mots du passage concerné), **quoi faire** (remplacer, insérer
après, supprimer), puis le **texte prêt à coller**. Le vocabulaire suit celui du mémoire (« maquette »,
citations auteur-année, tableaux à première ligne d'en-tête). Les chiffres viennent des rapports 06 et
07 du banc d'essai, poussés sur la branche de travail.

Ordre d'application conseillé : de haut en bas. Les blocs 13 à 16 renumérotent la fin du chapitre 3.

---

## 1. Résumé, quatrième paragraphe

**Où :** « La troisième partie met cette hypothèse à l'épreuve… »
**Quoi :** remplacer la dernière phrase, à partir de « Aucune brique seule n'atteint 95 % de précision ».

> Aucune brique seule n'atteint 95 % de précision, mais la combinaison de la confiance du modèle, de
> celle de l'OCR et de contrôles déterministes traite sans intervention près de 70 % des documents pour
> une précision visée de 98 %, avec des seuils fixés hors des documents mesurés, et envoie vers un
> opérateur toutes les factures à SIRET invalide ou à total incohérent, qu'aucun score de confiance ne
> permet de repérer. Une contre-épreuve sur un jeu public de 2 500 factures réparties en 50 maquettes,
> FATURA, confirme que les modèles appris perdent quelques points sur une maquette inconnue, et que
> l'information de position réduit cette perte.

## 2. Résumé, cinquième paragraphe

**Où :** « Ces résultats, obtenus sur un corpus synthétique avec des seuils fixés sur le jeu de test… »
**Quoi :** remplacer la première phrase.

> Ces résultats, obtenus sur des corpus synthétiques, constituent une borne haute qu'une validation sur
> factures réelles devra confirmer.

## 3. Abstract, quatrième et cinquième paragraphes

**Où :** « No single component reaches 95% precision… » puis « These results, obtained on a synthetic
corpus with thresholds set on the test set… »
**Quoi :** remplacer ces deux phrases respectivement par :

> No single component reaches 95% precision, but combining model confidence, OCR confidence and
> deterministic checks processes about 70% of documents without human intervention at a 98% target
> precision, with thresholds set outside the documents being measured. A cross-check on FATURA, a public
> set of 2,500 invoices spread over 50 layouts, confirms that learned models lose a few points on an
> unseen layout, and that layout information reduces this loss.

> These results, obtained on synthetic corpora, are an upper bound that validation on real invoices
> will need to confirm.

## 4. Définition des termes (liste alphabétique en début de mémoire)

**Quoi :** insérer ces entrées à leur place alphabétique. Le « Glossaire » de fin de document n'est
qu'un espace réservé : soit le supprimer, soit y renvoyer vers cette liste.

> Bootstrap : méthode d'estimation de l'incertitude qui recalcule une mesure sur un grand nombre de
> tirages avec remise des observations ; l'intervalle de confiance se lit sur la distribution obtenue
> (Efron, 1979). Quand les observations sont groupées, comme les factures d'une même maquette, ce sont
> les groupes entiers qui sont tirés (bootstrap par grappes).

> F1 : moyenne harmonique de la précision et du rappel ; il résume en un seul nombre la justesse des
> valeurs renvoyées et la part des valeurs attendues effectivement trouvées.

> Graine : valeur qui fixe un tirage pseudo-aléatoire (initialisation d'un modèle, découpage d'un jeu)
> et rend une expérience reproductible.

> Intervalle de confiance à 95 % : plage de valeurs dont la procédure de construction contient la
> valeur réelle dans 95 % des cas. Deux résultats dont les intervalles se recouvrent largement ne
> peuvent pas être départagés.

> McNemar (test de) : test statistique qui compare deux méthodes sur les mêmes documents à partir des
> seuls documents où elles divergent (McNemar, 1947).

> Seuil de routage : niveau de probabilité au-dessus duquel un document est traité sans intervention.
> Il est réglé sur un jeu de documents distinct de celui qui sert à le mesurer.

> Validation croisée : découpage d'un jeu en plusieurs parts, ou plis ; chaque pli sert tour à tour à
> la mesure, les autres à l'entraînement ou au réglage.

> XLM-R (XLM-RoBERTa) : modèle de langue multilingue de type Transformer (Conneau et al., 2020), qui ne
> lit que le texte. LiLT-InfoXLM partage son vocabulaire, ce qui en fait le témoin sans position le plus
> direct.

## 5. Partie 3, chapitre 1, section 1.4 « Le corpus SYNTH-FR »

**Où :** fin de la section, après le paragraphe « Ce corpus porte sur des factures et des devis
français… »
**Quoi :** insérer. Optionnel : renommer la section « 1.4 Les corpus : SYNTH-FR et FATURA ».

> Un corpus généré par l'auteur de l'étude appelle une objection : la difficulté du test a pu être
> choisie, même involontairement, à la mesure des méthodes testées. Pour y répondre, une contre-épreuve
> est conduite sur FATURA (Limam, Dhiaf et Kessentini, 2023), un jeu public de 10 000 factures en anglais
> réparties en 50 maquettes, conçu par d'autres et diffusé sous licence CC BY 4.0. Un quart en est
> retenu, 50 factures tirées au hasard dans chacune des 50 maquettes, soit 2 500 documents. FATURA porte
> sept des neuf champs d'Invoicer : il ne comporte ni SIRET ni numéro de TVA intracommunautaire. Il est,
> lui aussi, généré : il répond à l'objection de la maquette choisie, pas à celle de l'absence de factures
> réelles.

## 6. Partie 3, chapitre 1, section 1.5 « Les méthodes comparées »

**Où :** tableau des méthodes.
**Quoi :** ajouter une ligne après « CamemBERT ajusté ».

> | XLM-R ajusté (FATURA seulement) | IA, texte seul | Modèle de langue multilingue (Conneau et al., 2020) au même vocabulaire que LiLT-InfoXLM, ajusté sur la même tâche ; témoin sans position sur les factures en anglais |

**Où :** paragraphe « Le protocole avantage deux des méthodes classiques… »
**Quoi :** ajouter à la fin du paragraphe.

> Sur FATURA, les règles ont de même été écrites en connaissant les libellés des 50 maquettes, ce qui les
> avantage face à une maquette inconnue.

## 7. Partie 3, chapitre 3, section 3.1 « Protocole et métriques »

**Où :** après le paragraphe existant (« La lisibilité vérifie… »).
**Quoi :** insérer.

> Trois règles séparent l'entraînement, le réglage et la mesure. D'abord, un seuil n'est jamais choisi
> sur les documents qui servent à le mesurer. La chaîne hybride accepte un document quand la
> probabilité estimée que tous ses champs soient justes dépasse un seuil ; ce seuil, et la combinaison
> des confiances qui produit cette probabilité, sont réglés sur une partie des documents puis appliqués
> tels quels à une autre. Sur SYNTH-FR, faute de jeu de validation prévu à l'origine, le réglage se fait
> par validation croisée répétée sur le jeu de test (cinq plis, vingt répétitions) : chaque document est
> accepté ou renvoyé par un seuil fixé sans lui. Sur FATURA, les seuils sont réglés sur des maquettes de
> validation distinctes de celles du test.
>
> Ensuite, quand la mesure porte sur la généralisation, les maquettes de test sont absentes de
> l'entraînement. Sur FATURA, une validation croisée en cinq plis de dix maquettes fait que chaque facture
> est prédite une fois, par un modèle qui n'a jamais vu sa maquette ; dans chaque pli, 32 maquettes
> servent à l'entraînement et 8 au réglage des seuils.
>
> Enfin, une règle écrite après examen des erreurs est évaluée sur des documents neufs. La réparation
> déterministe du numéro de facture (3.5) a été mise au point sur le jeu de test ; la chaîne complète,
> figée, est donc appliquée à 500 factures générées après coup avec une autre graine.
>
> Chaque proportion est accompagnée d'un intervalle de confiance à 95 % obtenu par bootstrap (Efron,
> 1979). Sur FATURA, ce sont les maquettes qui sont rééchantillonnées, et non les factures : deux
> factures d'une même maquette ne sont pas deux observations indépendantes, et les traiter comme telles
> produirait des intervalles trop étroits. Deux méthodes sont toujours comparées sur les mêmes documents,
> par le test de McNemar (1947) sur SYNTH-FR et par un bootstrap apparié sur FATURA ; un écart n'est
> commenté comme une différence que si son intervalle exclut zéro.

## 8. Section 3.3, paragraphe « La perte de cinq points mesurée par CloudScan… »

**Quoi :** remplacer la dernière phrase (« Le corpus est trop régulier pour trancher ce point. »).

> Le corpus est trop régulier pour trancher ce point ; la contre-épreuve sur FATURA (3.6), avec 50
> maquettes, mesure bien une perte, de quatre à neuf points.

## 9. Section 3.3, paragraphe « Les travaux sur documents réels confirment le principe… »

**Quoi :** ajouter à la fin du paragraphe.

> Sur FATURA, les auteurs du jeu rapportent pour leur propre chaîne, détection des zones puis
> LayoutLMv3, un F1 de 0,88 sur maquettes vues et de 0,56 sur maquettes jamais vues (Limam, Dhiaf et
> Kessentini, 2023) ; leur mesure porte sur des zones et inclut la détection, ce qui interdit là encore
> la comparaison directe.

## 10. Section 3.3, paragraphe « Enfin, LiLT n'apporte rien de mesurable face à CamemBERT… »

**Quoi :** remplacer le paragraphe entier.

> Enfin, LiLT n'apporte rien de mesurable face à CamemBERT sur les maquettes vues : 68,0 % contre 67,4 %
> de documents justes. Comparés sur les mêmes 500 documents, les deux modèles ne divergent que sur cinq :
> quatre justes pour LiLT seul, un pour CamemBERT seul, soit un écart de 0,6 point [−0,2 ; +1,6] que le
> test de McNemar ne distingue pas du hasard (p = 0,38). Sur les trois maquettes écartées, LiLT fait
> mieux, de 1,3 point [+0,4 ; +2,4], six documents contre zéro (p = 0,03) ; trois maquettes ne permettent
> cependant pas de généraliser. Sur ce corpus, la géométrie que la deuxième partie présentait comme
> décisive (1.2.1) n'est donc pas démontrée. La contre-épreuve sur FATURA (3.6), plus variée, permet de
> reposer la question.
>
> Les autres écarts du tableau sont, eux, largement établis : modèles ajustés contre règles généralistes,
> +23,0 à +23,6 points sur les maquettes vues et +14,5 à +15,8 points sur les maquettes jamais vues ; règles
> généralistes contre chaîne actuelle d'Invoicer, +44,4 et +70,9 points (p < 10⁻²⁰ dans tous les cas).

## 11. Section 3.5, premier paragraphe

**Où :** « Sur page numérisée, la chaîne hybride traite sans intervention 72,8 % des documents… »
**Quoi :** remplacer la première phrase.

> Sur page numérisée, avec des seuils fixés hors des documents mesurés, la chaîne hybride traite sans
> intervention 69,6 % des documents pour une précision visée de 98 %, et renvoie vers un opérateur toutes
> les factures à SIRET invalide ou à total incohérent.

## 12. Section 3.5, tableau des politiques de routage, sa note et le paragraphe qui suit

**Où :** ligne « Hybride : confiance et contrôles » ; note « LiLT-InfoXLM, maquettes vues. Avec
CamemBERT… » ; paragraphe « Aucune brique seule n'atteint 95 % de précision… »
**Quoi :** dans la ligne Hybride, remplacer « 78,4 % » par « 78,3 % » et « 72,8 % » par « 69,6 % » ;
remplacer la note et le paragraphe par :

> LiLT-InfoXLM, maquettes vues, seuils réglés par validation croisée répétée. Avec CamemBERT, la chaîne
> hybride automatise 77,7 % et 68,4 % du flux aux mêmes cibles.

> Aucune brique seule n'atteint 95 % de précision ; leur combinaison atteint 98 %. Le réglage des seuils
> a cependant un prix, que le tableau suivant isole : il compare la part automatisée selon que le seuil
> est choisi sur les documents mesurés, comme dans une première version de cette étude, ou réglé à part.
>
> | Précision visée | Seuil choisi sur les documents mesurés | Seuil réglé à part [2,5 – 97,5 %] | Précision obtenue | Répétitions où la cible est tenue |
> |---|---|---|---|---|
> | 95 % | 78,4 % | 78,3 % [77,7 ; 78,8] | 95,2 % | 85 % |
> | 98 % | 72,8 % | 69,6 % [58,3 ; 72,8] | 98,0 % | 60 % |
> | 99 % | non atteinte | 40,6 % [18,8 ; 59,5] | 98,5 % | 10 % |
>
> LiLT-InfoXLM, maquettes vues, lecture numérisée, 500 documents ; vingt répétitions d'une validation
> croisée en cinq plis (source : banc d'essai Invoice\_IA\_Monitor, rapport 07).
>
> À 95 %, le réglage séparé ne change presque rien : ce point de fonctionnement est robuste. À 98 %, la
> part automatisée baisse de trois points et varie fortement selon les documents de réglage, de 58 % à
> 73 % ; la précision moyenne reste de 98,0 %, mais la cible n'est tenue que dans trois répétitions sur
> cinq. À 99 %, elle n'est pas tenue de façon fiable : quelques centaines de documents de réglage ne
> suffisent pas à garantir une telle précision.

## 13. Section 3.5, paragraphe « H5 est confirmée, avec trois réserves… »

**Quoi :** remplacer le paragraphe entier par les trois paragraphes suivants (le troisième reprend la
comparaison à Ardent Partners).

> Restait à vérifier que la chaîne ne doit pas ses résultats aux documents sur lesquels elle a été mise
> au point. La réparation du numéro et le réglage des seuils ont été conçus en examinant le jeu de test ;
> 500 factures neuves ont donc été générées après coup avec une autre graine (nouveaux émetteurs,
> nouveaux clients, mêmes douze maquettes), lues dans les conditions de production, puis soumises à la
> chaîne sans aucune retouche : modèles déjà entraînés, réparation inchangée, combinaison des confiances
> et seuils réglés sur l'ancien jeu de test.
>
> | Mesure sur 500 factures neuves (LiLT) | Valeur [IC 95 %] |
> |---|---|
> | Documents entièrement justes, sans réparation | 68,4 % |
> | Documents entièrement justes, après réparation du numéro | 81,8 % [78,4 ; 85,1] |
> | Traités sans intervention, seuils réglés pour 98 % | 75,6 % [71,6 ; 79,2] |
> | Précision obtenue parmi eux | 96,3 % [93,9 ; 97,8] |
> | Traités sans intervention, seuils réglés pour 99 % | 19,8 %, sans aucune erreur |
>
> Source : banc d'essai Invoice\_IA\_Monitor, rapport 07. CamemBERT donne des résultats équivalents.
>
> La réparation du numéro tient : elle fait gagner 13 points sur les factures neuves comme sur le jeu où
> elle a été écrite (de 68,0 % à 81,6 %). Les seuils, eux, perdent un à deux points de précision : réglée
> pour 98 %, la chaîne obtient 96,3 %, et 2,8 % du flux passe avec une erreur, contre 18,2 % sans routage.
> Ce glissement est attendu, un seuil réglé sur 500 documents portant l'incertitude de ces 500 documents.
> Un déploiement viserait donc une précision un peu supérieure à celle qu'il doit garantir, et
> contrôlerait la précision réelle sur un échantillon vérifié par un opérateur.
>
> H5 est confirmée, avec cette réserve sur le réglage des seuils. Enfin, les quelque 70 % de documents
> automatisés ne se comparent pas aux 32,6 % de factures traitées sans intervention mesurés par Ardent
> Partners (deuxième partie, 2.1.3), chiffre de marché qui intègre des causes métier absentes d'un corpus
> synthétique : commandes introuvables, litiges, validations hiérarchiques. Ils mesurent un plafond
> technique, pas un gain de quarante points sur le marché.

## 14. Nouvelle section 3.6, à insérer avant « 3.6 Débit et coût par page (H6) »

**Quoi :** insérer la section ; renuméroter ensuite « Débit et coût par page » en 3.7 et « Synthèse »
en 3.8, et mettre à jour les renvois internes s'il y en a.

> ### 3.6 Contre-épreuve sur un jeu externe : FATURA (H3)
>
> Sur 50 maquettes conçues par d'autres, les modèles appris restent loin devant les règles, l'information
> de position apporte un gain mesurable, et une maquette inconnue coûte quelques points.
>
> | Méthode | F1 par champ | Factures entièrement justes [IC 95 %] | Selon le pli |
> |---|---|---|---|
> | Règles (libellé et motif) | 0,901 | 27,2 % [15,8 ; 39,4] | 19 à 39 % |
> | XLM-R ajusté (texte seul) | 0,916 | 58,8 % [50,3 ; 66,5] | 46 à 72 % |
> | LiLT-InfoXLM ajusté (texte et position) | 0,927 | 63,2 % [55,4 ; 70,4] | 57 à 70 % |
>
> Maquettes jamais vues : validation croisée en cinq plis de dix maquettes, 2 500 factures, lecture
> Tesseract après agrandissement des images ; intervalles par bootstrap sur les maquettes (source : banc
> d'essai Invoice\_IA\_Monitor, rapport 06).
>
> Les règles sont fortes champ par champ, car les libellés de FATURA varient peu (« Date », « Invoice
> Date », « TOTAL »), mais elles ne trouvent pas le fournisseur, que la plupart des maquettes impriment
> sans libellé : c'est ce champ qui fait chuter leur exactitude au document. XLM-R et LiLT partagent le
> même vocabulaire et ont été entraînés dans les mêmes conditions ; seule l'information de position les
> distingue.
>
> La position. Sur les mêmes factures, LiLT fait mieux que XLM-R de 4,5 points [0,7 ; 8,7] (p = 0,02).
> Sur SYNTH-FR, l'écart entre LiLT et CamemBERT n'était pas significatif (3.3) ; avec 50 maquettes au
> lieu de 12, il le devient. L'argument de la deuxième partie en faveur des modèles qui apprennent la mise
> en page (1.2.2) trouve ici sa confirmation, dans les limites d'un entraînement à plongements gelés.
>
> La maquette inconnue. Les 325 factures de test du découpage d'origine des auteurs, dont les maquettes
> sont vues à l'entraînement, sont aussi prédites dans la validation croisée par un modèle qui n'a pas vu
> leur maquette.
>
> Figure 4 — Part des factures entièrement justes, sur les mêmes 325 factures, selon que leur maquette a
> été vue ou non à l'entraînement ; barres : intervalles à 95 % par bootstrap sur les maquettes (source :
> banc d'essai Invoice\_IA\_Monitor, rapport 06, FATURA).
>
> XLM-R perd 8,9 points [2,8 ; 16,1] et LiLT 4,6 points [0,6 ; 10,5]. L'ordre de grandeur rejoint les
> cinq points de CloudScan (Palm, Winther et Laws, 2017) que SYNTH-FR ne reproduisait pas (3.3) : H3 est
> confirmée sur ce point aussi. La perte de LiLT est environ deux fois plus faible que celle du modèle
> texte seul, mais les deux intervalles se recouvrent : cette différence-là n'est pas établie.
>
> Le réglage des seuils. Réglée sur les huit maquettes de validation de chaque pli pour viser 95 % de
> précision, la chaîne hybride à base de LiLT n'obtient que 93,8 % [88,5 ; 97,8] sur les maquettes de
> test, pour 21,3 % de factures traitées sans intervention [11,2 ; 31,9] ; viser 98 % conduit au même
> seuil sur la validation, donc au même résultat. Deux raisons à cela. La confiance d'un modèle se dérègle
> sur une mise en page qu'il ne connaît pas. Surtout, le contrôle arithmétique, pilier de la chaîne sur
> SYNTH-FR, est inutilisable ici : sur les 950 factures FATURA qui portent les trois montants, l'égalité
> HT + TVA = TTC n'est jamais vérifiée, du fait des remises et des arrondis du générateur. Sans contrôle,
> la confiance seule ne tient pas la précision visée, ce qui confirme a contrario le rôle des règles
> établi en 3.5. Pour Invoicer, la conséquence est pratique : les premières factures d'un nouveau
> fournisseur doivent passer par une validation humaine, quels que soient les seuils réglés sur les
> fournisseurs connus.
>
> Une erreur de lecture, encore. Sur les maquettes qui impriment « Bill to:Nom » sans espace, Tesseract
> lit « to:Patrick » en un seul mot ; un étiquetage par mot ne peut pas séparer le libellé du nom, et le
> modèle renvoie la bonne zone, libellé compris. Une règle déterministe qui retire ce préfixe porte LiLT à
> 84,4 % de factures entièrement justes [76,6 ; 90,9] et XLM-R à 78,0 % [69,1 ; 86,3]. Écrite après examen
> des erreurs, elle donne une borne haute ; elle confirme surtout le constat de 3.4 : une part importante
> des erreurs restantes vient de la lecture, pas de l'extraction.

## 15. Section « Débit et coût par page » (devenue 3.7), dernier paragraphe

**Où :** « Le coût se déplace donc vers la reprise humaine… »
**Quoi :** remplacer les phrases « Avec la chaîne hybride à 98 %, 272 documents partent vers un
opérateur… ils coûtent 410 à 820 €. » et « …au plus 2 % d'entre eux… » par :

> Avec la chaîne hybride réglée pour 98 %, environ 300 documents partent vers un opérateur ; traités au
> rythme semi-automatisé de la première partie, 3 à 6 minutes, puisque les champs sont préremplis et le
> contrôle en échec désigné, ils coûtent 460 à 910 €.

> Il ne compte pas non plus le coût des erreurs qui passent parmi les documents automatisés, 2 à 4 %
> d'entre eux selon la mesure (3.5), découvertes plus tard en comptabilité.

## 16. Section « Synthèse » (devenue 3.8)

**Tableau des critères**
- Ligne « Maquette jamais vue », colonne Intelligence artificielle : remplacer par « Modèles ajustés :
  0,985 dans les deux cas sur SYNTH-FR ; perte de 4,6 (LiLT) à 8,9 points (XLM-R) sur FATURA ».
- Ligne « Précision du routage », colonne Verdict : remplacer par « Hybride : 69,6 % du flux à 98 %
  visés ; 96,3 % obtenus sur factures neuves ».
- Ajouter une ligne :

> | Position sur la page | — | LiLT contre XLM-R sur FATURA : +4,5 points [0,7 ; 8,7] ; nul sur SYNTH-FR | Avantage de la position quand les maquettes varient |

**Tableau des hypothèses (Conclusion de la troisième partie)**
- Ligne H3 : verdict « Confirmée ; perte reproduite sur FATURA », mesure « LAD : 0,918 puis 0,010 ;
  FATURA : perte de 4,6 à 8,9 points pour les modèles ».
- Ligne H5 : verdict « Confirmée ; précision à surveiller hors du jeu de réglage », mesure « Hybride :
  69,6 % du flux à 98 % visés, 96,3 % obtenus sur factures neuves ».

**Paragraphe « Premièrement… »** : remplacer les deux dernières phrases (à partir de « Sur ce corpus,
la position n'apporte en revanche rien de mesurable ») par :

> Sur SYNTH-FR, la position n'apporte rien de mesurable ; sur FATURA, dont les maquettes varient davantage,
> elle apporte 4,5 points et réduit la perte sur maquette inconnue. Le gain vient d'abord de l'ajustement à
> la tâche, et la géométrie compte d'autant plus que les mises en page sont variées.

Dans la même phrase plus haut, remplacer « quand les modèles ajustés ne perdent rien de mesurable » par
« quand les modèles ajustés ne perdent que quelques points ».

**Paragraphe « Troisièmement… »** : remplacer « ils automatisent près des trois quarts du flux à 98 % »
par « ils automatisent près de 70 % du flux pour une précision visée de 98 % ».

**Paragraphe « Ces conclusions ont des limites… »** : remplacer « Les points de fonctionnement du routage
sont légèrement optimistes. » par :

> Hors de leur jeu de réglage, les seuils de routage perdent un à deux points de précision.

## 17. Bilan et perspectives, troisième paragraphe

**Où :** « La troisième partie a mis cette grille à l'épreuve sur Invoicer… »
**Quoi :** remplacer « alors que les modèles ajustés conservent leur score » par « alors que les modèles
ajustés ne perdent que quelques points, ce que confirme un jeu externe de 50 maquettes » ; remplacer
« traite 72,8 % du flux sans intervention, avec 98 % de précision » par « traite près de 70 % du flux
sans intervention pour une précision visée de 98 % ».

## 18. Les difficultés rencontrées, paragraphe manquant

**Où :** entre « La deuxième tient au matériel… avec un espace disque limité. » et « Ces incidents ont
modifié la conception du banc d'essai. » La phrase « Ces incidents » renvoie aujourd'hui à des incidents
qui ne sont pas décrits.
**Quoi :** insérer.

> Cette machine a montré ses limites à plusieurs reprises. Le 3 novembre, elle a redémarré sous charge
> alors que le traitement distribué, deux moteurs de lecture et un entraînement tournaient en même temps,
> puis s'est de nouveau arrêté le lendemain sur une erreur du système. L'espace disque est tombé à 2,5 Go
> libres avant la contre-épreuve sur FATURA, et la mise en veille de l'ordinateur a interrompu un calcul
> en cours. La mémoire disponible a aussi imposé d'entraîner LiLT et XLM-R avec leurs plongements de mots
> gelés : un entraînement complet ne tenait pas dans 16 Go.

**Où :** paragraphe « Ces incidents ont modifié la conception du banc d'essai… »
**Quoi :** ajouter à la fin.

> Un seul calcul lourd tourne à la fois, sous une garde qui l'arrête proprement quand la mémoire libre
> passe sous 12 %, et les entraînements de nuit sont relancés automatiquement en cas d'arrêt, à partir du
> dernier pli enregistré.

## 19. Les limites de l'étude

**Première limite, dernière phrase** (« Cette régularité explique aussi que la perte de cinq points… n'ait
pas été reproduite. ») : remplacer par :

> Cette régularité explique aussi que la perte de cinq points sur les maquettes inconnues, mesurée par
> CloudScan (Palm, Winther et Laws, 2017), n'ait pas été reproduite sur SYNTH-FR ; elle l'est sur FATURA.
> Ce jeu externe répond à l'objection d'une difficulté choisie par l'auteur, mais pas à l'absence de
> factures réelles, puisqu'il est lui aussi généré.

**Deuxième limite** (« La deuxième limite tient au protocole… ») : remplacer le paragraphe entier par :

> La deuxième limite tient au protocole. Les seuils de routage ont d'abord été choisis sur le jeu de test ;
> réglés à part, ils donnent 69,6 % au lieu de 72,8 %, et appliqués à des factures neuves, ils perdent un à
> deux points de précision. Le jeu de SYNTH-FR, quelques centaines de documents, ne permet pas de garantir
> une précision de 99 %. LiLT et XLM-R ont été entraînés avec leurs plongements de mots gelés et une seule
> graine par pli : la variabilité due aux maquettes est mesurée, celle due à l'initialisation ne l'est pas,
> et le gain de la position mesuré sur FATURA vaut pour ce budget de calcul. À l'inverse, la LAD
> reconstituée a reçu son paramétrage gratuitement, et les règles ont été écrites en connaissant les
> libellés, ce qui les favorise.

## 20. Perspectives, troisième paragraphe

**Où :** « Sur le plan expérimental, la priorité est une validation sur 30 à 60 factures réelles
anonymisées, avec des seuils fixés sur un jeu de validation distinct du jeu de test. »
**Quoi :** remplacer cette phrase par :

> Sur le plan expérimental, la priorité est une validation sur 30 à 60 factures réelles anonymisées, avec
> des seuils réglés sur un jeu distinct, comme ils l'ont été ici.

La liste qui suit reste valable (réentraîner LiLT sans geler ses plongements, DocILE, Airflow). Ajouter
« et avec plusieurs graines » à la fin du premier point.

## 21. Bilan personnel, premier paragraphe

**Où :** « …la position n'apporte rien de mesurable sur ce corpus… »
**Quoi :** remplacer par « la position n'apporte rien de mesurable sur un corpus régulier, mais compte dès
que les maquettes varient ».

Ce paragraphe peut aussi intégrer une phrase sur la contre-épreuve, qui illustre la démarche décrite :

> J'ai aussi appris à mettre mes propres résultats à l'épreuve : refaire les mesures avec des seuils fixés
> à part, tester la chaîne figée sur des documents neufs et la confronter à un jeu conçu par d'autres m'a
> fait revoir un chiffre central de trois points, et en confirmer d'autres.

(Le bilan personnel est la seule partie rédigée à la première personne dans la version actuelle ; si le
guide EISI l'impose aussi là, passer cette phrase à la forme impersonnelle.)

## 22. Conclusion générale

**Troisième paragraphe** (« La troisième partie a mis cette hypothèse à l'épreuve… ») :
- remplacer « quand les modèles ajustés ne perdent rien de mesurable » par « quand les modèles ajustés
  ne perdent que quelques points » ;
- remplacer « qui traite 72,8 % des documents sans intervention, à 98 % de précision » par « qui traite
  près de 70 % des documents sans intervention pour une précision visée de 98 % ».

**Cinquième paragraphe** (« Ces réponses valent sous réserve… ») : remplacer « des seuils de routage
choisis sur le jeu de test » par « des seuils de routage qui perdent un à deux points de précision hors de
leur jeu de réglage ».

## 23. Bibliographie, articles et communications scientifiques

**Quoi :** insérer à leur place alphabétique.

> Conneau, A., Khandelwal, K., Goyal, N., Chaudhary, V., Wenzek, G., Guzmán, F., Grave, E., Ott, M.,
> Zettlemoyer, L., et Stoyanov, V. (2020). Unsupervised cross-lingual representation learning at scale.
> Proceedings of ACL 2020, 8440–8451.

> Efron, B. (1979). Bootstrap methods: Another look at the jackknife. The Annals of Statistics, 7(1),
> 1–26.

> Limam, M., Dhiaf, M., et Kessentini, Y. (2023). FATURA: A multi-layout invoice image dataset for
> document analysis and understanding. arXiv:2311.11856. Données : Zenodo, enregistrement 8261508,
> licence CC BY 4.0.

> McNemar, Q. (1947). Note on the sampling error of the difference between correlated proportions or
> percentages. Psychometrika, 12(2), 153–157.

---

## À vérifier en passant (hors de ce travail)

- Section 1.4 de la partie 3 : « À notre connaissance… » emploie la première personne du pluriel ;
  forme impersonnelle possible : « Aucun corpus public connu ne contient… ».
- Section 3.3 : « …ne se comparent pas directement aux nôtres » ; forme possible : « …à ceux de ce
  mémoire ».
- La figure 4 est le fichier `reports/figures/06_fatura_generalisation.png` du banc d'essai.
