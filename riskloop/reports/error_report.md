# Error agent report, CAC 40 (development period)

Run 1278846a, forecasts a0c6d011, monitored model: timestral (prices only).

- Days: 393, exceptions: 45, agent investigations: 8
- Labels: {'NEWS_SHOCK': 5, 'MODEL_MISS': 3}
- Suggestions: {'ADD_NEWS_COVARIATES': 5, 'LONGER_CONTEXT': 3}
- Final test model: **timestral_news** (lowest pinball loss on development)

| Date | Return | 5-95 % range | Label | Suggestion | Reason |
|---|---|---|---|---|---|
| 2024-06-14 | -2.66 % | [-1.73 ; 1.73] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return of -2.656% fell below the model's q05 of -1.733%, and the news analyst attributes the down-move to tech layoffs and Europe falling behind the US economy with 0.85 confidence. All four models show a 0.4 exception rate, indicating a broad market shock rather than a timestral-specific failure. |
| 2024-09-19 | +2.29 % | [-1.17 ; 1.22] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return of +2.29% exceeded the q95 of +1.225%, and headlines that day were dominated by the Federal Reserve cutting rates by 50 bps, which the news analyst flags as explaining the upward move (confidence 0.85). The news-augmented model (timestral_news) also shows a lower exception rate (0.05) than timestral (0.10) over the last 20 days. |
| 2024-11-12 | -2.69 % | [-1.45 ; 1.48] | MODEL_MISS | LONGER_CONTEXT | On 2024-11-12 the actual return of -2.69% fell below timestral's q05 of -1.45%, while the news analyst found no headline explaining the move (confidence 0.9). All models show similar tail pinball (~20bp) and a 5% exception rate, and the prior 10 returns were all small (within ±1.2%), so every model produced a too-narrow range with no news catalyst. |
| 2025-01-16 | +2.14 % | [-1.22 ; 1.27] | MODEL_MISS | LONGER_CONTEXT | Actual return +2.143% broke above the timestral q95 of +1.266%, but the news analyst found no headlines explaining the move (confidence 0.0). The price itself looks plausible given a similar +2.24% day on 2025-01-06, and timestral has the highest 20-day exception rate (0.2) and tail pinball loss (23.955 bp) of all models, indicating its range was too narrow. |
| 2025-04-03 | -3.31 % | [-1.40 ; 1.41] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return of -3.31% fell far below the q05 of -1.40%, and headlines that day were dominated by Trump announcing sweeping new tariffs (34% on China, 20% on EU), which the news analyst confirms explains the downward move with 0.95 confidence. |
| 2025-04-04 | -4.26 % | [-1.99 ; 1.80] | NEWS_SHOCK | ADD_NEWS_COVARIATES | Actual return of -4.26% fell below the -1.99% q05, but headlines clearly explain the crash: Trump's trade war escalation with China's 34% retaliatory tariffs and a 2,200-point Dow plunge (news confidence 0.95, direction down). timestral_news also shows the lowest tail pinball loss (34.7 vs 36.5 bp), confirming news covariates capture this tail event. |
| 2025-05-02 | +2.33 % | [-1.20 ; 1.40] | MODEL_MISS | LONGER_CONTEXT | Actual return +2.326% exceeded the timestral q95 of +1.401% on 2025-05-02, and the news analyst found no headlines explaining the move (confidence 0.1, no evidence). Timestral's exception rate over the last 20 days is 25% (5/20), and even timestral_news is worse (30%), so the interval was simply too narrow, not missing a news input. |
| 2025-08-01 | -2.91 % | [-1.32 ; 1.32] | NEWS_SHOCK | ADD_NEWS_COVARIATES | The -2.905% return fell below the q05 of -1.323%, and headlines that day (Tesla Autopilot fatal-crash verdict, new US tariffs incl. Canada at 35%) plausibly explain the downward move per the news analyst (confidence 0.85). The news-augmented model timestral_news also shows a lower exception rate (0.15 vs 0.20) and tail pinball loss than timestral. |
