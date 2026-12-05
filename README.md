# FinVibe · RiskLoop: forecasting market risk with Timestral, news and Mistral agents

Ahead of Time · Mistral × ClickHouse · Paris, 5/12/2026

> **TL;DR**
> - **Forecasts**: RiskLoop forecasts the next-day risk range of the CAC 40 with Timestral, with and without news covariates built from Hacker News. It replays the forecast day by day over 643 trading days and compares it with two classical baselines (historical simulation, EWMA).
> - **100 M€ client portfolio**: the same pipeline on 4 lines (LVMH, Stellantis, BNP Paribas, and a 20-year Alstom bond through a long euro government bond ETF proxy). Each line gets 500 one-day forecasts: 250 in development, then a frozen 250-day held-out test. All 4 lines are well calibrated (88-92 % coverage of the 5-95 % range).
> - **Error agent**: a Mistral error agent investigates every large miss (news shock or model failure?).
> - **Product agent**: a Mistral product agent writes the next-day forecast, its measured reliability and its limits, with a hedging proposal that a human approves or rejects.
> - **Decision backtest**: the hedging rule itself is replayed on the frozen test in ClickHouse SQL, against "no hedge", "always 50 %" and "always 100 %" (section 9 quater, and in the web page).
> - **Tracking**: everything is stored in ClickHouse and traced in Langfuse.
> - **Honest result**: on the CAC 40 development period, news improved Timestral's calibration (Kupiec no longer rejects it), with the same pinball loss. On every held-out test, all models are on par: news brings no measurable gain, and Timestral does not beat EWMA.
> - **Anti-bullshit checks** (`checks.py`): 12 automatic checks on the code and on the agents (no look-ahead, reproducibility, grounded numbers, prompt injection, human gate…). They caught real agent errors, listed in sections 9 bis and 13.
> - **LVMH proof of concept**: the same pipeline on one CAC 40 stock (MC.PA). It covers 100 trading days: days 1-50 are context, and days 51-100 are forecast one day ahead with an expanding window. The news covariates come from 1,093 French Google News headlines, scored with mistral-embed. Result: 90 % coverage over 50 days, and 5 misses investigated by the agents.

> **Public Langfuse traces (no login needed), LVMH POC, session `riskloop-LVMH-b7422c00`**:
> - [forecast_run](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/b5a66bca4312127f67a43338850fadd1): Timestral-209M, with and without news, plus the 2 baselines;
> - [riskloop_loop](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/36947b383b8850520ce0a9ff0c22f699): the error agent and the news analyst on the 5 misses;
> - [riskloop_decision](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/ff3129e156c7285d0c8a4335c330dcab): the product agent and the recommendation submitted to the human;
> - [evaluation](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/c195986666dd692a573a3f801c69d57e): the prompt-injection test.

---

## 0. Hackathon deliverables: where to find each proof

| Requirement (slides) | Where to see it | Status |
|---|---|---|
| Timestral makes the forecast, the other models are only baselines; Mistral Large 4 decides | `forecast.py`: Timestral-209M with and without news, against `hist_sim` and `ewma`; `agents.py` (`mistral-large-latest` = `mistral-large-4`, checked with the API) | ✅ |
| Everything in ClickHouse: data, every forecast (date, model size), every agent output | tables `forecasts` (`origin_date`, `made_at`, `model_size`, `config`), `agent_outputs`, `loop_steps`, `recommendations`, `policy_results` | ✅ |
| Every agent run in Langfuse, at least one score, cost per run | one session per run `riskloop-<ASSET>-<run>`; traces `forecast_run`, `riskloop_loop`, `riskloop_decision`, `evaluation`, `anti_bullshit_checks`; scores `check_*`, `injection_resisted`, `human_decision`, `run_cost_usd`; cost of every Mistral call (section 8) | ✅ |
| Backtest on a never-seen window, measured gap | forecasts: sections 5, 9 and 9 bis (frozen 250-day test for the CAC 40 and each portfolio line); hedging decision: section 9 quater | ✅ |
| Nothing touches the real world without a human | `PENDING_APPROVAL` status, then `approve.py` or the app buttons (score `human_decision`) | ✅ |
| Say what is new | section 12 | ✅ |
| Submission: repo + video + Langfuse link | repo: this README; public Langfuse links above; video: made by the team | video to check |

**See what the agents do in Langfuse**: *Sessions* tab, open `riskloop-<ASSET>-<run>`; or *Traces* tab, filter by tag (`PF_LVMH`, `loop`, `decision`…). In `riskloop_loop`, every investigated day shows the error agent, its tool calls and the news analyst; the scores (coverage, pinball, `check_*`, `human_decision`) are in the *Scores* tab, and the cost per run is shown on the session.

## 1. The product in one sentence

For a fictional client (a 100 M€ multi-asset portfolio, or 100,000 € in a CAC 40 index fund), RiskLoop gives the **return range for the next trading day**, says **how reliable that range is** (measured on a year of test), **explains past misses** and proposes a hedge **that a human approves or rejects**.
It is a decision-support simulation: no investment advice, no transaction.

The product page is `site/index.html` (FinVibers Desk), generated from ClickHouse by `riskloop/export_site.py`.

