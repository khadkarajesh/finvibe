CREATE TABLE IF NOT EXISTS prices_daily (
  asset_id LowCardinality(String), date Date, close Float64, ret Float64,
  source LowCardinality(String), loaded_at DateTime DEFAULT now()
) ENGINE = ReplacingMergeTree(loaded_at) ORDER BY (asset_id, date);

CREATE TABLE IF NOT EXISTS news_daily (
  date Date, source LowCardinality(String), feature LowCardinality(String), value Float64,
  loaded_at DateTime DEFAULT now()
) ENGINE = ReplacingMergeTree(loaded_at) ORDER BY (source, feature, date);

CREATE TABLE IF NOT EXISTS news_articles (
  seen DateTime, source LowCardinality(String), title String, url String, score UInt32, is_stress UInt8,
  tone Float64 DEFAULT 0
) ENGINE = ReplacingMergeTree ORDER BY (source, seen, title);

CREATE TABLE IF NOT EXISTS forecasts (
  run_id String, made_at DateTime DEFAULT now(), asset_id LowCardinality(String),
  model LowCardinality(String), model_size LowCardinality(String), config String,
  period LowCardinality(String), origin_date Date, target_date Date, horizon UInt8,
  q01 Float64, q05 Float64, q10 Float64, q50 Float64, q90 Float64, q95 Float64, q99 Float64,
  actual Nullable(Float64)
) ENGINE = MergeTree ORDER BY (asset_id, model, target_date, made_at);

CREATE TABLE IF NOT EXISTS backtest_summary (
  run_id String, made_at DateTime DEFAULT now(), asset_id LowCardinality(String),
  model LowCardinality(String), period LowCardinality(String), n_days UInt32,
  coverage_90 Float64, exc_low_5 UInt32, kupiec_p_5 Float64,
  pinball_mean Float64, mae_q50 Float64, mae_zero Float64
) ENGINE = MergeTree ORDER BY (asset_id, made_at);

CREATE TABLE IF NOT EXISTS loop_steps (
  run_id String, made_at DateTime DEFAULT now(), asset_id LowCardinality(String),
  target_date Date, period LowCardinality(String), model_used LowCardinality(String),
  actual Float64, q05 Float64, q50 Float64, q95 Float64, is_exception UInt8, z_score Float64,
  agent_called UInt8, label LowCardinality(String), confidence Nullable(Float32),
  evidence String, suggestion LowCardinality(String)
) ENGINE = MergeTree ORDER BY (run_id, target_date);

CREATE TABLE IF NOT EXISTS agent_outputs (
  run_id String, made_at DateTime DEFAULT now(), agent LowCardinality(String),
  target_date Nullable(Date), model LowCardinality(String),
  input_tokens UInt32, output_tokens UInt32, latency_ms UInt32, payload String
) ENGINE = MergeTree ORDER BY (run_id, made_at);

CREATE TABLE IF NOT EXISTS recommendations (
  rec_id String, made_at DateTime DEFAULT now(), run_id String, target_date Date,
  model_used LowCardinality(String), q05 Float64, q50 Float64, q95 Float64,
  hedge_ratio_pct UInt8, rule_ratio_pct UInt8, message String,
  status LowCardinality(String), decided_by Nullable(String),
  trace_id String DEFAULT '', session_id String DEFAULT ''
) ENGINE = ReplacingMergeTree(made_at) ORDER BY rec_id;

CREATE TABLE IF NOT EXISTS exception_labels (
  asset_id LowCardinality(String), date Date, label LowCardinality(String),
  labeled_by String, note String
) ENGINE = ReplacingMergeTree ORDER BY (asset_id, date);

CREATE TABLE IF NOT EXISTS policy_results (
  run_id String, made_at DateTime DEFAULT now(), asset_id LowCardinality(String) DEFAULT '', policy LowCardinality(String),
  n_days UInt32, days_insured UInt32, premiums_eur Float64, uncovered_loss_eur Float64,
  total_cost_eur Float64, worst_day_eur Float64
) ENGINE = MergeTree ORDER BY (run_id, policy);
