"""Backtest of the DECISION (hedging rule), on the frozen test period of every asset, computed in ClickHouse SQL.

Question: does insuring on the days the forecast says are risky beat not insuring, or insuring all the time?
Instrument (simple and stated): one-day insurance covering a fraction h of the position's loss that day.
Premium per insured euro = average daily loss before the test period x 1.2 (fair price + 20 % loading), so insuring
every day costs MORE than not insuring on average: the rule only wins if the forecast picks the right days.
Policies:
  no_hedge          h = 0
  always_50         h = 0.5 every day
  always_100        h = 1 every day (if the rule matches it, the forecast is not choosing anything)
  rule_q05          the product's rule, with thresholds RELATIVE to the asset, fixed before the test:
                    h = 1 if q05 <= P10, 0.5 if q05 <= P25, else 0, where P10 / P25 are the 10 % / 25 % quantiles of
                    the chosen model's q05 over the development period (fallback: the fixed thresholds below when an
                    asset has fewer than MIN_DEV_DAYS development forecasts). It insures on the ~10-25 % of days the
                    forecast finds riskiest FOR THIS ASSET, whatever its usual volatility.
  fixed_q05         the former rule, same thresholds for every asset: h = 1 if q05 <= -2.5 %, 0.5 if q05 <= -2 %.
                    Designed for an index: it insured every day on single stocks and never on the bond.
Results go to the ClickHouse table policy_results and to reports/policy_backtest.md.

  python policy_backtest.py
"""
import pandas as pd

from common import ASSETS, DATA_DIR, HEDGE_BUDGET, PORTFOLIO, PORTFOLIO_EUR, PORTFOLIO_TOTAL_EUR, REPORTS_DIR, ch

VIEWS = [*PORTFOLIO, "LVMH", "CAC40"]
SQL = """
WITH (SELECT min(target_date) FROM forecasts WHERE run_id = {r:String} AND period = 'test') AS test_start,
     (SELECT avg(greatest(-ret, 0)) * 1.2 FROM prices_daily FINAL
      WHERE asset_id = {a:String} AND date < test_start) AS prem
SELECT policy, count() AS n_days, countIf(h > 0) AS days_insured,
       sum(h * prem) * {pos:Float64} AS premiums_eur,
       sum(greatest(-actual, 0) * (1 - h)) * {pos:Float64} AS uncovered_loss_eur,
       premiums_eur + uncovered_loss_eur AS total_cost_eur,
       min(actual + greatest(-actual, 0) * h - h * prem) * {pos:Float64} AS worst_day_eur,
       any(prem) AS premium_rate
FROM (
  SELECT actual, q05, tupleElement(ph, 1) AS policy, tupleElement(ph, 2) AS h
  FROM forecasts
  ARRAY JOIN [('no_hedge', 0.), ('always_50', 0.5), ('always_100', 1.),
              ('rule_q05', multiIf(q05 <= {t100:Float64}, 1., q05 <= {t50:Float64}, 0.5, 0.)),
              ('fixed_q05', multiIf(q05 <= -0.025, 1., q05 <= -0.02, 0.5, 0.))] AS ph
  WHERE run_id = {r:String} AND model = {m:String} AND period = 'test'
)
GROUP BY policy ORDER BY total_cost_eur
"""


HEDGE_BUDGET_EUR = PORTFOLIO_TOTAL_EUR * HEDGE_BUDGET["weight"] / 100     # 10 M EUR for the whole portfolio
FIXED_T100, FIXED_T50 = -0.025, -0.02      # former absolute thresholds, kept as fallback and for comparison
MIN_DEV_DAYS = 50


def rule_thresholds(c, fc_run, chosen):
    """Thresholds of the hedging rule for one asset, from the development period only (so fixed before the test).

    Returns (t100, t50, how): hedge 100 % if q05 <= t100, 50 % if q05 <= t50.
    """
    n, p10, p25 = c.query("SELECT count(), quantileExact(0.10)(q05), quantileExact(0.25)(q05) FROM forecasts "
                          "WHERE run_id = {r:String} AND model = {m:String} AND period = 'dev'",
                          parameters={"r": fc_run, "m": chosen}).result_rows[0]
    if n >= MIN_DEV_DAYS:
        return float(p10), float(p25), f"relative: 10 % / 25 % quantiles of the {n} development q05 of {chosen}"
    return FIXED_T100, FIXED_T50, f"fixed: only {n} development days, absolute thresholds -2.5 % / -2 %"


def rule_ratio(q05, t100, t50):
    """Hedge ratio (%) proposed by the rule for a forecast q05."""
    return 100 if q05 <= t100 else 50 if q05 <= t50 else 0


def rule_text(t100, t50, how):
    return (f"hedge 100 % if q05 <= {t100 * 100:.2f} %, 50 % if q05 <= {t50 * 100:.2f} %, else 0 % "
            f"(thresholds {how}; fixed before the test)")


def last_runs(aid):
    sfx = "" if aid == "CAC40" else f"_{aid}"
    return ((DATA_DIR / f"last_forecast_run{sfx}.txt").read_text().strip(),
            (DATA_DIR / f"chosen_model{sfx}.txt").read_text().strip())


def policy_table(c, aid):
    """Decision backtest of one asset on its frozen test period (one row per policy), its run, model and thresholds."""
    fc_run, chosen = last_runs(aid)
    pos = float(ASSETS[aid].get("position_eur", PORTFOLIO_EUR))
    th = rule_thresholds(c, fc_run, chosen)
    df = c.query_df(SQL, parameters={"r": fc_run, "m": chosen, "a": aid, "pos": pos, "t100": th[0], "t50": th[1]})
    return df, fc_run, chosen, pos, th


