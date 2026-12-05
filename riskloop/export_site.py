"""Writes site/index.html: the FinVibers Desk page, filled with the real RiskLoop results read from ClickHouse.

  cd riskloop && ../.venv/bin/python export_site.py      # then open ../site/index.html

Read-only: the page shows each recommendation's status; the human decision is recorded with approve.py or app.py.
"""
import json
from pathlib import Path

import pandas as pd

from common import ASSETS, DATA_DIR, HEDGE_BUDGET, MONEY_MARKET, PORTFOLIO, PORTFOLIO_EUR, PORTFOLIO_TOTAL_EUR, REPORTS_DIR, ch

OUT = Path(__file__).resolve().parent.parent / "site" / "index.html"
VIEWS = [*PORTFOLIO, "LVMH", "CAC40"]
SHORT = {"PF_LVMH": "LVMH", "PF_STLA": "Stellantis", "PF_BNP": "BNP Paribas", "PF_ALSTOM": "Alstom bond",
         "LVMH": "LVMH · 100-day POC", "CAC40": "CAC 40 (index)"}


def trace_url(tid):
    if not tid:
        return None
    try:
        from langfuse import get_client
        return get_client().get_trace_url(trace_id=tid)
    except Exception:
        return None


def checks(sfx):
    p = REPORTS_DIR / f"checks{sfx}.md"
    if not p.exists():
        return []
    rows = [l.strip().strip("|").split("|", 2) for l in p.read_text().splitlines() if l.startswith("| ") and "| Check |" not in l]
    return [{"name": r[0].strip(), "status": r[1].strip(), "detail": r[2].strip()} for r in rows
            if len(r) == 3 and r[1].strip() in ("PASS", "WARN", "FAIL")]          # skips the header row


