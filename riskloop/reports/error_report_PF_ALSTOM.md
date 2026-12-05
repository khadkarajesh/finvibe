# Error agent report, Alstom 20-year bond (proxy: euro government bond 15-30y ETF, IBGL.AS) (development period)

Run 2cdd5298, forecasts 07b6e1d0, monitored model: timestral (prices only).

- Days: 250, exceptions: 18, agent investigations: 1
- Labels: {'NEWS_SHOCK': 1}
- Suggestions: {'ADD_NEWS_COVARIATES': 1}
- Final test model: **ewma** (lowest pinball loss on development)

| Date | Return | 5-95 % range | Label | Suggestion | Reason |
|---|---|---|---|---|---|
| 2025-03-05 | -3.52 % | [-1.24 ; 0.97] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return of -3.516% fell far below the q05 of -1.237%, and headlines report SNCB awarding its major contract to a Spanish competitor instead of Alstom, with threatened jobs at Charleroi, directly explaining the sharp drop. |
