"""Backtest of the DECISION (hedging rule), on the frozen test period of every asset, computed in ClickHouse SQL.

Question: does insuring on the days the forecast says are risky beat not insuring, or insuring all the time?
Instrument (simple and stated): one-day insurance covering a fraction h of the position's loss that day.
Premium per insured euro = average daily loss before the test period x 1.2 (fair price + 20 % loading), so insuring
every day costs MORE than not insuring on average: the rule only wins if the forecast picks the right days.
Policies:
  sans_couverture   h = 0
  toujours_50       h = 0.5 every day
  regle_q05         h = 1 if q05 <= -2.5 %, 0.5 if q05 <= -2 %, else 0  (the product's rule, fixed before the test)
Results go to the ClickHouse table policy_results and to reports/policy_backtest.md.

  python policy_backtest.py
"""
import pandas as pd

from common import ASSETS, DATA_DIR, PORTFOLIO, PORTFOLIO_EUR, REPORTS_DIR, ch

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
  ARRAY JOIN [('sans_couverture', 0.), ('toujours_50', 0.5),
              ('regle_q05', multiIf(q05 <= -0.025, 1., q05 <= -0.02, 0.5, 0.))] AS ph
  WHERE run_id = {r:String} AND model = {m:String} AND period = 'test'
)
GROUP BY policy ORDER BY total_cost_eur
"""


def main():
    c = ch()
    c.command("ALTER TABLE policy_results ADD COLUMN IF NOT EXISTS asset_id LowCardinality(String) DEFAULT ''")
    lines = ["# Backtest de la décision de couverture (période de test gelée)", "",
             "Assurance d'un jour couvrant une part h de la perte ; prime = perte moyenne avant le test × 1,2. "
             "Coût total = primes + pertes non couvertes (plus bas = mieux).", ""]
    for aid in VIEWS:
        sfx = "" if aid == "CAC40" else f"_{aid}"
        fc_run = (DATA_DIR / f"last_forecast_run{sfx}.txt").read_text().strip()
        chosen = (DATA_DIR / f"chosen_model{sfx}.txt").read_text().strip()
        pos = float(ASSETS[aid].get("position_eur", PORTFOLIO_EUR))
        df = c.query_df(SQL, parameters={"r": fc_run, "m": chosen, "a": aid, "pos": pos})
        c.command("ALTER TABLE policy_results DELETE WHERE run_id = {r:String}", parameters={"r": fc_run})
        out = df.drop(columns="premium_rate").assign(run_id=fc_run, asset_id=aid)
        c.insert_df("policy_results", out[["run_id", "asset_id", "policy", "n_days", "days_insured", "premiums_eur",
                                           "uncovered_loss_eur", "total_cost_eur", "worst_day_eur"]])
        base = df.set_index("policy").loc["sans_couverture"]
        rule = df.set_index("policy").loc["regle_q05"]
        gain = base.total_cost_eur - rule.total_cost_eur
        lines += [f"## {ASSETS[aid]['name']} · {pos:,.0f} € · modèle {chosen} · {int(base.n_days)} jours de test".replace(",", " "), "",
                  "| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |", "|---|---|---|---|---|---|"]
        for _, r in df.iterrows():
            lines.append(f"| {r.policy} | {int(r.days_insured)} | {r.premiums_eur:,.0f} € | {r.uncovered_loss_eur:,.0f} € | "
                         f"**{r.total_cost_eur:,.0f} €** | {r.worst_day_eur:,.0f} € |".replace(",", " "))
        verdict = (f"La règle **économise {gain:,.0f} €** par rapport à « sans couverture »" if gain > 0
                   else f"La règle **coûte {-gain:,.0f} € de plus** que « sans couverture »").replace(",", " ")
        lines += ["", f"{verdict} et change le pire jour de {base.worst_day_eur:,.0f} € à {rule.worst_day_eur:,.0f} €.".replace(",", " "), ""]
        print(f"{aid:10s} règle vs sans couverture : {gain:+,.0f} €, jours assurés {int(rule.days_insured)}/{int(rule.n_days)}, "
              f"pire jour {base.worst_day_eur:,.0f} -> {rule.worst_day_eur:,.0f} €")
    (REPORTS_DIR / "policy_backtest.md").write_text("\n".join(lines) + "\n")
    print(f"rapport : {REPORTS_DIR / 'policy_backtest.md'}")


if __name__ == "__main__":
    main()