def view(c, aid):
    sfx = "" if aid == "CAC40" else f"_{aid}"
    cfg = ASSETS[aid]
    fc_run = (DATA_DIR / f"last_forecast_run{sfx}.txt").read_text().strip()
    loop_run = (DATA_DIR / f"last_loop_run{sfx}.txt").read_text().strip()
    chosen = (DATA_DIR / f"chosen_model{sfx}.txt").read_text().strip()
    pos = cfg.get("position_eur", PORTFOLIO_EUR)
    px = c.query_df("SELECT date, close FROM prices_daily FINAL WHERE asset_id = {a:String} ORDER BY date DESC LIMIT 60",
                    parameters={"a": aid}).sort_values("date")
    hist = (px.close / px.close.iloc[-1] * pos).round(0).tolist()
    nx = c.query_df("SELECT model, q05, q50, q95, toString(target_date) AS d FROM forecasts WHERE run_id = {r:String} "
                    "AND period = 'next'", parameters={"r": fc_run}).set_index("model")
    sm = c.query_df("SELECT model, period, n_days, coverage_90, exc_low_5, kupiec_p_5, pinball_mean FROM backtest_summary "
                    "WHERE run_id = {r:String}", parameters={"r": fc_run})
    test = sm[sm.period == "test"].set_index("model")
    exc = c.query_df("SELECT toString(target_date) AS d, actual, q05, q95, label, confidence, suggestion, evidence, period "
                     "FROM loop_steps WHERE run_id = {l:String} AND agent_called = 1 ORDER BY target_date DESC",
                     parameters={"l": loop_run})
    n_exc = c.query("SELECT countIf(is_exception = 1), count() FROM loop_steps WHERE run_id = {l:String}",
                    parameters={"l": loop_run}).result_rows[0]
    per_day = c.query_df("SELECT toString(target_date) AS d, count() AS calls, sum(input_tokens + output_tokens) AS tokens, "
                         "sum(latency_ms) / 1000 AS secs FROM agent_outputs WHERE run_id = {l:String} AND target_date IS NOT NULL "
                         "GROUP BY d", parameters={"l": loop_run}).set_index("d")
    tot = c.query("SELECT count(), sum(input_tokens + output_tokens) FROM agent_outputs WHERE run_id = {l:String}",
                  parameters={"l": loop_run}).result_rows[0]
    rec = c.query_df("SELECT rec_id, hedge_ratio_pct, rule_ratio_pct, message, status, decided_by, trace_id, session_id "
                     "FROM recommendations FINAL WHERE run_id = {l:String} ORDER BY made_at DESC LIMIT 1",
                     parameters={"l": loop_run})
    r = rec.iloc[0] if not rec.empty else None
    n = nx.loc[chosen]
    out_exc = []
    for _, e in exc.iterrows():
        bound = e.q05 if e.actual < e.q05 else e.q95
        st = per_day.loc[e.d] if e.d in per_day.index else None
        out_exc.append({"date": e.d, "period": e.period, "actual": round(e.actual * 100, 2), "bound": round(bound * 100, 2),
                        "label": e.label, "conf": float(e.confidence or 0), "suggestion": e.suggestion, "evidence": e.evidence,
                        "calls": int(st.calls) if st is not None else 0, "tokens": int(st.tokens) if st is not None else 0,
                        "secs": round(float(st.secs), 1) if st is not None else 0})
    return {
        "id": aid, "short": SHORT[aid], "name": cfg["name"], "news": cfg["news_label"], "position": pos,
        "chosen": chosen, "next_day": n.d, "q05": float(n.q05), "q50": float(n.q50), "q95": float(n.q95), "history": hist,
        "n_days": int(n_exc[1]), "n_exc": int(n_exc[0]), "test_days": int(test.loc[chosen, "n_days"]),
        "coverage": float(test.loc[chosen, "coverage_90"]), "kupiec": float(test.loc[chosen, "kupiec_p_5"]),
        "models": [{"model": m, "coverage": float(test.loc[m, "coverage_90"]), "kupiec": float(test.loc[m, "kupiec_p_5"]),
                    "pinball": float(test.loc[m, "pinball_mean"] * 1e4)} for m in ("timestral", "timestral_news", "hist_sim", "ewma")],
        "exceptions": out_exc, "calls": int(tot[0]), "tokens": int(tot[1] or 0),
        "rec": None if r is None else {"id": r.rec_id, "hedge": int(r.hedge_ratio_pct), "rule": int(r.rule_ratio_pct),
                                       "message": r.message, "status": r.status, "by": r.decided_by,
                                       "trace": trace_url(r.trace_id), "session": r.session_id},
        "checks": checks(sfx), "fc_run": fc_run, "loop_run": loop_run,
        "policy": c.query_df("SELECT policy, n_days, days_insured, premiums_eur, uncovered_loss_eur, total_cost_eur, "
                             "worst_day_eur FROM policy_results WHERE run_id = {r:String} ORDER BY total_cost_eur",
                             parameters={"r": fc_run}).to_dict("records"),
    }


def main():
    c = ch()
    views = {aid: view(c, aid) for aid in VIEWS}
    lines = []
    for aid in PORTFOLIO:
        v = views[aid]
        lines.append({"id": aid, "short": v["short"], "weight": PORTFOLIO[aid]["weight"], "position": v["position"],
                      "q05": v["q05"] * v["position"], "q50": v["q50"] * v["position"], "q95": v["q95"] * v["position"],
                      "hedge": v["rec"]["hedge"] if v["rec"] else None, "status": v["rec"]["status"] if v["rec"] else "",
                      "model": v["chosen"], "coverage": v["coverage"],
                      "checks": {s: sum(1 for k in v["checks"] if k["status"] == s) for s in ("PASS", "WARN", "FAIL")}})
    mm = PORTFOLIO_TOTAL_EUR * MONEY_MARKET["weight"] / 100
    carry = mm * MONEY_MARKET["rate"] / 252
    data = {"views": views, "portfolio": {
        "total": PORTFOLIO_TOTAL_EUR, "lines": lines, "money_market": {"name": MONEY_MARKET["name"], "value": mm, "carry": carry},
        "hedge_budget": PORTFOLIO_TOTAL_EUR * HEDGE_BUDGET["weight"] / 100,
        "worst": sum(l["q05"] for l in lines) + carry, "median": sum(l["q50"] for l in lines) + carry,
        "next_day": views["PF_LVMH"]["next_day"]},
        "generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")}
    tpl = (Path(__file__).resolve().parent / "site_template.html").read_text()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, default=str)))
    print(f"written: {OUT} ({OUT.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
