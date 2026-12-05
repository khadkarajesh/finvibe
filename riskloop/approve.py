"""Human gate: approve or reject a recommendation. Nothing is ever executed, it only records the decision.

  python approve.py --rec <rec_id> --by "Prénom" --decision approve|reject
"""
import argparse

from common import ch

p = argparse.ArgumentParser()
p.add_argument("--rec", required=True)
p.add_argument("--by", required=True)
p.add_argument("--decision", choices=["approve", "reject"], required=True)
a = p.parse_args()
c = ch()
rows = c.query("SELECT run_id, target_date, model_used, q05, q50, q95, hedge_ratio_pct, rule_ratio_pct, message "
               "FROM recommendations FINAL WHERE rec_id = {r:String}", parameters={"r": a.rec}).result_rows
if not rows:
    raise SystemExit("recommandation inconnue")
status = "APPROVED" if a.decision == "approve" else "REJECTED"
c.insert("recommendations", [[a.rec, *rows[0], status, a.by]],
         column_names=["rec_id", "run_id", "target_date", "model_used", "q05", "q50", "q95", "hedge_ratio_pct",
                       "rule_ratio_pct", "message", "status", "decided_by"])
print(f"{a.rec} -> {status} par {a.by} (aucune transaction : décision enregistrée seulement)")