def decision_facts(c, aid, rule_ratio_pct):
    """Numbers the product agent needs to judge the rule: backtest of each policy, premium, hedge budget."""
    df, _, _, pos, (t100, t50, how) = policy_table(c, aid)
    t = df.set_index("policy")
    prem = float(t.premium_rate.iloc[0])
    day_cost = prem * pos * rule_ratio_pct / 100
    facts = {
        "rule_thresholds_q05_pct": {"hedge_100": round(t100 * 100, 3), "hedge_50": round(t50 * 100, 3), "how": how},
        "test_total_cost_eur_by_policy": {p: round(float(v)) for p, v in t.total_cost_eur.items()},
        "test_days_insured_by_rule": int(t.loc["rule_q05", "days_insured"]),
        "rule_minus_no_hedge_eur": round(float(t.loc["rule_q05", "total_cost_eur"] - t.loc["no_hedge", "total_cost_eur"])),
        "test_days_insured_by_former_fixed_rule": int(t.loc["fixed_q05", "days_insured"]),
        "rule_equals_always_100": bool(abs(t.loc["rule_q05", "total_cost_eur"] - t.loc["always_100", "total_cost_eur"]) < 1),
        "premium_pct_of_insured_amount_per_day": round(prem * 100, 3),
        "premium_eur_tomorrow_at_rule_ratio": round(day_cost),
    }
    if aid in PORTFOLIO:
        facts["portfolio_hedge_budget_eur"] = round(HEDGE_BUDGET_EUR)
        facts["trading_days_of_budget_if_rule_ratio_every_day_on_this_line"] = (
            round(HEDGE_BUDGET_EUR / day_cost, 1) if day_cost else None)
    return facts


def main():
    c = ch()
    c.command("ALTER TABLE policy_results ADD COLUMN IF NOT EXISTS asset_id LowCardinality(String) DEFAULT ''")
    lines = ["# Backtest of the hedging decision (frozen test period)", "",
             "One-day insurance covering a share h of the loss; premium = average daily loss before the test × 1.2. "
             "Total cost = premiums + uncovered losses (lower = better).", ""]
    for aid in VIEWS:
        df, fc_run, chosen, pos, (t100, t50, how) = policy_table(c, aid)
        c.command("ALTER TABLE policy_results DELETE WHERE run_id = {r:String}", parameters={"r": fc_run},
                  settings={"mutations_sync": 2})          # wait, so old rows never show next to the new ones
        out = df.drop(columns="premium_rate").assign(run_id=fc_run, asset_id=aid)
        c.insert_df("policy_results", out[["run_id", "asset_id", "policy", "n_days", "days_insured", "premiums_eur",
                                           "uncovered_loss_eur", "total_cost_eur", "worst_day_eur"]])
        base = df.set_index("policy").loc["no_hedge"]
        rule = df.set_index("policy").loc["rule_q05"]
        fixed = df.set_index("policy").loc["fixed_q05"]
        always = df.set_index("policy").loc["always_100"]
        gain = round(base.total_cost_eur - rule.total_cost_eur)
        lines += [f"## {ASSETS[aid]['name']} · {pos:,.0f} € · model {chosen} · {int(base.n_days)} test days", "",
                  f"Rule thresholds: 100 % if q05 ≤ {t100 * 100:.2f} %, 50 % if q05 ≤ {t50 * 100:.2f} % ({how}).", "",
                  "| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |", "|---|---|---|---|---|---|"]
        for _, r in df.iterrows():
            lines.append(f"| {r.policy} | {int(r.days_insured)} | {r.premiums_eur:,.0f} € | {r.uncovered_loss_eur:,.0f} € | "
                         f"**{r.total_cost_eur:,.0f} €** | {r.worst_day_eur:,.0f} € |")
        verdict = (f"The rule **saves {gain:,.0f} €** compared with no hedge" if gain > 0
                   else f"The rule **costs {-gain:,.0f} € more** than no hedge" if gain < 0
                   else "The rule **never triggers**: same result as no hedge")
        fgain = round(base.total_cost_eur - fixed.total_cost_eur)
        lines += ["", f"{verdict} and moves the worst day from {base.worst_day_eur:,.0f} € to {rule.worst_day_eur:,.0f} €."]
        lines.append(f"Former fixed rule (-2.5 % / -2 %): {int(fixed.days_insured)} days insured, "
                     f"{'saves' if fgain >= 0 else 'costs'} {abs(fgain):,.0f} € {'versus' if fgain >= 0 else 'more than'} no hedge.")
        if int(rule.days_insured) and abs(rule.total_cost_eur - always.total_cost_eur) < 1:
            lines.append("The rule insured every test day: it is identical to always_100, so the forecast chose nothing.")
        if aid in PORTFOLIO and int(rule.days_insured):
            per_day = rule.premiums_eur / int(rule.days_insured)
            lines.append(f"Premiums of the rule: {per_day:,.0f} € per insured day, i.e. the 10 M€ hedge budget of the whole "
                         f"portfolio lasts {HEDGE_BUDGET_EUR / per_day:,.0f} trading days for this line alone.")
        lines.append("")
        print(f"{aid:10s} rule vs no hedge: {gain:+,.0f} €, days insured {int(rule.days_insured)}/{int(rule.n_days)} "
              f"(fixed rule: {fgain:+,.0f} €, {int(fixed.days_insured)} days), worst day {base.worst_day_eur:,.0f} -> {rule.worst_day_eur:,.0f} €")
    (REPORTS_DIR / "policy_backtest.md").write_text("\n".join(lines) + "\n")
    print(f"report: {REPORTS_DIR / 'policy_backtest.md'}")


if __name__ == "__main__":
    main()
