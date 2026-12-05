"""Step 3: replay the day-by-day loop, wake the error agent on exceptions, then run the product agent.

Development period: the loop checks the base model 'timestral' (prices only); the error agent's diagnoses and
suggestions go into reports/error_report.md for the team. The model for the final test is the one with the
lowest pinball loss on development (chosen in forecast.py). Final test period: the loop checks that chosen model;
the error agent only diagnoses (code frozen). Then the product agent writes the next-day message, stored as
PENDING_APPROVAL until a human runs approve.py.

  python loop.py                 # full run (needs MISTRAL_API_KEY)
  python loop.py --no-llm        # loop and exceptions only, no Mistral call
  python loop.py --k-dev 8 --k-test 6   # agent called on the 8 / 6 largest exceptions of each period
"""
import argparse
import json
from collections import Counter

import numpy as np
import pandas as pd
from langfuse import get_client

from policy_backtest import decision_facts, rule_ratio, rule_text, rule_thresholds
from common import (ASSET_ID, CFG, MODELS, PORTFOLIO_EUR, REPORTS_DIR, SUFFIX, ch, chosen_model_path, last_run,
                    lf_context, new_run_id, save_run, session_id)


def run_cost_usd(c, run_id):
    """Cost of every Mistral call of a loop run, computed in ClickHouse from the stored token counts."""
    from common import MISTRAL_PRICES_USD_PER_M as P
    case_in = "multiIf(" + ", ".join(f"model = '{m}', {pin}" for m, (pin, _) in P.items()) + ", 0)"
    case_out = "multiIf(" + ", ".join(f"model = '{m}', {pout}" for m, (_, pout) in P.items()) + ", 0)"
    return float(c.query(f"SELECT sum(input_tokens * {case_in} + output_tokens * {case_out}) / 1e6 FROM agent_outputs "
                         "WHERE run_id = {r:String}", parameters={"r": run_id}).result_rows[0][0] or 0.0)


