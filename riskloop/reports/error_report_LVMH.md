# Error agent report, LVMH (MC.PA, CAC 40 stock) (test, no development period)

Run f9feaf18, forecasts b7422c00, monitored model: timestral_news (fixed in advance).

- Days: 50, exceptions: 5, agent investigations: 5
- Labels: {'NEWS_SHOCK': 2, 'MODEL_MISS': 3}
- Suggestions: {'NONE': 1, 'SIMPLER_MODEL': 1, 'LONGER_CONTEXT': 2, 'ADD_NEWS_COVARIATES': 1}
- Final test model: **timestral_news** (fixed before seeing the data)

| Date | Return | 5-95 % range | Label | Suggestion | Reason |
|---|---|---|---|---|---|
| 2026-10-15 | +2.25 % | [-2.59 ; 2.16] | NEWS_SHOCK | NONE | Actual return +2.246% exceeded the q95 of +2.16%, and headlines explain the rally: LVMH was among the CAC 40's strongest gainers with a confirmed recovery in its wines & spirits division (news analyst confidence 0.85). |
| 2026-11-04 | +3.67 % | [-2.36 ; 2.26] | MODEL_MISS | SIMPLER_MODEL | Actual return of +3.674% breached the q95 of +2.262%, yet the news analyst found no headline among 11 that explains the move (confidence 0.0). All four models show the same 10% exception rate over the last 20 days, and timestral_news has the worst tail pinball loss (31.36 bp), indicating the forecast range was too narrow rather than a data or news problem. |
| 2026-11-17 | -2.72 % | [-2.57 ; 2.23] | MODEL_MISS | LONGER_CONTEXT | Actual return of -2.723% fell just below the q05 of -2.57%, and the news analyst found no headlines explaining the move (confidence 0.0, 12 headlines reviewed). All four models show the same 10% exception rate, so the timestral_news range was simply too narrow given recent volatility (e.g., -2.36% on 2026-11-06). |
| 2026-11-20 | -2.54 % | [-2.37 ; 2.48] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return -2.539% fell just below the q05 of -2.374%, and the news analyst (confidence 0.9) attributes the drop to headlines that LVMH withdrew from the race to acquire a stake in Giorgio Armani while L'Oréal is in talks for 10%. |
| 2026-11-26 | +2.57 % | [-2.99 ; 1.93] | MODEL_MISS | LONGER_CONTEXT | Actual return +2.57% exceeded the q95 of +1.93%, but the news analyst found no headlines explaining the move (confidence 0.0, all 12 headlines about Arnault succession ignored). All four models show similar exception rates (0.15-0.20) and comparable tail pinball losses, so the interval was simply too narrow rather than a data or news problem. |
