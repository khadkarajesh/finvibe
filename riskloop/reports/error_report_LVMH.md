# Rapport de l'agent erreurs, LVMH (MC.PA, valeur du CAC 40) (test, pas de période de développement)

Run 39cb4280, prévisions b7422c00, modèle surveillé : timestral_news (fixé à l avance).

- Jours : 50, exceptions : 5, enquêtes de l'agent : 5
- Étiquettes : {'NEWS_SHOCK': 3, 'MODEL_MISS': 2}
- Suggestions : {'ADD_NEWS_COVARIATES': 3, 'LONGER_CONTEXT': 2}
- Modèle du test final : **timestral_news** (fixé avant de voir les données)

| Date | Rendement | Fourchette 5-95 % | Étiquette | Suggestion | Raison |
|---|---|---|---|---|---|
| 2026-10-15 | +2.25 % | [-2.59 ; 2.16] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de +2,25 % a dépassé la borne q95 de +2,16 % ; les manchettes du jour (LVMH parmi les plus fortes hausses du CAC 40, redressement confirmé des vins et spiritueux) expliquent ce mouvement haussier avec une confiance de 0,85. |
| 2026-11-04 | +3.67 % | [-2.36 ; 2.26] | MODEL_MISS | LONGER_CONTEXT | Le rendement réel de +3,674 % a dépassé la borne q95 de +2,262 %, mais l'analyste news ne trouve aucun titre expliquant le mouvement (confiance 0,0, aucune preuve). Tous les modèles affichent le même taux d'exception de 10 % sur 20 jours, ce qui indique une sous-estimation générale de la volatilité plutôt qu'un défaut de données. |
| 2026-11-17 | -2.72 % | [-2.57 ; 2.23] | MODEL_MISS | LONGER_CONTEXT | Aucun des 12 titres d'actualité ne permet d'expliquer le mouvement (confiance 0), et le rendement réel (-2,72 %) n'a dépassé la borne q05 (-2,57 %) que de peu : la fourchette était simplement trop étroite. Tous les modèles affichent le même taux d'exception (10 %) sur 20 jours, ce qui confirme un intervalle sous-calibré plutôt qu'un choc exogène. |
| 2026-11-20 | -2.54 % | [-2.37 ; 2.48] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de -2,539% est tombé sous le q05 (-2,374%) et les manchettes du jour expliquent clairement la baisse : LVMH se retire de la course pour acquérir une participation dans Giorgio Armani au profit de L'Oréal. L'analyste news confirme une explication baissière avec une confiance de 0,85. |
| 2026-11-26 | +2.57 % | [-2.99 ; 1.93] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Le rendement réel de +2,57 % a dépassé la borne q95 de 1,928 %, et l'analyste news confirme que les titulares expliquent la hausse (rebond de ~3 % de LVMH, parmi les plus fortes hausses du CAC 40, confiance 0,95). |
