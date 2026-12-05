"""RiskLoop demo UI: reads the latest run from ClickHouse and lets a human approve or reject the recommendation.

  cd riskloop && RISKLOOP_ASSET=LVMH ../.venv/bin/streamlit run app_minimal.py

Read-only, except the Approve / Reject buttons, which call approve.py (same ClickHouse row + Langfuse score).
"""
import os
import subprocess
import sys

import altair as alt
import pandas as pd
import streamlit as st

from common import ASSET_ID, CFG, PORTFOLIO_EUR, ROOT, ch, chosen_model_path, last_run

st.set_page_config(page_title=f"RiskLoop · {ASSET_ID}", layout="wide")


@st.cache_resource
def client():
    return ch()


def q(sql, **params):
    return client().query_df(sql, parameters=params)


try:
    fc_run, loop_run = last_run("forecast"), last_run("loop")
except FileNotFoundError:
    st.error("No run found yet: run ingest.py, forecast.py and loop.py first.")
    st.stop()
chosen = chosen_model_path().read_text().strip() if chosen_model_path().exists() else "timestral_news"

st.title(f"RiskLoop · {CFG['name']}")
st.caption(f"Next-day risk range, explained misses and a human decision. Forecast run {fc_run}, loop run {loop_run}, "
           f"model {chosen}, ClickHouse {os.getenv('CH_MODE', 'local')}. Simulation only, not investment advice.")

# 1. Recommendation + human gate ------------------------------------------------------------------------------
rec = q("SELECT * FROM recommendations FINAL WHERE run_id = {r:String} ORDER BY made_at DESC LIMIT 1", r=loop_run)
if rec.empty:
    st.warning("No recommendation for this loop run yet.")
else:
    r = rec.iloc[0]
    eur = lambda x: f"{x * PORTFOLIO_EUR:+,.0f} €".replace(",", " ")
    st.subheader(f"Forecast for {pd.Timestamp(r.target_date):%A %d %B %Y}")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Worst case (q05)", f"{r.q05:+.2%}", eur(r.q05), delta_color="off")
    c2.metric("Median (q50)", f"{r.q50:+.2%}", eur(r.q50), delta_color="off")
    c3.metric("Best case (q95)", f"{r.q95:+.2%}", eur(r.q95), delta_color="off")
    c4.metric("Proposed hedge", f"{r.hedge_ratio_pct} %", f"rule {r.rule_ratio_pct} %", delta_color="off")
    c5.metric("Status", r.status, r.decided_by if pd.notna(r.decided_by) else "", delta_color="off")
    left, right = st.columns([2, 1])
    with left:
        st.markdown("**Product agent (Mistral Large)**")
        st.info(r.message)
    with right:
        st.markdown(f"**Human decision** · recommendation `{r.rec_id}`")
        who = st.text_input("Your name", key="who")
        comment = st.text_input("Comment (optional)", key="comment")
        b1, b2 = st.columns(2)
        decision = "approve" if b1.button("Approve", type="primary", use_container_width=True) else \
                   "reject" if b2.button("Reject", use_container_width=True) else None
        if decision:
            if not who.strip():
                st.error("Enter your name first.")
            else:
                out = subprocess.run([sys.executable, "approve.py", "--rec", r.rec_id, "--by", who.strip(),
                                      "--decision", decision, "--comment", comment], cwd=ROOT,
                                     capture_output=True, text=True)
                (st.success if out.returncode == 0 else st.error)(out.stdout + out.stderr)
                if out.returncode == 0:
                    st.rerun()
        st.caption("Records the decision only (ClickHouse + Langfuse score). Nothing is ever traded.")

# 2. Backtest: range vs actual ---------------------------------------------------------------------------------
st.subheader("Track record: forecast range vs actual return")
fc = q("SELECT target_date, q05*100 AS q05, q50*100 AS q50, q95*100 AS q95, actual*100 AS actual FROM forecasts "
       "WHERE run_id = {r:String} AND model = {m:String} AND asset_id = {a:String} AND actual IS NOT NULL "
       "ORDER BY target_date", r=fc_run, m=chosen, a=ASSET_ID)
steps = q("SELECT target_date, actual*100 AS actual, q05*100 AS q05, q95*100 AS q95, label, confidence, suggestion, "
          "evidence FROM loop_steps WHERE run_id = {r:String} AND agent_called = 1 ORDER BY target_date", r=loop_run)
if not fc.empty:
    fc["miss"] = (fc.actual < fc.q05) | (fc.actual > fc.q95)
    x = alt.X("target_date:T", title=None)
    band = alt.Chart(fc).mark_area(opacity=0.25).encode(x, alt.Y("q05:Q", title="Daily return (%)"), y2="q95:Q")
    line = alt.Chart(fc).mark_line(color="#111").encode(x, y="actual:Q")
    pts = alt.Chart(fc[fc.miss]).mark_circle(size=90, color="#e6261f").encode(
        x, y="actual:Q", tooltip=["target_date:T", alt.Tooltip("actual:Q", format="+.2f")])
    st.altair_chart((band + line + pts).properties(height=320), use_container_width=True)
    k1, k2, k3 = st.columns(3)
    k1.metric("Days forecast", len(fc))
    k2.metric("Outside the 90 % range", int(fc.miss.sum()))
    k3.metric("Coverage", f"{1 - fc.miss.mean():.0%}", "target 90 %", delta_color="off")

summary = q("SELECT model, period, n_days, coverage_90, exc_low_5, kupiec_p_5, pinball_mean FROM backtest_summary "
            "WHERE run_id = {r:String} ORDER BY period, model", r=fc_run)
if not summary.empty:
    st.markdown("**Model comparison**")
    st.dataframe(summary, hide_index=True, use_container_width=True)

# 3. Error agent ------------------------------------------------------------------------------------------------
st.subheader("Why it missed: error agent (Mistral Large + Small)")
if steps.empty:
    st.caption("No investigated days in this loop run.")
for s in steps.itertuples():
    icon = "📰" if s.label == "NEWS_SHOCK" else "⚠️"
    with st.expander(f"{icon} {pd.Timestamp(s.target_date):%d %b %Y} · {s.actual:+.2f}% · {s.label} · {s.suggestion}"):
        st.write(s.evidence)
        st.caption(f"Range {s.q05:+.2f}% to {s.q95:+.2f}% · confidence {s.confidence}")
