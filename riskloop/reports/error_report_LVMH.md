# Rapport de l'agent erreurs, LVMH (MC.PA, valeur du CAC 40) (test, pas de période de développement)

Run afae2996, prévisions 558f5b3e, modèle surveillé : timestral_news (fixé à l avance).

- Jours : 50, exceptions : 5, enquêtes de l'agent : 5
- Étiquettes : {'MODEL_MISS': 4, 'NEWS_SHOCK': 1}
- Suggestions : {'LONGER_CONTEXT': 4, 'ADD_NEWS_COVARIATES': 1}
- Modèle du test final : **timestral_news** (fixé avant de voir les données)

| Date | Rendement | Fourchette 5-95 % | Étiquette | Suggestion | Raison |
|---|---|---|---|---|---|
| 2026-10-15 | +2.25 % | [-2.59 ; 2.16] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de +2,246% a dépassé de justesse la borne q95 de +2,16%, sans qu'aucun gros titre n'explique le mouvement (confiance news nulle). Tous les modèles (sauf ewma) partagent le même taux d'exception de 7,1%, ce qui indique une intervalle globalement trop étroit ce jour-là. |
| 2026-11-04 | +3.67 % | [-2.36 ; 2.26] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de +3,67% a dépassé le q95 de +2,26% sans qu'aucune des 11 headlines du jour n'explique le mouvement (confiance 0). Tous les modèles (taux d'exception de 0,1 sur 20 jours) ont manqué cette exception, ce qui indique une fourchette trop étroite plutôt qu'un problème de données. |
| 2026-11-17 | -2.72 % | [-2.57 ; 2.23] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel (-2,723 %) est tombé juste sous le q05 (-2,57 %), sans qu'aucune des 12 headlines du jour n'explique le mouvement (confiance news = 0). Tous les modèles affichent le même taux d'exception (0,1) sur 20 jours, donc l'intervalle était simplement trop étroit ce jour-là. |
| 2026-11-20 | -2.54 % | [-2.37 ; 2.48] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de -2,54 % est tombé sous le q05 (-2,37 %). Les gros titres du jour annoncent le retrait de LVMH de la course au rachat de Giorgio Armani (L'Oréal en discussion pour 10 %), une actualité plausiblement baissière pour le titre. |
| 2026-11-26 | +2.57 % | [-2.99 ; 1.93] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de +2,57% a dépassé la borne q95 de +1,93%, mais aucune headline du jour n'explique ce mouvement (confiance 0, toutes les actualités ignorées, portant sur la succession de Bernard Arnault). Tous les modèles affichent un taux d'exception de 0,2 sur 20 jours, ce qui indique une sous-estimation générale de la volatilité plutôt qu'un défaut de données. |
