"""Human gate: approve or reject a recommendation. Nothing is ever executed, it only records the decision.

The decision is stored in ClickHouse (new row, ReplacingMergeTree keeps the latest) and sent to Langfuse as the
score 'human_decision' (1 = approved, 0 = rejected) on the recommendation's decision trace, in the same session.
Used by the command line below and by the buttons of app.py.

  python approve.py --rec <rec_id> --by "FirstName" --decision approve|reject [--comment "why"]
"""
import argparse

from common import ch

COLS = ["asset_id", "run_id", "target_date", "model_used", "q05", "q50", "q95", "hedge_ratio_pct", "rule_ratio_pct", "message",
        "trace_id", "session_id"]


def record_decision(rec, by, decision, comment=""):
    """Returns (status, Langfuse trace URL or None)."""
    if decision not in ("approve", "reject"):
        raise ValueError("decision must be approve or reject")
    if not str(by).strip():
        raise ValueError("the name of the person who decides is required")
    c = ch()
    rows = c.query(f"SELECT {', '.join(COLS)} FROM recommendations FINAL WHERE rec_id = {{r:String}}",
                   parameters={"r": rec}).result_rows
    if not rows:
        raise ValueError("recommandation inconnue")
    row = dict(zip(COLS, rows[0]))
    status = "APPROVED" if decision == "approve" else "REJECTED"
    c.insert("recommendations", [[rec, *row.values(), status, by]], column_names=["rec_id", *COLS, "status", "decided_by"])
    url = None
    if row["trace_id"]:
        from langfuse import get_client
        lf = get_client()
        lf.create_score(name="human_decision", value=1.0 if status == "APPROVED" else 0.0, trace_id=row["trace_id"],
                        comment=f"{status} par {by}" + (f" : {comment}" if comment else ""))
        lf.flush()
        url = lf.get_trace_url(trace_id=row["trace_id"])
    return status, url


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rec", required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--decision", choices=["approve", "reject"], required=True)
    p.add_argument("--comment", default="")
    a = p.parse_args()
    try:
        status, url = record_decision(a.rec, a.by, a.decision, a.comment)
    except ValueError as e:
        raise SystemExit(str(e))
    print(f"{a.rec} -> {status} by {a.by} (no transaction: decision recorded only)")
    print(f"Langfuse: human_decision score added to {url}" if url
          else "Langfuse: recommendation older than the trace link, no score sent")
