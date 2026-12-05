-- Schema ClickHouse du projet (une instruction par bloc, separees par des points-virgules)
-- Principe des slides : tout atterrit dans ClickHouse (donnees brutes, chaque prevision, chaque sortie d'agent)

CREATE TABLE IF NOT EXISTS series_hourly (
    hour DateTime('UTC'),
    lang LowCardinality(String),
    total_posts UInt64,
    flagged_posts UInt64
) ENGINE = MergeTree ORDER BY (lang, hour);

CREATE TABLE IF NOT EXISTS lexicon_precision (
    run_id String,
    created_at DateTime('UTC') DEFAULT now(),
    lang LowCardinality(String),
    judge_model String,
    n UInt32,
    precision_rate Float64,
    human_agreement Nullable(Float64)
) ENGINE = MergeTree ORDER BY (lang, created_at);

CREATE TABLE IF NOT EXISTS forecasts (
    run_id String,
    created_at DateTime('UTC') DEFAULT now(),
    model_name String,
    model_size String,
    origin DateTime('UTC'),
    lang LowCardinality(String),
    hour DateTime('UTC'),
    horizon_h UInt16,
    context_h UInt16,
    p10 Float64,
    p50 Float64,
    p90 Float64
) ENGINE = MergeTree ORDER BY (run_id, lang, hour);

CREATE TABLE IF NOT EXISTS backtest_hourly (
    run_id String,
    method LowCardinality(String),
    lang LowCardinality(String),
    origin DateTime('UTC'),
    hour DateTime('UTC'),
    predicted Float64,
    p10 Nullable(Float64),
    p90 Nullable(Float64),
    actual Float64
) ENGINE = MergeTree ORDER BY (run_id, method, lang, origin, hour);

CREATE TABLE IF NOT EXISTS backtest_summary (
    run_id String,
    method LowCardinality(String),
    lang LowCardinality(String),
    mae Float64,
    mape Float64,
    coverage_p10_p90 Nullable(Float64),
    understaffed_hours Float64,
    wasted_moderator_hours Float64,
    cost_eur Float64,
    sla Float64,
    hours_below_sla UInt32
) ENGINE = MergeTree ORDER BY (run_id, method, lang);

CREATE TABLE IF NOT EXISTS agent_runs (
    run_id String,
    trace_id String,
    created_at DateTime('UTC') DEFAULT now(),
    origin DateTime('UTC'),
    agent_name LowCardinality(String),
    parent_agent LowCardinality(String),
    model String,
    input_text String,
    output_text String,
    tools_called Array(String),
    prompt_tokens UInt32,
    completion_tokens UInt32,
    cost_eur Float64,
    latency_ms UInt32
) ENGINE = MergeTree ORDER BY (created_at, run_id);

CREATE TABLE IF NOT EXISTS staffing_plans (
    plan_id String,
    run_id String,
    created_at DateTime('UTC') DEFAULT now(),
    origin DateTime('UTC'),
    lang LowCardinality(String),
    shift_start DateTime('UTC'),
    shift_end DateTime('UTC'),
    moderators UInt16,
    quantile LowCardinality(String),
    expected_cost_eur Float64,
    expected_sla Float64,
    status LowCardinality(String),
    decided_at Nullable(DateTime('UTC'))
) ENGINE = MergeTree ORDER BY (origin, lang, shift_start)
