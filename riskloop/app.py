"""RiskLoop, interface produit (Streamlit). Lit ClickHouse ; n'écrit que la décision humaine (approve.record_decision).

  cd riskloop && ../.venv/bin/streamlit run app.py

Blocs : 1) demain : prévision, couverture proposée, porte humaine ; 2) Timestral contre Timestral + News, côte à côte ;
3) où les news aident (erreur cumulée) ; 4) tableau des scores avec les références ; 5) journal des agents et Langfuse.
"""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from approve import record_decision
from common import ASSETS, DATA_DIR, PORTFOLIO_EUR, QUANTILES, ch

# reference categorical palette (fixed order) + reserved status red for misses
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
RED, INK2 = "#dc3c3d", "#666666"
COLOR = {"timestral": BLUE, "timestral_news": ORANGE, "hist_sim": AQUA, "ewma": YELLOW}
NAME = {"timestral": "Timestral (prix seuls)", "timestral_news": "Timestral + News",
        "hist_sim": "Historique (référence)", "ewma": "EWMA (référence)"}
LEVELS = np.array(list(QUANTILES.values()))
QCOLS = list(QUANTILES)
IN, OUT = "réel dans la fourchette", "réel hors fourchette"

st.set_page_config(page_title="RiskLoop", page_icon="📉", layout="wide")


def pct(x, d=2):
    return f"{x * 100:+.{d}f} %".replace(".", ",")


def eur(x):
    return f"{x * PORTFOLIO_EUR:+,.0f} €".replace(",", " ")


@st.cache_data(ttl=30)
def load(fc_run, loop_run):
    c = ch()
    fc = c.query_df(f"SELECT model, period, target_date, {', '.join(QCOLS)}, actual FROM forecasts "
                    "WHERE run_id = {r:String} ORDER BY model, target_date", parameters={"r": fc_run})
    summ = c.query_df("SELECT model, period, n_days, coverage_90, exc_low_5, kupiec_p_5, pinball_mean, mae_q50, mae_zero "
                      "FROM backtest_summary WHERE run_id = {r:String}", parameters={"r": fc_run})
    rec = c.query_df("SELECT rec_id, target_date, model_used, q05, q50, q95, hedge_ratio_pct, rule_ratio_pct, message, "
                     "status, decided_by, trace_id, session_id FROM recommendations FINAL WHERE run_id = {l:String} "
                     "ORDER BY made_at DESC LIMIT 1", parameters={"l": loop_run})
    steps = c.query_df("SELECT target_date, period, model_used, actual, q05, q95, label, confidence, evidence, suggestion "
                       "FROM loop_steps WHERE run_id = {l:String} AND agent_called = 1 ORDER BY target_date",
                       parameters={"l": loop_run})
    cost = c.query_df("SELECT agent, count() AS calls, sum(input_tokens) AS tokens_in, sum(output_tokens) AS tokens_out "
                      "FROM agent_outputs WHERE run_id = {l:String} GROUP BY agent ORDER BY agent", parameters={"l": loop_run})
    fc["target_date"] = pd.to_datetime(fc["target_date"])
    return fc, summ, rec, steps, cost


def trace_url(trace_id):
    if not trace_id:
        return None
    try:
        from langfuse import get_client
        return get_client().get_trace_url(trace_id=trace_id)
    except Exception:       # Langfuse keys missing: the page still works, without the link
        return None


