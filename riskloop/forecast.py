"""Step 2: rolling one-day-ahead forecasts for every day after the first CONTEXT days, computed in batch.

Models: hist_sim, ewma (references), timestral (prices only), timestral_news (prices + news covariates).
CAC 40: day i is forecast from returns and news rows [i-512, i-1] only (no look-ahead).
LVMH POC: days 1-50 are context only; day i (51..100) is forecast from all days 1..i-1 (expanding window).
The last TEST_DAYS forecasts form the final test (period='test'); the rest is development (period='dev').
Also writes the forecast for the next trading day (period='next') and the metrics per model and period.

  python forecast.py
"""
import os
import time

import numpy as np
import pandas as pd
from langfuse import get_client
from scipy.stats import chi2, norm

from common import (ASSET_ID, CFG, CONTEXT, DATA_DIR, MODELS, NEWS_FEATURES, QCOLS, QUANTILES, TEST_DAYS, chosen_model_path,
                    TIMESTRAL_CKPT, ch, lf_context, new_run_id, save_run)

LEVELS = np.array(list(QUANTILES.values()))


def load_inputs(c):
    px = c.query_df(f"SELECT date, ret FROM prices_daily FINAL WHERE asset_id = '{ASSET_ID}' ORDER BY date")
    px["date"] = pd.to_datetime(px["date"])
    nd = c.query_df("SELECT date, feature, value FROM news_daily FINAL WHERE source = {s:String}",
                    parameters={"s": CFG["news_source"]})
    nd["date"] = pd.to_datetime(nd["date"])
    cal = nd.pivot(index="date", columns="feature", values="value").sort_index()
    # each calendar day goes to the last trading day <= that day (weekend news -> Friday row)
    tdays = px["date"].values
    pos = np.searchsorted(tdays, cal.index.values, side="right") - 1
    cal = cal[pos >= 0]
    cal["tday"] = tdays[pos[pos >= 0]]
    agg = cal.drop(columns="tday").groupby(cal["tday"]).sum().reindex(px["date"])
    if CFG["news_source"] == "hackernews":
        feats = pd.DataFrame({
            "log_fin": np.log1p(agg["n_fin"]),
            "log_stress": np.log1p(agg["n_stress"]),
            "share_stress": agg["n_stress"] / agg["n_stories"],
            "log_stress_score": np.log1p(agg["stress_score"]),
        }, index=px["date"])
    else:   # French headlines with mistral-embed tone; a day without news has 0 articles and an unknown tone (NaN)
        n = agg["n_articles"].fillna(0)
        feats = pd.DataFrame({
            "log_n_articles": np.log1p(n),
            "tone_mean": (agg["tone_sum"] / n).where(n > 0),
            "share_negative": (agg["n_negative"] / n).where(n > 0),
        }, index=px["date"])
    print(f"news covariates: {feats.notna().all(axis=1).mean():.0%} of trading days complete")
    return px, feats[NEWS_FEATURES].to_numpy().T  # (C, T)


def hist_sim(r, idx, window=CFG["hist_window"]):
    """Empirical quantiles of the last `window` returns (all past returns if window is None)."""
    return np.array([np.quantile(r[max(0, i - window) if window else 0:i], LEVELS) for i in idx])


def ewma(r, idx, lam=0.94):
    var = np.empty(len(r) + 1)
    var[0] = np.var(r[:min(250, CONTEXT)])          # only data before the first forecast
    for t in range(1, len(r) + 1):
        var[t] = lam * var[t - 1] + (1 - lam) * r[t - 1] ** 2   # var[t] uses r up to t-1
    z = norm.ppf(LEVELS)
    return np.array([np.sqrt(var[i]) * z for i in idx])


_FC = None


