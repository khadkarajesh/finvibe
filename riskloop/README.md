# riskloop/

Code of the RiskLoop product. All the documentation is in the [main README](../README.md) (data, method, results, agents, commands) and in [`ARCHITECTURE.md`](../ARCHITECTURE.md).

Run order: `ingest.py` → `forecast.py` → `loop.py` → `eval.py` → `checks.py` → `policy_backtest.py` → `export_site.py` → `approve.py` (human decision).