def band_chart(d, model, ydom):
    d = d.assign(q05p=d.q05 * 100, q50p=d.q50 * 100, q95p=d.q95 * 100, reel=d.actual * 100,
                 statut=np.where((d.actual < d.q05) | (d.actual > d.q95), OUT, IN))
    base = alt.Chart(d).encode(x=alt.X("target_date:T", title=None, axis=alt.Axis(grid=False, format="%d/%m")))
    y = alt.Y("q05p:Q", title="rendement du jour (%)", scale=alt.Scale(domain=ydom),
              axis=alt.Axis(gridColor="#eeeeee", gridDash=[2, 2]))
    band = base.mark_area(opacity=0.22, color=COLOR[model]).encode(y=y, y2="q95p:Q")
    med = base.mark_line(color=COLOR[model], strokeWidth=2).encode(y="q50p:Q")
    tip = [alt.Tooltip("target_date:T", title="jour", format="%d/%m/%Y"),
           alt.Tooltip("reel:Q", title="réel (%)", format="+.2f"),
           alt.Tooltip("q05p:Q", title="q05 (%)", format="+.2f"),
           alt.Tooltip("q50p:Q", title="médiane (%)", format="+.2f"),
           alt.Tooltip("q95p:Q", title="q95 (%)", format="+.2f")]
    pts = base.mark_point(filled=True, size=60, stroke="white", strokeWidth=1).encode(
        y="reel:Q",
        color=alt.Color("statut:N", scale=alt.Scale(domain=[IN, OUT], range=[INK2, RED]),
                        legend=alt.Legend(title=None, orient="top")),
        shape=alt.Shape("statut:N", scale=alt.Scale(domain=[IN, OUT], range=["circle", "diamond"])),
        tooltip=tip)
    return (band + med + pts).properties(height=330).interactive(bind_y=False)


# ------------------------------------------------------------------ sidebar
st.sidebar.title("RiskLoop")
asset = st.sidebar.radio("Actif", ["LVMH", "CAC40"], format_func=lambda a: ASSETS[a]["name"])
cfg = ASSETS[asset]
suffix = "" if asset == "CAC40" else f"_{asset}"
try:
    fc_run = (DATA_DIR / f"last_forecast_run{suffix}.txt").read_text().strip()
    loop_run = (DATA_DIR / f"last_loop_run{suffix}.txt").read_text().strip()
    chosen = (DATA_DIR / f"chosen_model{suffix}.txt").read_text().strip()
except FileNotFoundError:
    st.error(f"Pas encore de run pour {cfg['name']} : lancer ingest.py, forecast.py et loop.py avec RISKLOOP_ASSET={asset}.")
    st.stop()
fc, summ, rec, steps, cost = load(fc_run, loop_run)
st.sidebar.markdown(f"**News** : {cfg['news_label']}  \n**Prévisions** : run `{fc_run}`  \n**Boucle** : run `{loop_run}`  \n"
                    f"**Modèle du produit** : {NAME.get(chosen, chosen)}")
st.sidebar.caption("Simulation d'aide à la décision, pas un conseil en investissement. Aucune transaction n'est exécutée.")

st.title(f"RiskLoop · {cfg['name']}")
st.caption("Fourchette de rendement du prochain jour de bourse, par Timestral-209M, avec et sans news, "
           "vérifiée jour par jour et expliquée par des agents Mistral.")

# ------------------------------------------------------------------ 1. tomorrow + human gate
st.subheader("1. Demain")
if rec.empty:
    st.info("Aucune recommandation pour ce run de boucle.")
else:
    r = rec.iloc[0]
    st.markdown(f"Prévision pour le **{pd.Timestamp(r.target_date):%d/%m/%Y}**, modèle **{NAME.get(r.model_used, r.model_used)}**, "
                f"pour {cfg['investor']}.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pire cas (5 %)", pct(r.q05), eur(r.q05), delta_color="off", delta_arrow="off",
              help="5 % de chances de faire pire, selon le modèle")
    c2.metric("Médiane", pct(r.q50), eur(r.q50), delta_color="off", delta_arrow="off")
    c3.metric("Meilleur cas (95 %)", pct(r.q95), eur(r.q95), delta_color="off", delta_arrow="off",
              help="5 % de chances de faire mieux, selon le modèle")
    c4.metric("Couverture proposée", f"{int(r.hedge_ratio_pct)} %", f"règle : {int(r.rule_ratio_pct)} %",
              delta_color="off", delta_arrow="off", help="100 % si q05 ≤ −2,5 %, 50 % si q05 ≤ −2 %, sinon 0 %")
    with st.expander("Message de l'agent produit (Mistral Large 4)", expanded=False):
        st.write(r.message)

    st.markdown("**Porte humaine** : la machine propose, un humain décide.")
    if r.status == "PENDING_APPROVAL":
        g1, g2, g3, g4 = st.columns([2, 3, 1.3, 1.3])
        who = g1.text_input("Votre prénom", key=f"who_{r.rec_id}")
        why = g2.text_input("Commentaire (facultatif)", key=f"why_{r.rec_id}")
        for col, label, decision in ((g3, "✅ Valider", "approve"), (g4, "❌ Refuser", "reject")):
            col.write("")
            if col.button(label, key=f"{decision}_{r.rec_id}", use_container_width=True, disabled=not who.strip()):
                status, url = record_decision(r.rec_id, who.strip(), decision, why)
                st.session_state["decision_msg"] = (status, who.strip(), url)
                load.clear()
                st.rerun()
        if not who.strip():
            st.caption("Saisissez votre prénom pour activer les boutons.")
    else:
        icon = "✅" if r.status == "APPROVED" else "❌"
        st.markdown(f"{icon} **{'Validée' if r.status == 'APPROVED' else 'Refusée'}** par {r.decided_by} "
                    f"(recommandation `{r.rec_id}`). Aucune transaction : la décision est seulement enregistrée.")
    if "decision_msg" in st.session_state:
        status, who, url = st.session_state.pop("decision_msg")
        st.success(f"Décision {status} enregistrée par {who} dans ClickHouse"
                   + (f" et envoyée à Langfuse ([trace]({url}))." if url else "."))

