# Rapport de l'agent erreurs, Stellantis (action) (période de développement)

Run 114c0663, prévisions b10e5635, modèle surveillé : timestral (prix seuls).

- Jours : 250, exceptions : 30, enquêtes de l'agent : 1
- Étiquettes : {'MODEL_MISS': 1}
- Suggestions : {'LONGER_CONTEXT': 1}
- Modèle du test final : **timestral** (plus petite perte pinball en développement)

| Date | Rendement | Fourchette 5-95 % | Étiquette | Suggestion | Raison |
|---|---|---|---|---|---|
| 2025-03-04 | -10.19 % | [-3.93 ; 3.16] | MODEL_MISS | LONGER_CONTEXT | Aucune actualité n'explique la chute de -10,19 % (q05 à -3,93 %), et les 10 rendements précédents montrent déjà une volatilité élevée (-5,23 %, -3,95 %) que la borne n'a pas capturée. Tous les modèles affichent le même taux d'exception de 20 %, ce qui exclut un problème de données. |