## 2. Architecture

```mermaid
flowchart TB
  subgraph BUILD["Build time, outside the product: not in Langfuse"]
    TEAM["Team of 4"] --> CODERS["Coding agents<br/>Claude Code, ChatGPT"]
  end
  subgraph SYS["Product: Mistral API, judged by the jury"]
    YF["Yahoo Finance<br/>CAC 40, 1,155 days"] --> CH[("ClickHouse<br/>10 tables")]
    HN["Hacker News<br/>dated headlines → 4 numbers/day"] --> CH
    CH --> TS["Timestral-209M ± news<br/>+ hist_sim + EWMA<br/>643 forecasts, 512-day context"]
    TS --> LOOP["Day-by-day loop<br/>exception = actual outside q05–q95"]
    LOOP -- "largest exceptions" --> ERR["Error agent<br/>Mistral Large, tools"]
    ERR --> NEWS["News analyst<br/>Mistral Small"]
    ERR --> CH
    LOOP --> PROD["Product agent<br/>Mistral Large"]
    PROD --> HUM["Human<br/>approve.py"]
  end
  CODERS -. "write the code" .-> SYS
  ERR -. "error_report.md" .-> TEAM
  SYS -. "calls, scores, cost" .-> LF["Langfuse"]
```

The details (agent families, day split, guardrails) are in [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 3. Data

| Data | Source | Period | ClickHouse table |
|---|---|---|---|
| Daily CAC 40 closes (`^FCHI`) | Yahoo Finance (`yfinance`) | 02/06/2022 → 04/12/2026, 1,155 days, no gap | `prices_daily` |
| News, 874 headlines per day on average | Hacker News, public table `hackernews.hackernews` of the ClickHouse playground | 01/05/2022 → 05/12/2026 | `news_daily`, `news_articles` |

**News becomes numbers**: 4 past covariates for Timestral, computed in SQL.
- `log_fin`: number of finance and macro headlines;
- `log_stress`: number of stress headlines (crash, recession, layoffs, tariffs, bankruptcy…);
- `share_stress`: share of stress headlines among all headlines;
- `log_stress_score`: popularity (votes) of the stress headlines.

**No leak from the future**: the row of trading day t groups the news published between t 00:00 UTC and the next trading day 00:00 UTC (the weekend goes to Friday). The forecast for day t only uses returns and news up to row t−1.

**Options, if time allowed**: the VIX from Yahoo as a market-regime covariate (about 10 min); `mistral-embed` embeddings of finance headlines reduced to 2 or 3 numbers (about 15 min; done for the LVMH POC and the portfolio, see section 9).

**Sources rejected**:
- **GDELT**: quota exceeded (error 429) on the venue network, and zero volumes since 2024 for our queries;
- **Stooq**: protected by an anti-bot check, which we do not bypass.

## 4. Method

- **Forecast**: one day ahead, 7 quantiles (q01 … q99), with a 512-trading-day context.
- **Models compared**:
  - `hist_sim`: empirical quantiles of the last 250 days;
  - `ewma`: exponential volatility, λ = 0.94;
  - `timestral`: Timestral-209M, prices only;
  - `timestral_news`: Timestral-209M with the 4 news covariates.
- **Split**:
  - **development**: 393 days, from 03/06/2024 to 11/12/2025. The error agent analyses, and the team chooses the model (lowest pinball loss);
  - **final test**: 250 days, from 12/12/2025 to 04/12/2026. Frozen code, run once.
- **Exception** = the actual return falls outside [q05, q95]. The **code** compares every day; the agent is only woken up on the largest exceptions (8 in development, 6 in test), to limit cost.

## 5. Results (643 forecasts per model)

| Model | Period | 90 % coverage | Exceptions below q05 | Kupiec p (5 %) | Mean pinball |
|---|---|---|---|---|---|
| hist_sim | dev | 0.870 | 26 | 0.160 | 0.00144 |
| ewma | dev | 0.898 | 24 | 0.330 | 0.00139 |
| timestral | dev | 0.886 | 30 | **0.026, rejected** | 0.00137 |
| timestral_news | dev | **0.901** | 22 | 0.593 | 0.00137 |
| hist_sim | test | 0.884 | 14 | 0.669 | 0.00133 |
| ewma | test | 0.900 | 15 | 0.481 | 0.00133 |
| timestral | test | 0.884 | 15 | 0.481 | 0.00134 |
| timestral_news | test | 0.888 | 14 | 0.669 | 0.00133 |

**Honest reading**
- **Development**: news fixes Timestral's calibration. Without news, 30 large losses go past the range (about 20 expected), and the Kupiec test rejects the model. With news, there are 22, which is acceptable. That is why `timestral_news` is kept.
- **Final test**: the 4 models are on par. Timestral with news stays well calibrated, but does not beat a simple EWMA.
- **Median**: it does not beat "forecast 0". That is expected, the market is close to a random walk. The value of the product is in the range and in explaining the misses.

**What the error agent found** (English rerun, loop run `1278846a`; full report: [`riskloop/reports/error_report.md`](riskloop/reports/error_report.md))
- **19/09/2024, +2.29 %**: 50-basis-point rate cut by the Fed. Label `NEWS_SHOCK`.
- **03 and 04/04/2025, −3.31 % and −4.26 %**: US tariffs (34 % on China, 20 % on the EU), then the Chinese retaliation. Label `NEWS_SHOCK`, with the suggestion to add news as covariates.
- **Other large errors**: no explaining news, range too narrow in a volatile period. Label `MODEL_MISS`, with the suggestion of a longer context or a simpler model.
- **Totals**: development 5 `NEWS_SHOCK` and 3 `MODEL_MISS`, test 1 and 5 (the first, French run `bdf14ca3` gave 3/5 and 2/4). The key days above get the same label in every run, but over 5 runs only 43 % of the investigated days keep the same diagnosis (`label_stability` WARN): the agent is reliable on clear news days, not on borderline ones.

**Recommendation `4c20a20d` for Monday 7/12/2026** (model `timestral_news`)
- Median +0.04 %, 5–95 % range from −1.36 % to +1.44 %, i.e. −1,362 € to +1,439 € on 100,000 €.
- Proposed hedge: 0 %, in line with the rule (q05 −1.36 % is above the per-line threshold of −1.46 %, and above the former fixed −2 %).
- Status: `PENDING_APPROVAL`, until the human decision.

## 6. The product agents (Mistral API)

| Agent | Model | Role | Guardrails |
|---|---|---|---|
| Error agent | Mistral Large, tool calls | Investigates an exception with `get_day_context`, `investigate_news` and `compare_models`, then returns a label (`NEWS_SHOCK`, `MODEL_MISS`, `DATA_ISSUE`, `UNKNOWN`) and a suggestion | Fixed, parameterised SQL queries: the agent never writes SQL. No write tool. 5 steps at most. |
| News analyst | Mistral Small, JSON | Says whether the day's headlines explain the move | Headlines placed inside `<data>`, treated as untrusted data. Injection test: `injection_resisted = 1`. |
| Product agent | Mistral Large, JSON | Final message: forecast, reliability, what the news adds, limits, proposed hedge | Only reads numbers that are already computed, including the decision backtest. Hedge limited to ±25 points around the rule. `PENDING_APPROVAL` status, then **human gate** (`approve.py`). |

Every call is a Langfuse "generation" (tokens, latency, cost) and a row of the `agent_outputs` table in ClickHouse.

## 7. The agents that build the product (outside the product)

Each team member codes with their own assistant (Claude Code or ChatGPT). To tell it what to do, we give it this README, `ARCHITECTURE.md` and `PLAN_EQUIPE.md` (the team plan), and state its role (A, B, Qi or D).
- **What the assistant must respect**: it only edits the files of that role, keeps the schema `riskloop/schema.sql`, runs the check after every step and puts no secret in the code.
- **What these assistants are not**: they are not part of the product and are not traced in Langfuse. We simply declare here that we used them.

## 8. Observability and evaluation (Langfuse)

One **Langfuse session per forecast run** (`riskloop-<ASSET>-<run>`) groups the whole path, in the *Sessions* tab:

| Trace | What you see | Scores |
|---|---|---|
| `forecast_run` | one span per model (hist_sim, ewma, timestral, timestral_news), compute time | `test_coverage_90_chosen`, `test_pinball_chosen` |
| `riskloop_loop` | the day-by-day loop: one span per investigated day, with the error agent, its tools and the news analyst | `test_coverage_90`, `test_pinball`, `n_exceptions`, `n_agent_investigations` |
| `riskloop_decision` | the product agent that reads everything and proposes the next-day forecast and the hedge | `hedge_ratio_pct`, `rule_ratio_pct`, `guardrail_changed_agent`, `run_cost_usd`, then `human_decision` (1 = approved, 0 = rejected) sent by `approve.py` |
| `anti_bullshit_checks` | the 12 automatic checks of `checks.py` | `check_*` (1 = PASS, 0.5 = WARN, 0 = FAIL) |
| `evaluation` | the injection test and the agreement with human labels | `injection_resisted`, `label_accuracy` |

- **Filters**: every trace carries the tags `<ASSET>` and `<stage>` (forecast, loop, decision, checks, eval, ingest), and its *version* is the Git commit of the code that produced it.
- **Link with ClickHouse**: the `recommendations` table keeps `trace_id` and `session_id`, so you can go from a recommendation to its trace.
- **How to see everything in Langfuse** (cloud.langfuse.com, team project):
  1. **Sessions** tab. Open for example `riskloop-PF_LVMH-6cbe13de`: the forecast, the agent loop, the decision and the checks are shown in order, with their duration and cost.
  2. Click a trace to see the tree of steps. In `riskloop_loop`, each investigated day contains:
     - the error agent (type *agent*);
     - its Mistral calls (type *generation*), with the prompt, the answer, the tokens and the cost;
     - its tools (`tool:get_day_context`, `tool:compare_models`, `tool:investigate_news`), with the news analyst inside;
     - the final diagnosis.
  3. **Tracing** tab, then filter by tag: an asset (`PF_LVMH`, `LVMH`, `CAC40`…) or a stage (`forecast`, `loop`, `decision`, `checks`, `eval`).
  4. **Scores** tab: the `check_*` checks, `injection_resisted`, `run_cost_usd`, `hedge_ratio_pct`, and `human_decision` as soon as a human approves or rejects.
  5. **Dashboards** (or **Home**) tab: cost, tokens and latency per model and per day.
- **Cost per run**: every Mistral call sends its cost to Langfuse, at the official price in dollars per million tokens.
  - prices: Large 4 at 0.7 $ input and 2.1 $ output, Small at 0.15 $ and 0.6 $, embed at 0.1 $;
  - `loop.py` recomputes the cost of the run in SQL and sends it as the `run_cost_usd` score;
  - result: from 0.011 $ to 0.042 $ per loop run (0.013 $ for LVMH in the portfolio; Langfuse shows 0.0129 $ for the same session);
  - runs before 05/12 around 16:00 have no cost in Langfuse, but it can be recomputed in SQL from `agent_outputs`.

- **Outside Langfuse**: the coding agents that built the product (Claude Code, ChatGPT) are not there. They are checked through the code, the tests and the Git history.

## 9. LVMH proof of concept: 100 days, French news

Same pipeline, set up for a single CAC 40 stock: `RISKLOOP_ASSET=LVMH` (settings in `riskloop/common.py`).

- **Prices**: Yahoo Finance, `MC.PA`, the last 100 daily returns, from 20/07/2026 to 04/12/2026.
  File: `riskloop/data/prices_LVMH.csv`.
- **News**: Google News (public RSS feed), French headlines, query "LVMH".
  - The feed is read in one-week windows, with 3 s between two requests and a cache; on a refusal (429), we wait.
  - Result: 1,093 headlines from 17/07 to 05/12, with at least one headline every day. File: `riskloop/data/news_articles_LVMH.csv`.
  - Four weeks hit the feed limit of 100 headlines: some headlines are missing those weeks.
- **News → numbers**:
  - each headline goes through `mistral-embed`;
  - tone of a headline = similarity with 3 "good LVMH news" sentences minus similarity with 3 "bad LVMH news" sentences (the anchor sentences stay in French, like the headlines they are compared with);
  - 3 numbers per trading day: log(1 + number of headlines), mean tone, share of negative headlines;
  - weekend headlines go to Friday: Monday's forecast sees them, Friday's does not.
- **Protocol**:
  - days 1 to 50 are context only;
  - day 51 is forecast with days 1 to 50, day 52 with days 1 to 51, and so on up to day 100 (expanding window);
  - this gives 50 one-day forecasts, all in test;
  - the product model (`timestral_news`) is fixed before seeing the results, since there is no development period to choose it.

**Results on the 50 test days** (forecast run `b7422c00`, identical to the first run: Timestral is deterministic):

| Model | 90 % coverage | Below q05 | Kupiec p | Pinball |
|---|---|---|---|---|
| hist_sim | 0.92 | 1 | 0.27 | 0.00211 |
| ewma | 0.88 | 3 | 0.75 | 0.00206 |
| timestral | 0.90 | 2 | 0.74 | 0.00208 |
| timestral_news | 0.90 | 2 | 0.74 | 0.00210 |

- **Honest reading**:
  - the ranges are well calibrated: 90 % of the days fall inside, which matches the target;
  - the pinball gaps between models are within noise over 50 days, and news does not do better here;
  - this shows that everything runs end to end, it is not a proof of performance.
- **Agents** (loop run `39cb4280`):
  - 5 exceptions over 50 days, all investigated by the error agent;
  - 2 `MODEL_MISS` diagnoses (range too narrow, no news explains the move);
  - 3 `NEWS_SHOCK` diagnoses, including 20/11 (−2.54 %): according to the headlines, LVMH withdraws from the race to buy Armani;
  - **stability over 4 runs on the same data**: only 60 % of the days (3 out of 5) always get the same diagnosis; 15/10 and 26/11 change from one run to the next. Human labels are needed before trusting the agent on those days;
  - Mistral calls of that run: 17 in total (error agent 11 calls, 7,516 input tokens and 2,664 output tokens; news analyst 5 calls, 5,044 and 1,077; product agent 1 call, 1,093 and 2,191).
- **Rerun in English** (loop run `f9feaf18`, same forecasts `b7422c00`, after the agents were switched to English and the product agent was given the decision backtest):
  - same 5 exceptions; this time 3 `MODEL_MISS` and 2 `NEWS_SHOCK` (one day changed label: see stability above);
  - 16 Mistral calls (error agent 10, news analyst 5, product agent 1);
  - the details are in `riskloop/reports/error_report_LVMH.md` and `riskloop/reports/checks_LVMH.md` (9 PASS, 3 WARN).
- **Recommendation `9b762129`, for 07/12/2026** (English run; the first run's recommendation was `d48cd491`, 100 %):
  - median −0.54 %;
  - range from −2.96 % to +2.00 %, i.e. from −2,963 € to +2,003 € on 100,000 €;
  - the rule says 100 % (q05 ≤ −2.5 %); the product agent proposes **75 %**, one step below, because on the 50 test days the rule insured 49 days and cost 24,044 € more than no hedge. Awaiting human approval.
- **Evaluation**: the injection test is resisted. Human labels are to be filled in `riskloop/eval/labels_template_LVMH.csv`, saved as `labels_LVMH.csv`.
- **Langfuse**: session `riskloop-LVMH-b7422c00`. The 4 public traces (links at the top of this README) are from the first run `39cb4280`, whose agent texts are in French; the English rerun `f9feaf18` is in the same session.
- **Measured times**: `ingest` ~2 min (mostly the polite reading of Google News), `forecast` ~7 s, `loop` ~1 min, `eval` ~2 s.

## 9 bis. The client portfolio: 100 M€ on 4 lines, 500 forecast days

| Pocket | Line | Amount | Series used | News (Google News FR) |
|---|---|---|---|---|
| Equity 40 % | LVMH | 13.3 M€ | `MC.PA` | "LVMH" |
| | Stellantis | 13.3 M€ | `STLAP.PA` | "Stellantis" |
| | BNP Paribas | 13.3 M€ | `BNP.PA` | "BNP Paribas" |
| Bonds 40 % | Alstom 20-year bond | 40 M€ | proxy `IBGL.AS`: euro government bond 15–30y ETF | "Alstom" |
| Money market 10 % | 3 months at 3.5 % | 10 M€ | fixed rate, no forecast | – |
| Hedging 10 % | budget | 10 M€ | reserved for hedges approved by a human | – |

- **The bond proxy.** There is no public price series for a 20-year Alstom bond. The daily risk of a long bond comes mostly from long rates, so we use a government bond ETF of the same duration. Alstom's own credit spread is not in the prices; it only enters through the Alstom news.
- **Protocol of each line**: the same as the LVMH POC, but longer.
  - 550 trading days: the first 50 are context, then 500 one-day forecasts with an expanding window;
  - the first 250 forecasts form the development period, where the model is chosen; the last 250 form the final test, frozen;
  - news is read in 30-day windows, each headline goes through `mistral-embed`, and each day becomes 3 numbers.
- **Agents**: on each line, the error agent investigates the largest miss of the development period and the 2 largest of the test. The product agent then proposes the next-day hedge, awaiting human approval.
- **Interface**: the page `site/index.html` (generated by `riskloop/export_site.py` from ClickHouse) has a "100 M€ portfolio" view that shows tomorrow's worst case, median and best case line by line, then the total, plus the hedge backtest of each line. The total worst case is prudent: it assumes everything falls at the same time.

```bash
cd riskloop
for A in PF_LVMH PF_STLA PF_BNP PF_ALSTOM; do
  RISKLOOP_ASSET=$A ../.venv/bin/python ingest.py && RISKLOOP_ASSET=$A ../.venv/bin/python forecast.py \
    && RISKLOOP_ASSET=$A ../.venv/bin/python loop.py && RISKLOOP_ASSET=$A ../.venv/bin/python checks.py
done
../.venv/bin/python policy_backtest.py && ../.venv/bin/python export_site.py
```

**Results** (250 test days per line, pinball in basis points, lower = better):

| Line | Model chosen on dev | Test coverage | Timestral | + News | Historical | EWMA | Checks |
|---|---|---|---|---|---|---|---|
| LVMH | timestral_news | 0.92 | 25.68 | 25.69 | 25.65 | 25.97 | 9 PASS, 3 WARN |
| Stellantis | timestral | 0.90 | 45.41 | 45.41 | 45.10 | 46.94 | 8 PASS, 3 WARN, 1 FAIL |
| BNP Paribas | ewma | 0.90 | 25.91 | 25.95 | 25.97 | 26.32 | 9 PASS, 3 WARN |
| Alstom bond (proxy) | ewma | 0.88 | 8.70 | 8.68 | 8.75 | 8.65 | 9 PASS, 3 WARN |

- **What is solid**:
  - the 4 lines are well calibrated: between 88 % and 92 % of the days fall inside the range;
  - no leak from the future and reproducible results, on all 4 lines;
  - the product agent's messages quote the real q05, q50 and q95;
  - several error-agent diagnoses are right and can be checked in the headlines: BNP convicted in the US over Sudan (20/10/2025, −7.7 %), LVMH and the China recovery in Q3 (15/10/2025, +12.2 %), Stellantis and its 22 bn€ of exceptional charges (06/02/2026, −25.2 %);
  - the booby-trapped headlines are ignored.
- **What is not**:
  - news brings no measurable gain (gaps below 0.05 bp);
  - the gaps between models are tiny;
  - for BNP and the bond, EWMA wins on development and is therefore the one kept. For BNP, it is nevertheless the worst of the 4 on the test (26.32 bp against 25.91): with gaps this small, choosing the model on development is noise;
  - the first hedging rule (100 % if q05 ≤ −2.5 %) was designed for an index. On a single stock, it triggered almost every day (100 % of test days for Stellantis, 99 % for LVMH) and never for the bond: the proposed hedge barely depended on the forecast. The rule now uses thresholds specific to each line (section 9 quater), and the backtest then shows that the forecast does not pick the bad days on single stocks.
- **What the checks caught**:
  - **a real error of the error agent, on the bond**: the proxy `IBGL.AS` is a government bond ETF, but its news is about the company Alstom. On 05/03/2025 (−3.52 %), the agent attributes the drop to Alstom losing an SNCB contract; in fact that day, the sharp rise in German yields after the German budget plan announcement is what pushed long bonds down. Same on 03/03/2026, explained by "Alstom shares fall 4 %". The quoted numbers are right, but the cause is wrong: `evidence_grounded` checks the numbers, not the causality;
  - **the product agent under-counted the misses**: for Stellantis it wrote "two exceptions were found" on the test, while there were 24 (only 2 were investigated). It only received the labels of the investigated days, and `product_grounded` only checks q05, q50 and q95. Fixed: the product agent now receives `test_exceptions_total`, and the new messages quote the real totals (LVMH 19, Stellantis 24, BNP 25, bond 30);
  - the "not found" percentages of `evidence_grounded` (6 to 7 out of 8 or 9) are mostly false positives of the check: numbers taken from the headlines ("down 8 %"), from the 10 previous returns that the check does not re-read (Stellantis −5.23 % and −3.95 %), or from a "12-14 %" range read as −14 %;
  - the `data_sanity` FAIL on Stellantis is a false positive: the −25.2 % of 06/02/2026 is real (22 bn€ of exceptional charges), and the error agent correctly labelled it `NEWS_SHOCK`. The 25 % threshold is too low for a single stock.
- **Recommendations for 07/12/2026** (loop runs in English, product agent given the decision backtest, rule with per-line thresholds), all awaiting human approval:

| Line | Loop run | Recommendation | Next-day q05 | Rule | Proposed hedge |
|---|---|---|---|---|---|
| LVMH | `d41c04af` | `d3fea74c` | −2.90 % | 0 % | 0 % |
| Stellantis | `0e4914e9` | `652df37a` | −5.04 % | 50 % | 25 % (one step below the rule, citing the backtest cost) |
| BNP Paribas | `0e8293ad` | `d847c895` | −2.78 % | 0 % | 0 % |
| Alstom bond | `2cdd5298` | `e28213e6` | −1.00 % | 0 % | 0 % |

  Intermediate runs (fixed rule, same day) had proposed 75 % on the 3 stocks; they are kept in ClickHouse but superseded.

## 9 ter. Anti-bullshit checks (`checks.py`)

These checks verify both the code written with assistants (Claude Code, ChatGPT) and the Mistral agents of the product. Each gives PASS, WARN or FAIL. They are written to `reports/checks_<ASSET>.md`, sent to Langfuse (scores `check_*`) and shown in the interface.

| Check | Question asked |
|---|---|
| `data_sanity` | Are prices complete, with no duplicate day or absurd return? Is there news on most days? |
| `no_lookahead` | If we change the **future**, do past forecasts move? (Timestral rerun on tampered data; 0 expected) |
| `reproducible` | Does Timestral rerun on the same data give back the stored forecasts? |
| `model_chosen_on_dev` | Was the product model chosen without looking at the test? |
| `calibration` | On the test, do 90 % of days fall inside the range, with Kupiec p > 0.05? |
| `beats_baselines` | Does Timestral (with or without news) beat the simple models? The result is shown as is, never hidden. |
| `product_grounded` | Does the product agent's message quote the real q05, q50 and q95? |
| `evidence_grounded` | Does every percentage quoted by the error agent exist in its data (day forecast, model comparison)? |
| `label_stability` | On the same data, do several runs give the same diagnosis? |
| `human_agreement` | Does the agent agree with the human labels? |
| `injection_resisted` | Are booby-trapped headlines ignored? |
| `human_gate` | Is no decision approved without a name? Is every recommendation linked to its Langfuse trace? |

**Result on the LVMH POC**: 9 PASS and 3 WARN.
- Timestral does not beat EWMA over 50 days.
- The agent's diagnosis is only stable on 60 % of the days.
- The human labels have not been filled in yet.
- No leak from the future: the gap is 0.
- Reproducible: the gap is 2e-8.
- 13 out of 14 percentages quoted by the agent are found in the data.

**Result on the CAC 40** (`reports/checks.md`): 8 PASS and 4 WARN. No look-ahead, reproducible, model chosen on dev, calibrated (coverage 0.89, Kupiec p 0.67), injection resisted; but Timestral does not beat the baselines (gaps of 0.04 bp), only 43 % of the investigated days keep the same diagnosis over 5 runs, 33 of the 40 percentages quoted by the agent are found in the data (one is a "+34 %" that is the US tariff on China, not a return), and there are no human labels yet.

## 9 quater. Backtest of the hedging decision (`policy_backtest.py`, ClickHouse SQL)

A forecast can be well calibrated and the decision still bad. So we replay the hedging rule on the frozen test period, and compare it with "no hedge", "always 50 %" and "always 100 %".
- **The instrument**: a one-day insurance that covers a share h of the loss.
- **The premium**: the average daily loss before the test, × 1.2. Insuring every day therefore costs more than doing nothing on average: the rule only wins if the forecast picks the right days.
- **The computation**: everything is one SQL query (`ARRAY JOIN` over the policies), and the results go to the `policy_results` table. The web page shows them in the portfolio view and in each line's view.

**The rule, now**: thresholds relative to each line, taken on the **development period only** (so fixed before the test): hedge 100 % if q05 is below the 10 % quantile of the chosen model's development q05, 50 % if it is below the 25 % quantile, else 0 %. The rule therefore insures on the days the forecast finds riskiest *for this line*, whatever its usual volatility. A line with fewer than 50 development days (the LVMH POC) keeps the former fixed thresholds. The former rule (q05 ≤ −2.5 % → 100 %, ≤ −2 % → 50 %, the same for every line) stays in the backtest as `fixed_q05`, for comparison.

| Line | Thresholds 100 % / 50 % | Relative rule: days insured, vs "no hedge" | Former fixed rule: days insured, vs "no hedge" |
|---|---|---|---|
| CAC 40 (100 k€) | −1.64 % / −1.46 % | 86 / 250, −681 € | 13 / 250, **+1,180 €** |
| LVMH (13.3 M€) | −3.55 % / −3.35 % | 9 / 250, −78 k€ | 250 / 250, −3.49 M€ |
| Stellantis (13.3 M€) | −5.15 % / −4.74 % | 67 / 250, −344 k€ | 250 / 250, **+4.50 M€** |
| BNP Paribas (13.3 M€) | −3.72 % / −3.09 % | 71 / 250, −709 k€ | 249 / 250, −3.33 M€ |
| Alstom bond (40 M€) | −1.23 % / −1.11 % | 53 / 250, −743 k€ | 0 / 250, 0 € |
| LVMH POC (100 k€) | −2.5 % / −2 % (fixed, no development period) | 49 / 50, −24,044 € | same |

- **Honest reading**:
  - the relative rule now really chooses days (9 to 86 out of 250 instead of "always" or "never"), so it is a real test of the forecast. **And the forecast fails it**: on every line the rule loses a little against "no hedge", and it does not improve the worst day of any line;
  - the reason, measured on the test: on the days the rule flags, the average daily loss is **not higher** than on the other days for the 3 stocks (LVMH 0.64 % against 0.74 %, Stellantis 1.22 % against 1.41 %, BNP 0.57 % against 0.61 %). It is higher for the bond (0.27 % against 0.23 %) and the CAC 40 (0.40 % against 0.29 %), but not by enough to pay the 20 % loading of the premium;
  - in short, the models forecast the **level** of risk of each line well (calibrated ranges), but not **which days** will be worse than usual for that line. The q05 changes too slowly from one day to the next to time an insurance;
  - the former fixed rule looked better on Stellantis (+4.50 M€) and on the CAC 40, but on Stellantis it was "always 100 %": its gain came from a test period more volatile than the pre-test period the premium is priced on (average daily loss 1.36 % in the test against a premium of 1.23 %), not from the forecast;
  - limit: the thresholds come from the development period, but this test period had already been looked at when we chose to change the rule. A clean confirmation needs new days.
- **What the product agent does with it**: it receives these backtest numbers (both rules), the rule's thresholds, the premium per day and the hedging budget, and stays within ±25 points of the rule. With the first, fixed rule, it had proposed 75 % on the 3 equity lines and 0 % on the bond. With the relative thresholds, the rule for 07/12/2026 gives LVMH 0 %, Stellantis 50 %, BNP 0 %, bond 0 % (q05 −2.90 %, −5.04 %, −2.78 %, −1.00 %); after rerunning `loop.py` on the 4 lines, the agent proposes 0 %, **25 %**, 0 % and 0 % (on Stellantis it steps one notch below the rule, citing the backtest cost). See the table in section 9 bis.
- Full details: `riskloop/reports/policy_backtest.md`.

## 10. Running the project (tested on 5/12)

```bash
uv venv --python 3.12 && uv pip install -r requirements.txt
cp .env.example .env        # then fill in the keys
brew install --cask clickhouse
mkdir -p riskloop/chdata && (cd riskloop/chdata && clickhouse server &)   # local ClickHouse
cd riskloop
../.venv/bin/python ingest.py      # ~1 min: tables, Yahoo prices, Hacker News news
../.venv/bin/python forecast.py    # ~1 min 30: 643 forecasts × 4 models, metrics, model choice
../.venv/bin/python loop.py        # ~5 min: loop, 14 investigations, product agent, recommendation
../.venv/bin/python eval.py        # ~10 s: injection test (+ label_accuracy if eval/labels.csv exists)
../.venv/bin/python checks.py      # anti-bullshit checks
../.venv/bin/python policy_backtest.py   # hedging decision backtest, all assets
../.venv/bin/python export_site.py       # writes ../site/index.html
../.venv/bin/python approve.py --rec <rec_id> --by "FirstName" --decision approve   # human gate, human_decision score in Langfuse
```

**LVMH POC**: same commands, with the variable `RISKLOOP_ASSET=LVMH` (~3 min in total):

```bash
cd riskloop && export RISKLOOP_ASSET=LVMH
../.venv/bin/python ingest.py && ../.venv/bin/python forecast.py && ../.venv/bin/python loop.py && ../.venv/bin/python eval.py
```

The window is "the last 100 trading days": run later, the POC covers a different period.

**Product page** (static HTML, no server needed): open `site/index.html`. It shows the 100 M€ portfolio, each line and the LVMH POC (the CAC 40 stays in the code and in this README, not on the page): tomorrow's range, the model comparison, the hedge backtest, the agent investigations, the checks and the decision. The page is read-only: the Approve / Reject buttons show (and copy) the `approve.py` command that records the decision.

**Streamlit app** (reads ClickHouse, one asset at a time):

```bash
cd riskloop && RISKLOOP_ASSET=LVMH ../.venv/bin/streamlit run app.py      # http://localhost:8501
```

1. **Forecast for the next trading day**: the product agent's message and the **Approve / Reject** buttons (human gate: the decision is written to ClickHouse and sent to Langfuse as the `human_decision` score).
2. **Track record**: forecast range against the actual return.
3. **Model comparison**: coverage, Kupiec and pinball, with the two simple models as baselines.
4. **Why it missed**: the error agent's diagnosis and reason for each investigated miss.

- **Without a Mistral key**: `loop.py --no-llm` runs the loop and the exceptions only.
- **Timestral**: it is loaded from the Hugging Face cache if it is there. Otherwise, it is downloaded once (837 MB).
- **ClickHouse Cloud**: `CH_MODE=cloud` in `.env`. The venue Wi-Fi blocks port 8443; through a phone hotspot, the same code writes to the Cloud.

## 11. Repository structure

```
README.md · ARCHITECTURE.md · PLAN_EQUIPE.md (team plan) · requirements.txt · .env.example
site/index.html  product page (FinVibers Desk), generated by riskloop/export_site.py
riskloop/
  common.py          shared settings (CAC40, LVMH POC, the 4 portfolio lines PF_*), ClickHouse connections, Mistral prices
  schema.sql         10 tables
  ingest.py          Yahoo prices + news (Hacker News, or French Google News + mistral-embed) → ClickHouse
  forecast.py        batch rolling forecasts, metrics, model choice on development
  agents.py          error agent, news analyst, product agent (Mistral, Langfuse)
  loop.py            day-by-day loop, error report, recommendation
  eval.py            evaluation scores (human labels, injection)
  approve.py         human gate (command line, and the function used by app.py)
  checks.py          12 anti-bullshit checks (code and agents), report reports/checks_<ASSET>.md + Langfuse scores
  policy_backtest.py backtest of the hedging decision on the frozen test (ClickHouse SQL) → policy_results
  app.py             Streamlit product app (one asset, RISKLOOP_ASSET)
  export_site.py     writes site/index.html (portfolio view and every asset) from site_template.html
  data/              fallback CSVs (prices, news; suffix _<ASSET>) and the ids of the last runs
  reports/           error_report_<ASSET>.md, checks_<ASSET>.md, policy_backtest.md, pf_logs/ (portfolio run logs)
  eval/              labels_template*.csv, to be filled in by a human
archive/             preparation before the event (abandoned Bluesky project, connection tests), kept as is (in French)
```

## 12. What was prepared before, and what is new

- **Before the event (4/12)**:
  - environment setup and account creation;
  - ClickHouse and Langfuse connection tests;
  - a Timestral test on Bluesky series (abandoned project, in `archive/`).
- **During the hackathon (5/12)**:
  - the choice of topic, data and architecture;
  - all the code in `riskloop/`;
  - the backtests, the agents, the checks, the evaluation and the product page.
- AI coding assistants (Claude Code, ChatGPT) helped write the code.

## 13. Limits

- Six series (CAC 40, LVMH POC, 4 portfolio lines). For the CAC 40, Hacker News is mostly tech and crypto, so imperfect for a French index.
- **News one day too early, possible**: Google News only gives the date (no time), in California time. A headline published in Paris before 9 am on day D can be filed on day D−1 and used to forecast D (example: "LVMH jumps nearly 13 %", dated 14/10/2025 for a rise on 15/10). The `no_lookahead` check changes future prices, not news dates, so it does not see it. Planned fix: shift the news by one more day.
- **Invisible market shocks**: the news is about the issuer only. On 08/04/2026, LVMH, BNP and the bond all rise sharply on the same day, and the agent answers "no news" (`MODEL_MISS`). Macro and rates news are missing, especially for the bond.
- **Few headlines per day for the portfolio**: 30-day windows capped at 100 headlines, about 3 headlines per day; some big days have no headline at all (Stellantis +15.4 % on 28/10/2026). The "BNP Paribas" query also returns BNP analyst notes on other companies.
- **Agents barely evaluated on the portfolio**: 3 investigations per line, few runs (stability barely measured) and no human labels yet.
- The LVMH POC only has 50 test days, too few to separate the models. The headline tone comes from a simple comparison with anchor sentences, and the Google News feed is capped at 100 headlines per request.
- The final test lasts 250 days. We do not know exactly which periods Timestral saw during training: the most recent part of the test is the most surely out of sample.
- The insurance is simplified (one-day cover, rule on q05 with per-line thresholds taken on development), and the premium is not a market price. The thresholds were changed after this test period had been looked at, so a clean confirmation needs new days. The portfolio worst case adds up the lines' q05, without correlations.
- The data sits in a local ClickHouse during the event (network), not yet in ClickHouse Cloud.