# ------------------------------------------------------------------ 2. side-by-side comparison
st.subheader("2. Timestral ou Timestral + News : qui voit le mieux le risque ?")
periods = [p for p in ("test", "dev") if p in set(fc.period)]
period_names = {"test": "test final (jamais vu)", "dev": "développement"}
period = st.radio("Période", periods, format_func=period_names.get, horizontal=True) if len(periods) > 1 else periods[0]
if len(periods) == 1:
    st.caption(f"Période : {period_names[period]}, {int((fc[(fc.model == 'timestral') & (fc.period == period)]).shape[0])} jours.")
view = fc[fc.period == period]
ts = view[view.model.isin(["timestral", "timestral_news"])]
lo = float(np.nanmin(np.r_[ts.q05.values, ts.actual.values])) * 100
hi = float(np.nanmax(np.r_[ts.q95.values, ts.actual.values])) * 100
ydom = [np.floor(lo) - 0.5, np.ceil(hi) + 0.5]
s_period = summ[summ.period == period].set_index("model")
left, right = st.columns(2)
for col, m in ((left, "timestral"), (right, "timestral_news")):
    d = view[view.model == m]
    n_out = int(((d.actual < d.q05) | (d.actual > d.q95)).sum())
    col.markdown(f"**<span style='color:{COLOR[m]}'>■</span> {NAME[m]}**", unsafe_allow_html=True)
    col.altair_chart(band_chart(d, m, ydom), use_container_width=True)
    if m in s_period.index:
        s = s_period.loc[m]
        col.caption(f"Réel dans la fourchette 5–95 % : **{s.coverage_90:.0%}** des jours (cible 90 %) · "
                    f"{n_out} ratés · perte pinball {s.pinball_mean * 1e4:.2f} pb")

# ------------------------------------------------------------------ 3. where news helps
st.subheader("3. Les news aident-elles ?")


def daily_pinball(d):
    y = d.actual.to_numpy()[:, None]
    q = d[QCOLS].to_numpy()
    return np.mean(np.maximum(LEVELS * (y - q), (LEVELS - 1) * (y - q)), axis=1)


a = view[view.model == "timestral"].set_index("target_date")
b = view[view.model == "timestral_news"].set_index("target_date").reindex(a.index)
gain = (daily_pinball(a) - daily_pinball(b)) * 1e4          # > 0: news reduced the error that day (basis points)
cum = pd.DataFrame({"jour": a.index, "gain": np.cumsum(gain)})
t_stat = gain.mean() / (gain.std(ddof=1) / np.sqrt(len(gain))) if len(gain) > 2 and gain.std() > 0 else 0.0
total = float(cum.gain.iloc[-1])
if abs(t_stat) < 2:
    verdict = f"**Égalité** : l'écart cumulé ({total:+.1f} pb) est dans le bruit (t = {t_stat:.1f}, il faudrait |t| ≥ 2)."
elif total > 0:
    verdict = f"**Les news aident** : elles réduisent l'erreur cumulée de {total:.1f} pb (t = {t_stat:.1f})."
