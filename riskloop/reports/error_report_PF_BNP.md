# Error agent report, BNP Paribas (equity) (development period)

Run 0e8293ad, forecasts f18eefdb, monitored model: timestral (prices only).

- Days: 250, exceptions: 30, agent investigations: 1
- Labels: {'NEWS_SHOCK': 1}
- Suggestions: {'ADD_NEWS_COVARIATES': 1}
- Final test model: **ewma** (lowest pinball loss on development)

| Date | Return | 5-95 % range | Label | Suggestion | Reason |
|---|---|---|---|---|---|
| 2025-10-20 | -7.73 % | [-3.02 ; 2.98] | NEWS_SHOCK | ADD_NEWS_COVARIATES | The -7.73% return fell far below the model's q05 of -3.02%, but headlines clearly explain the move: BNP Paribas was convicted in the US for complicity in atrocities in Sudan, causing the stock to drop over 8% on the Paris exchange. |
