# RiskLoop architecture (final version, as it runs)

## 1. Three families of agents, not to be confused

| Family | Who | Role | In the product? | Traced in Langfuse? |
|---|---|---|---|---|
| **Coding agents** | Claude Code, ChatGPT (one per team member) | Help write and fix the code | No: they are our tools, like a code editor | No. We declare them in the README |
| **Error agent** (+ news analyst) | Mistral Large (+ Mistral Small) through the API | During the loop, investigates the large forecast errors and proposes improvements to the team | Yes, in the **system**: the user does not see it, but the jury evaluates it | **Yes** |
| **Product agent** | Mistral Large through the API | At the end of the loop, gives the forecast for the next trading day, its measured reliability, its limits and a hedge proposal | Yes, this is what the user sees | **Yes** |

The error agent runs on Mistral for two reasons:
- the rules require Mistral LLMs in the solution;
- the "multi-agent design" score counts the agents of the system.

## 2. Diagram

```mermaid
flowchart TB
  subgraph BUILD["Build time, outside the product: not in Langfuse"]
    TEAM["Team of 4"] --> CODERS["Coding agents<br/>Claude Code, ChatGPT"]
  end
  subgraph SYS["Product: Mistral API, judged by the jury"]
    YF["Yahoo Finance<br/>CAC 40 ^FCHI, 1,155 days"] --> CH[("ClickHouse<br/>prices, news, forecasts,<br/>loop, agent outputs")]
    HN["Hacker News (ClickHouse playground)<br/>4 news numbers per day"] --> CH
    CH --> TS["Batch forecasts<br/>Timestral ± news, hist_sim, EWMA"]
    TS --> CH
    CH --> LOOP["Day-by-day loop<br/>the code compares with the actual"]
    LOOP -- "large exception" --> ERR["Error agent<br/>Mistral Large + fixed SQL tools"]
    ERR -- "investigate_news" --> NEWS["News analyst<br/>Mistral Small"]
    ERR --> CH
    CH --> PB["Decision backtest<br/>policy_backtest.py (SQL)"]
    PB --> CH
    LOOP -- "end of loop" --> PROD["Product agent<br/>Mistral Large"]
    PROD --> HUM["Human<br/>approve.py"]
  end
  CODERS -. "write the code" .-> SYS
  ERR -. "reports/error_report.md" .-> TEAM
  SYS -. "traces, scores, cost" .-> LF["Langfuse"]
```

## 3. The day-by-day loop

- **Data**: 1,155 trading days, from 02/06/2022 to 04/12/2026. The first 512 are **context** only: they are never forecast.
- **Rolling forecast**: we read days 1 to 512 to forecast day 513, then days 2 to 513 to forecast day 514, and so on. This gives **643 forecasts** per model.
  - Each forecast is a range of 7 quantiles, not a single number.
  - Technically, everything is computed **at once, in a batch** (about 1 min 30 for the 4 models). The loop then re-reads the days in order: the result is identical, much faster.
- **Comparison**: every day, the **code** (not the LLM) compares the actual return with the range. There is an **exception** when the actual return falls outside [q05, q95]: 73 exceptions over 643 days, i.e. 11 % for about 10 % expected.
- **Cost**: the error agent is only woken up on the largest exceptions (8 in development, 6 in test). Calling Mistral 643 times would be expensive and too slow.

The portfolio lines (`PF_*`) and the LVMH POC use the same loop with an expanding window (50 days of context, then every day is forecast with all the days before it).

## 4. Day split (so that the improvement is not cheating)

| Forecasts | Dates | Period | What we are allowed to do |
|---|---|---|---|
| 1 → 393 | 03/06/2024 → 11/12/2025 | **Development** | The error agent analyses the base model (`timestral`, prices only) and suggests improvements. We choose the model for the test (lowest pinball loss): `timestral_news`. |
| 394 → 643 | 12/12/2025 → 04/12/2026 | **Final test** | Frozen code, run once. The error agent only diagnoses. These are the only numbers presented as results. |
| Next day | 07/12/2026 | **Product** | The product agent gives the forecast, the reliability measured on the final test and the limits. |

## 5. What Langfuse traces

- **Yes**:
  - every Mistral call (error agent, news analyst, product agent, embeddings), with its tokens, latency and cost;
  - the tools called by the agent;
  - the forecasts per model (spans without an LLM);
  - the anti-bullshit checks.
- **Scores**:
  - coverage and pinball on the final test;
  - number of exceptions and investigations;
  - proposed hedge, rule hedge, and whether the guardrail changed the agent's proposal;
  - cost of the run (`run_cost_usd`);
  - prompt-injection resistance;
  - agreement with human labels (`label_accuracy`);
  - the human decision (`human_decision`);
  - the 12 checks (`check_*`).
- **No**: Claude Code and ChatGPT, which are used to build the product, not to run it.

## 6. Guardrails

- **LLMs compute nothing**: they read numbers that are already computed (code, SQL) and must quote them.
- **No free SQL**: the error agent only has read tools, as fixed, parameterised queries.
- **News headlines = untrusted data**: they are placed inside `<data>` and tested against prompt injection.
- **Bounded hedge**: it stays at most ±25 points from the rule fixed before the test. `PENDING_APPROVAL` status until the human decision, and no transaction.