else:
    verdict = f"**Les news dégradent** la prévision : erreur cumulée plus forte de {-total:.1f} pb (t = {t_stat:.1f})."
g1, g2 = st.columns([3, 2])
line = alt.Chart(cum).mark_line(color=ORANGE, strokeWidth=2).encode(
    x=alt.X("jour:T", title=None, axis=alt.Axis(grid=False, format="%d/%m")),
    y=alt.Y("gain:Q", title="gain cumulé des news (pb de pinball)", axis=alt.Axis(gridColor="#eeeeee", gridDash=[2, 2])),
    tooltip=[alt.Tooltip("jour:T", format="%d/%m/%Y"), alt.Tooltip("gain:Q", title="gain cumulé (pb)", format="+.2f")])
zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color=INK2, strokeDash=[4, 3]).encode(y="y:Q")
g1.altair_chart((zero + line).properties(height=260).interactive(bind_y=False), use_container_width=True)
g2.markdown(verdict)
g2.caption("Au-dessus de zéro, Timestral + News fait une erreur plus petite que Timestral seul ; en dessous, plus grande. "
           "Erreur = perte pinball moyenne sur 7 quantiles, en points de base (pb).")

# ------------------------------------------------------------------ 4. scoreboard
st.subheader("4. Tableau des scores")
order = ["timestral_news", "timestral", "hist_sim", "ewma"]
tab = s_period.reindex([m for m in order if m in s_period.index]).reset_index()
tab = pd.DataFrame({
    "Modèle": [NAME[m] + (" ← produit" if m == chosen else "") for m in tab.model],
    "Jours": tab.n_days.astype(int),
    "Couverture 90 % (cible 0,90)": tab.coverage_90.round(2),
    "Jours sous q05": tab.exc_low_5.astype(int),
    "Kupiec p": tab.kupiec_p_5.round(3),
    "Calibration": np.where(tab.kupiec_p_5 > 0.05, "✓ correcte", "✗ rejetée"),
    "Pinball (pb, plus bas = mieux)": (tab.pinball_mean * 1e4).round(2),
    "Erreur de la médiane (%)": (tab.mae_q50 * 100).round(3),
})
st.dataframe(tab, hide_index=True, use_container_width=True)
st.caption("Kupiec p > 0,05 : le nombre de jours sous q05 est compatible avec 5 %. Historique et EWMA sont les modèles simples à battre.")

# ------------------------------------------------------------------ 5. agents
st.subheader("5. Journal des agents")
if steps.empty:
    st.info("Aucune enquête d'agent dans ce run.")
else:
    j = pd.DataFrame({
        "Jour": pd.to_datetime(steps.target_date).dt.strftime("%d/%m/%Y"),
        "Période": steps.period,
        "Réel": [pct(x) for x in steps.actual],
        "Fourchette 5–95 %": [f"{pct(lo_)} ; {pct(hi_)}" for lo_, hi_ in zip(steps.q05, steps.q95)],
        "Diagnostic": steps.label,
        "Suggestion": steps.suggestion,
        "Raison (agent erreurs)": steps.evidence,
    })
    st.dataframe(j, hide_index=True, use_container_width=True,
                 column_config={"Raison (agent erreurs)": st.column_config.TextColumn(width="large")})
    st.caption("NEWS_SHOCK : les titres du jour expliquent le mouvement · MODEL_MISS : aucune news, fourchette trop étroite. "
               "Diagnostics à confronter aux étiquettes humaines (eval.py).")
k1, k2, k3 = st.columns(3)
k1.metric("Appels Mistral (boucle + décision)", int(cost.calls.sum()) if not cost.empty else 0)
k2.metric("Tokens", f"{int(cost.tokens_in.sum() + cost.tokens_out.sum()):,}".replace(",", " ") if not cost.empty else "0")
url = trace_url(rec.iloc[0].trace_id) if not rec.empty else None
sess = rec.iloc[0].session_id if not rec.empty else ""
k3.markdown(f"**Langfuse**  \n" + (f"[trace de la décision]({url})" if url else "trace non liée (run antérieur)")
            + (f"  \nsession `{sess}`" if sess else ""))