def timestral(r, idx, cov=None, batch=64):
    global _FC
    from timestral import TimestralForecaster
    if _FC is None:
        try:   # use the local Hugging Face cache first: never re-download on venue Wi-Fi
            _FC = TimestralForecaster.from_pretrained(TIMESTRAL_CKPT, local_files_only=True)
        except Exception:
            print(f"{TIMESTRAL_CKPT} not in cache: downloading once (837 MB for 209M; set HF_HUB_DISABLE_XET=1 if it stalls)")
            os.environ.pop("HF_HUB_OFFLINE", None)
            _FC = TimestralForecaster.from_pretrained(TIMESTRAL_CKPT)
    rp = r * 100.0                                       # percent units, divided back below
    out = []
    for s in range(0, len(idx), batch):
        chunk = idx[s:s + batch]
        L = max(chunk) if CFG["expanding"] else CONTEXT   # expanding window: all history, left-padded with NaN
        pad = lambda a, i: np.concatenate([np.full(a.shape[:-1] + (L - min(i, L),), np.nan), a[..., max(0, i - L):i]], axis=-1)
        ctx = np.stack([pad(rp, i) for i in chunk])[:, None, :].astype(np.float32)
        kw = {}
        if cov is not None:
            kw["past_covariates"] = np.stack([pad(cov, i) for i in chunk]).astype(np.float32)
        f = _FC.forecast(ctx, prediction_length=1, **kw)
        q = f.quantiles
        q = q.detach().cpu().numpy() if hasattr(q, "detach") else np.asarray(q)
        levels = np.array([float(x) for x in f.quantile_levels])
        cols = [int(np.argmin(np.abs(levels - lv))) for lv in LEVELS]
        assert np.allclose(levels[cols], LEVELS), f"missing quantile levels: {levels}"
        out.append(q[:, 0, 0, cols] / 100.0)
    return np.vstack(out)


def kupiec_p(hits, p):
    T, x = len(hits), int(hits.sum())
    ph = x / T
    ll0 = (T - x) * np.log(1 - p) + (x * np.log(p) if x else 0)
    ll1 = ((T - x) * np.log(1 - ph) if x < T else 0) + (x * np.log(ph) if x else 0)
    return float(chi2.sf(-2 * (ll0 - ll1), 1))


def metrics(y, Q):
    pin = np.mean([np.mean(np.maximum(tau * (y - Q[:, k]), (tau - 1) * (y - Q[:, k])))
                   for k, tau in enumerate(LEVELS)])
    q05, q50, q95 = Q[:, 1], Q[:, 3], Q[:, 5]
    return {"n_days": len(y), "coverage_90": float(np.mean((y >= q05) & (y <= q95))),
            "exc_low_5": int(np.sum(y < q05)), "kupiec_p_5": kupiec_p((y < q05).astype(int), 0.05),
            "pinball_mean": float(pin), "mae_q50": float(np.mean(np.abs(y - q50))),
            "mae_zero": float(np.mean(np.abs(y)))}