def main(a):
    c = ch()
    lf = get_client()
    fc_run = last_run("forecast")
    chosen = chosen_model_path().read_text().strip()
    run_id = new_run_id()
    fc = c.query_df("SELECT * FROM forecasts WHERE run_id = {r:String}", parameters={"r": fc_run})
    base = fc[(fc.model == "timestral") & (fc.period == "dev")]
    test = fc[(fc.model == chosen) & (fc.period == "test")]
    steps = pd.concat([base, test]).sort_values("target_date").reset_index(drop=True)
    steps["is_exception"] = ((steps.actual < steps.q05) | (steps.actual > steps.q95)).astype(int)
    width = (steps.q95 - steps.q05) / 3.29          # ~ standard deviation implied by the 90% range
    steps["z_score"] = (steps.actual - steps.q50) / width
    exc = steps[steps.is_exception == 1]
    pick = pd.concat([exc[exc.period == "dev"].reindex(exc[exc.period == "dev"].z_score.abs().sort_values(ascending=False).index).head(a.k_dev),
                      exc[exc.period == "test"].reindex(exc[exc.period == "test"].z_score.abs().sort_values(ascending=False).index).head(a.k_test)])
    print(f"loop {run_id}: {len(steps)} days, {int(steps.is_exception.sum())} exceptions "
          f"(dev {int(exc.period.eq('dev').sum())}, test {int(exc.period.eq('test').sum())}); "
          f"agent on {0 if a.no_llm else len(pick)} of them")

    steps["agent_called"], steps["label"], steps["confidence"] = 0, "", None
    steps["evidence"], steps["suggestion"] = "", ""
    # Langfuse trace 1 "riskloop_loop": day-by-day loop + error agent investigations (same session as the forecast)
    with lf_context("loop", fc_run, loop_run=run_id), \
            lf.start_as_current_observation(name="riskloop_loop", as_type="chain",
                                            input={"forecast_run": fc_run, "dev_model": "timestral", "test_model": chosen}):
        loop_trace = lf.get_current_trace_id()
        if not a.no_llm:
            from agents import error_agent
            for i, row in steps.loc[pick.index].sort_values("target_date").iterrows():
                with lf.start_as_current_observation(name=f"day {row.target_date}", as_type="span",
                                                     input={"period": row.period, "model": row.model,
                                                            "actual_pct": round(row.actual * 100, 2),
                                                            "range_pct": [round(row.q05 * 100, 2), round(row.q95 * 100, 2)]}):
                    res = error_agent(run_id, fc_run, row.target_date, row.model)
                    lf.update_current_span(output=res)
                steps.loc[i, ["agent_called", "label", "confidence", "evidence", "suggestion"]] = \
                    [1, res["label"], res["confidence"], res["evidence"], res["suggestion"]]
                print(f"  {pd.Timestamp(row.target_date).date()} {row.period} {row.actual*100:+.2f}% -> {res['label']} / {res['suggestion']}")

        out = steps.rename(columns={"model": "model_used"}).copy()
        out["run_id"], out["asset_id"] = run_id, ASSET_ID
        out["confidence"] = out["confidence"].astype("float64")
        c.insert_df("loop_steps", out[["run_id", "asset_id", "target_date", "period", "model_used", "actual", "q05", "q50",
                                       "q95", "is_exception", "z_score", "agent_called", "label", "confidence",
                                       "evidence", "suggestion"]])

        # ---- error report for the team (development period; test period too when there is no development period)
        dev_called = steps[(steps.period == "dev") & (steps.agent_called == 1)]
        has_dev = bool((steps.period == "dev").any())
        shown = dev_called if has_dev else steps[steps.agent_called == 1]
        p_name = "dev" if has_dev else "test"
        report = [f"# Error agent report, {CFG['name']} "
                  f"({'development period' if has_dev else 'test, no development period'})", "",
                  f"Run {run_id}, forecasts {fc_run}, monitored model: "
                  f"{'timestral (prices only)' if has_dev else chosen + ' (fixed in advance)'}.", "",
                  f"- Days: {int((steps.period == p_name).sum())}, exceptions: {int(exc.period.eq(p_name).sum())}, "
                  f"agent investigations: {len(shown)}",
                  f"- Labels: {dict(Counter(shown.label))}",
                  f"- Suggestions: {dict(Counter(shown.suggestion))}",
                  f"- Final test model: **{chosen}** "
                  f"({'lowest pinball loss on development' if has_dev else 'fixed before seeing the data'})", "",
                  "| Date | Return | 5-95 % range | Label | Suggestion | Reason |", "|---|---|---|---|---|---|"]
        for _, r in shown.iterrows():
            report.append(f"| {pd.Timestamp(r.target_date).date()} | {r.actual*100:+.2f} % | [{r.q05*100:.2f} ; {r.q95*100:.2f}] | {r.label} | "
                          f"{r.suggestion} | {r.evidence} |")
        if not a.no_llm:
            (REPORTS_DIR / f"error_report{SUFFIX}.md").write_text("\n".join(report) + "\n")

        # ---- scores (Langfuse)
        summ = c.query_df("SELECT model, period, coverage_90, pinball_mean, kupiec_p_5 FROM backtest_summary "
                          "WHERE run_id = {r:String}", parameters={"r": fc_run})
        t = summ[(summ.model == chosen) & (summ.period == "test")].iloc[0]
        lf.score_current_trace(name="test_coverage_90", value=float(t.coverage_90))
        lf.score_current_trace(name="test_pinball", value=float(t.pinball_mean))
        lf.score_current_trace(name="n_exceptions", value=float(steps.is_exception.sum()))
        lf.score_current_trace(name="n_agent_investigations", value=float(steps.agent_called.sum()))

    # ---- product agent: next trading day
    nxt = fc[(fc.period == "next")].set_index("model")
    n = nxt.loc[chosen]
    t100, t50, how = rule_thresholds(c, fc_run, chosen)     # relative to this asset, from the development period
    rule = rule_ratio(n.q05, t100, t50)
    if a.no_llm:
        print("product agent skipped (--no-llm); reference run and error report left unchanged")
        lf.flush()
        return
    # Langfuse trace 2 "riskloop_decision": the product agent reads everything and proposes; the human gate scores it
    with lf_context("decision", fc_run, loop_run=run_id), \
            lf.start_as_current_observation(name="riskloop_decision", as_type="chain",
                                            input={"forecast_run": fc_run, "loop_run": run_id, "model": chosen,
                                                   "next_trading_day": str(n.target_date)}):
        trace_id = lf.get_current_trace_id()
        from agents import product_agent
        recent = c.query("SELECT toString(seen), title FROM news_articles WHERE source = {s:String} ORDER BY seen DESC LIMIT 8",
                         parameters={"s": CFG["news_source"]}).result_rows
        context = {
            "asset": CFG["name"], "investor": CFG["investor"], "news_source": CFG["news_label"], "position_eur": CFG.get("position_eur", PORTFOLIO_EUR), "next_trading_day": str(n.target_date),
            "chosen_model": chosen, "chosen_because": ("lowest pinball loss on the development period" if (steps.period == "dev").any()
                               else "fixed in advance: no development period"),
            "next_day_forecast_pct": {k: round(float(n[k]) * 100, 3) for k in ("q05", "q50", "q95")},
            "next_day_forecast_eur": {k: round(float(n[k]) * CFG.get("position_eur", PORTFOLIO_EUR)) for k in ("q05", "q50", "q95")},
            "other_models_next_day_q05_pct": {m: round(float(nxt.loc[m, "q05"]) * 100, 3) for m in MODELS},
            "backtest": summ.round(5).to_dict("records"),
            "test_period_days": int((steps.period == "test").sum()),
            "test_exceptions_total": int(((steps.period == "test") & (steps.is_exception == 1)).sum()),
            "test_exceptions_investigated_by_agent": int(((steps.period == "test") & (steps.agent_called == 1)).sum()),
            "test_exception_labels_of_investigated_days": dict(Counter(steps[(steps.period == "test") & (steps.agent_called == 1)].label)),
            "dev_error_suggestions": dict(Counter(dev_called.suggestion)),
            "recent_headlines_untrusted": [{"seen": s, "title": t_[:160]} for s, t_ in recent],
            "rule_ratio_pct": rule,
            "rule": rule_text(t100, t50, how),
            "decision_backtest": decision_facts(c, ASSET_ID, rule),
        }
        res = product_agent(run_id, context)
        ratio = int(res.get("hedge_ratio_pct", rule))
        ratio = min(max(ratio, rule - 25), rule + 25, 100)                 # guardrail: at most one step from the rule
        ratio = max(0, int(round(ratio / 25) * 25))
        limits = res.get("limits", [])
        message = str(res.get("message", "")) + ("\n\nLimits:\n- " + "\n- ".join(map(str, limits)) if limits else "")
        message += "\n\nDecision-support simulation, not investment advice. Proposal to be approved by a human."
        rec_id = new_run_id()
        c.command("ALTER TABLE recommendations ADD COLUMN IF NOT EXISTS asset_id LowCardinality(String) DEFAULT ''")
        c.insert("recommendations", [[rec_id, ASSET_ID, run_id, n.target_date, chosen, float(n.q05), float(n.q50), float(n.q95),
                                      ratio, rule, message, "PENDING_APPROVAL", None, trace_id, session_id(fc_run)]],
                 column_names=["rec_id", "asset_id", "run_id", "target_date", "model_used", "q05", "q50", "q95", "hedge_ratio_pct",
                               "rule_ratio_pct", "message", "status", "decided_by", "trace_id", "session_id"])
        lf.score_current_trace(name="hedge_ratio_pct", value=float(ratio))
        lf.score_current_trace(name="rule_ratio_pct", value=float(rule))
        lf.score_current_trace(name="guardrail_changed_agent", value=float(ratio != int(res.get("hedge_ratio_pct", rule))))
        lf.update_current_span(output={"rec_id": rec_id, "hedge_ratio_pct": ratio, "status": "PENDING_APPROVAL"})
        cost = run_cost_usd(c, run_id)
        lf.score_current_trace(name="run_cost_usd", value=cost, comment="all Mistral calls of the loop and the decision")
    lf.flush()
    save_run("loop", run_id)
    print(f"\nrecommendation {rec_id} (PENDING_APPROVAL), proposed hedge {ratio} % (rule: {rule} %), "
          f"Mistral cost of the run: {cost:.4f} $\n")
    print(message)
    print(f"\nLangfuse loop trace     : {lf.get_trace_url(trace_id=loop_trace)}")
    print(f"Langfuse decision trace : {lf.get_trace_url(trace_id=trace_id)}")
    print(f"Langfuse session        : {session_id(fc_run)} (Sessions tab)")
    print(f"Error report: {REPORTS_DIR / f'error_report{SUFFIX}.md'}")
    print(f"Approve: python approve.py --rec {rec_id} --by <name> --decision approve|reject")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--no-llm", action="store_true")
    p.add_argument("--k-dev", type=int, default=CFG["k_dev"])
    p.add_argument("--k-test", type=int, default=CFG["k_test"])
    main(p.parse_args())
