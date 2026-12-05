"""Human gate: approve or reject a recommendation. Nothing is ever executed, it only records the decision.

The decision is stored in ClickHouse (new row, ReplacingMergeTree keeps the latest) and sent to Langfuse as the
score 'human_decision' (1 = approved, 0 = rejected) on the recommendation's decision trace, in the same session.

  python approve.py --rec <rec_id> --by "Prénom" --decision approve|reject [--comment "pourquoi"]
"""
import argparse

from langfuse import get_client

from common import ch

p = argparse.ArgumentParser()
p.add_argument("--rec", required=True)
p.add_argument("--by", required=True)
p.add_argument("--decision", choices=["approve", "reject"], required=True)
p.add_argument("--comment", default="")
a = p.parse_args()
c = ch()
cols = ["run_id", "target_date", "model_used", "q05", "q50", "q95", "hedge_ratio_pct", "rule_ratio_pct", "message",
        "trace_id", "session_id"]
rows = c.query(f"SELECT {', '.join(cols)} FROM recommendations FINAL WHERE rec_id = {{r:String}}",
               parameters={"r": a.rec}).result_rows
if not rows:
    raise SystemExit("recommandation inconnue")
row = dict(zip(cols, rows[0]))
status = "APPROVED" if a.decision == "approve" else "REJECTED"
c.insert("recommendations", [[a.rec, *row.values(), status, a.by]], column_names=["rec_id", *cols, "status", "decided_by"])
print(f"{a.rec} -> {status} par {a.by} (aucune transaction : décision enregistrée seulement)")
if row["trace_id"]:
    lf = get_client()
    lf.create_score(name="human_decision", value=1.0 if status == "APPROVED" else 0.0, trace_id=row["trace_id"],
                    comment=f"{status} par {a.by}" + (f" : {a.comment}" if a.comment else ""))
    lf.flush()
    print(f"Langfuse : score human_decision ajouté à {lf.get_trace_url(trace_id=row['trace_id'])}")
else:
    print("Langfuse : recommandation antérieure au lien avec les traces, pas de score envoyé")
