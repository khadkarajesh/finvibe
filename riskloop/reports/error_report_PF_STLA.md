# Error agent report, Stellantis (equity) (development period)

Run 0e4914e9, forecasts b10e5635, monitored model: timestral (prices only).

- Days: 250, exceptions: 30, agent investigations: 1
- Labels: {'MODEL_MISS': 1}
- Suggestions: {'LONGER_CONTEXT': 1}
- Final test model: **timestral** (lowest pinball loss on development)

| Date | Return | 5-95 % range | Label | Suggestion | Reason |
|---|---|---|---|---|---|
| 2025-03-04 | -10.19 % | [-3.93 ; 3.16] | MODEL_MISS | LONGER_CONTEXT | The actual return of -10.19% fell far below the model's q05 of -3.93%, and the news analyst found no headlines explaining the move (confidence 0.0). All models show a 20% exception rate over the last 20 days, indicating the forecast ranges were systematically too narrow rather than a one-off data problem. |