def main():
    c = ch()
    lf = get_client()
    run_id = new_run_id()
    px, cov = load_inputs(c)
    r, dates = px["ret"].to_numpy(), px["date"]
    idx = list(range(CONTEXT, len(r)))
    period = np.where(np.arange(len(idx)) >= len(idx) - TEST_DAYS, "test", "dev")
    n_dev = int(np.sum(period == "dev"))
    print(f"{ASSET_ID}: {len(r)} trading days, first {CONTEXT} = context only; {len(idx)} forecasts "
          f"({dates[idx[0]].date()} -> {dates[idx[-1]].date()}): dev {n_dev}, test {len(idx) - n_dev} "
          f"(test from {dates[idx[n_dev]].date()})")
    y = r[idx]
    rows, summary = [], []
    size = TIMESTRAL_CKPT.split("-")[-1]
    with lf_context("forecast", run_id), \
            lf.start_as_current_observation(name="forecast_run", as_type="chain",
                                            input={"asset": ASSET_ID, "n_forecasts": len(idx), "context": CONTEXT}) as root:
        for m in MODELS:
            t0 = time.time()
            with lf.start_as_current_observation(name=f"forecast:{m}", as_type="tool"):
                if m == "hist_sim":
                    Q = hist_sim(r, idx)
                elif m == "ewma":
                    Q = ewma(r, idx)
                elif m == "timestral":
                    Q = timestral(r, idx)
                else:
                    Q = timestral(r, idx, cov=cov)
                lf.update_current_span(output={"seconds": round(time.time() - t0, 1)})
            Q = np.sort(Q, axis=1)          # guard against tiny quantile crossings
            print(f"  {m:15s} done in {time.time() - t0:5.1f}s")
            df = pd.DataFrame(Q, columns=QCOLS)
            df["model"], df["period"], df["actual"] = m, period, y
            df["origin_date"] = [dates[i - 1].date() for i in idx]
            df["target_date"] = [dates[i].date() for i in idx]
            df["model_size"] = size if m.startswith("timestral") else "-"
            df["config"] = (f"ctx{'>=' if CFG['expanding'] else ''}{CONTEXT}"
                            + (f"+news{len(NEWS_FEATURES)}" if m == "timestral_news" else ""))
            rows.append(df)
            for p in ("dev", "test"):
                mask = period == p
                if not mask.any():
                    continue
                summary.append({"model": m, "period": p, **metrics(y[mask], Q[mask])})
            # next trading day (forecast made now, nothing known about it)
            nxt = len(r)
            if m == "hist_sim":
                Qn = hist_sim(np.append(r, np.nan), [nxt])
            elif m == "ewma":
                Qn = ewma(r, [nxt])
            else:
                Qn = timestral(np.append(r, 0.0), [nxt], cov=np.concatenate([cov, cov[:, -1:]], axis=1)
                               if m == "timestral_news" else None)
            nd = pd.DataFrame(np.sort(Qn, axis=1), columns=QCOLS)
            nd["model"], nd["period"], nd["actual"] = m, "next", None
            nd["origin_date"] = [dates.iloc[-1].date()]
            nd["target_date"] = [(dates.iloc[-1] + pd.offsets.BDay(1)).date()]
            nd["model_size"] = df["model_size"].iloc[0]
            nd["config"] = df["config"].iloc[0]
            rows.append(nd)
        root.update(output={"run_id": run_id})
        trace_id = lf.get_current_trace_id()

    fc = pd.concat(rows, ignore_index=True)
    fc["run_id"], fc["asset_id"], fc["horizon"] = run_id, ASSET_ID, 1
    c.insert_df("forecasts", fc[["run_id", "asset_id", "model", "model_size", "config", "period", "origin_date",
                                  "target_date", "horizon"] + QCOLS + ["actual"]])
    sm = pd.DataFrame(summary)
    sm["run_id"], sm["asset_id"] = run_id, ASSET_ID
    c.insert_df("backtest_summary", sm[["run_id", "asset_id", "model", "period", "n_days", "coverage_90",
                                        "exc_low_5", "kupiec_p_5", "pinball_mean", "mae_q50", "mae_zero"]])
    dev = sm[sm.period == "dev"].sort_values("pinball_mean")
    chosen = dev.iloc[0]["model"] if len(dev) else CFG["default_model"]   # no development period: model fixed in advance
    chosen_model_path().write_text(chosen)
    save_run("forecast", run_id)
    test = sm[sm.period == "test"].set_index("model")
    for name, val in (("test_coverage_90_chosen", test.loc[chosen, "coverage_90"]),
                      ("test_pinball_chosen", test.loc[chosen, "pinball_mean"])):
        lf.create_score(name=name, value=float(val), trace_id=trace_id, comment=f"run {run_id}, model {chosen}")
    lf.flush()
    pd.set_option("display.width", 160)
    print(f"\nrun_id {run_id}")
    print(sm[["model", "period", "n_days", "coverage_90", "exc_low_5", "kupiec_p_5", "pinball_mean",
              "mae_q50", "mae_zero"]].round(5).to_string(index=False))
    print(f"\nmodel for the test: {chosen} " + ("(lowest pinball on dev)" if len(dev) else "(fixed in advance, no dev period)"))


if __name__ == "__main__":
    main()
