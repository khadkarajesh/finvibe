# Rapport de l'agent erreurs (période de développement)

Run bdf14ca3, prévisions a0c6d011, modèle surveillé : timestral (prix seuls).

- Jours : 393, exceptions : 45, enquêtes de l'agent : 8
- Étiquettes : {'MODEL_MISS': 5, 'NEWS_SHOCK': 3}
- Suggestions : {'LONGER_CONTEXT': 3, 'ADD_NEWS_COVARIATES': 3, 'SIMPLER_MODEL': 2}
- Modèle retenu pour le test final (plus petite perte pinball en développement) : **timestral_news**

| Date | Rendement | Fourchette 5-95 % | Étiquette | Suggestion | Raison |
|---|---|---|---|---|---|
| 2024-06-14 | -2.66 % | [-1.73 ; 1.73] | MODEL_MISS | LONGER_CONTEXT | Aucune news n'explique la chute de -2,66% (confiance 0,0, aucune évidence). Tous les modèles affichent un taux d'exception de 40% sur 20 jours, signe de bornes q05/q95 trop étroites en période volatile (rendements précédents : -1,99%, -1,33%, -1,35%). |
| 2024-09-19 | +2.29 % | [-1.17 ; 1.22] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de +2,29% dépasse le q95 de 1,225%, mais les manchettes de la Fed annonçant une baisse des taux de 50 points de base expliquent plausiblement ce mouvement haussier (confiance analyste 0,85). |
| 2024-11-12 | -2.69 % | [-1.45 ; 1.48] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de -2,69 % est passé sous le q05 de -1,45 % le 2024-11-12 et aucune headline n'explique ce mouvement (confiance 0,0). Le taux d'exception de timestral reste cependant de 5 % sur 20 jours, conforme à la cible, après 10 séances calmes (entre -1,17 % et +1,2 %). |
| 2025-01-16 | +2.14 % | [-1.22 ; 1.27] | MODEL_MISS | SIMPLER_MODEL | Aucun headline n'explique le mouvement (+2,14 % vs q95 à +1,27 %), l'analyste news renvoie explains_move=false avec une confiance de 0,1. Le modèle timestral affiche le pire tail pinball (23,96 pb) et un taux d'exception de 20 % sur les 20 derniers jours, signe d'un intervalle 5-95 systématiquement trop étroit. |
| 2025-04-03 | -3.31 % | [-1.40 ; 1.41] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de -3,31% est bien en dessous du q05 (-1,40%), mais les gros titres du jour (tarifs douaniers de 34% sur la Chine et 20% sur l'UE annoncés par l'administration US) expliquent clairement la chute, avec une confiance de 0,92 de l'analyste news. |
| 2025-04-04 | -4.26 % | [-1.99 ; 1.80] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le 2025-04-04, l'actualité est dominée par l'escalade de la guerre commerciale (tarifs chinois de 34% en rétorsion, chute du Dow de 2200 points), ce qui explique plausiblement le mouvement baissier de -4,26%. |
| 2025-05-02 | +2.33 % | [-1.20 ; 1.40] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de +2,326% dépasse le q95 de 1,401%, mais aucune headline du 2025-05-02 n'explique ce mouvement (confiance 0). Le modèle timestral affiche un taux d'exception de 25% sur 20 jours, signe d'une fourchette trop étroite. |
| 2025-08-01 | -2.91 % | [-1.32 ; 1.32] | MODEL_MISS | SIMPLER_MODEL | Le rendement réel de -2,905 % est tombé sous le q05 de -1,323 % sans qu'aucune des 11 actualités ne l'explique. Le modèle timestral affiche un taux d'exception de 20 % sur 20 jours (contre 5 % pour hist_sim), signe d'intervalles trop étroits. |
