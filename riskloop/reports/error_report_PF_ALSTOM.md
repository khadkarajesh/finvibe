# Rapport de l'agent erreurs, Obligation Alstom 20 ans (proxy : ETF obligations euro 15-30 ans, IBGL.AS) (période de développement)

Run 9ffefe0b, prévisions 07b6e1d0, modèle surveillé : timestral (prix seuls).

- Jours : 250, exceptions : 18, enquêtes de l'agent : 1
- Étiquettes : {'NEWS_SHOCK': 1}
- Suggestions : {'ADD_NEWS_COVARIATES': 1}
- Modèle du test final : **ewma** (plus petite perte pinball en développement)

| Date | Rendement | Fourchette 5-95 % | Étiquette | Suggestion | Raison |
|---|---|---|---|---|---|
| 2025-03-05 | -3.52 % | [-1.24 ; 0.97] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le 2025-03-05, le rendement réel de -3,516 % est tombé sous le q05 de -1,237 %, mais les titres expliquent le mouvement : perte du « contrat du siècle » de la SNCB au profit d'un concurrent espagnol et craintes pour l'emploi chez Alstom Charleroi. |
