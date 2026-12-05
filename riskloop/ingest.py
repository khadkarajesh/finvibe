"""Step 1: create tables, load CAC 40 daily prices (Yahoo Finance) and Hacker News daily features into ClickHouse.

  python ingest.py
"""
import warnings

import numpy as np
import pandas as pd

from common import ASSET_ID, DATA_DIR, PRICE_START, ROOT, YAHOO_SYMBOL, ch, playground

warnings.filterwarnings("ignore")

FIN = (r"\\b(stocks?|stock market|markets?|recession|inflation|fed|interest rates?|banks?|banking|layoffs?|"
       r"tariffs?|crash|bubble|ipo|nasdaq|s&p|dow jones|euro|ecb|bitcoin|crypto|economy|economic|selloff|"
       r"sell-off|bonds?|treasury|dollar|oil price|gdp|unemployment)\\b")
STRESS = (r"\\b(crash|crashes|recession|layoffs?|laid off|bankrupt|bankruptcy|collapse|collapses|selloff|"
          r"sell-off|bubble|crisis|tariffs?|default|downturn|panic|plunge|plunges|slump|fraud|war)\\b")


def init_db(c):
    sql = (ROOT / "schema.sql").read_text()
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        c.command(stmt)


def load_prices(c):
    import yfinance as yf
    df = yf.download(YAHOO_SYMBOL, start=PRICE_START, interval="1d", auto_adjust=True, progress=False)
    close = df["Close"]
    if isinstance(close, pd.DataFrame):
        close = close.iloc[:, 0]
    px = close.dropna().reset_index()
    px.columns = ["date", "close"]
    px["date"] = pd.to_datetime(px["date"]).dt.tz_localize(None).dt.normalize()
    px = px.drop_duplicates("date").sort_values("date")
    px["ret"] = px["close"].pct_change()
    px = px.dropna().reset_index(drop=True)
    px["asset_id"], px["source"] = ASSET_ID, "yahoo"
    px.to_csv(DATA_DIR / "prices.csv", index=False)
    out = px[["asset_id", "date", "close", "ret", "source"]].copy()
    out["date"] = out["date"].dt.date
    c.insert_df("prices_daily", out)
    big = px[px.ret.abs() > 0.05]
    print(f"prices: {len(px)} rows {px.date.min().date()} -> {px.date.max().date()}, "
          f"std {px.ret.std():.4f}, |ret|>5%: {len(big)} day(s) {list(big.date.dt.date.astype(str))}")
    return px


def load_news(c):
    pg = playground()
    q = f"""
    WITH lower(title) AS t, match(t, '{FIN}') AS is_fin, match(t, '{STRESS}') AS is_stress
    SELECT toDate(time) AS d, count() AS n_stories, countIf(is_fin) AS n_fin,
           countIf(is_stress) AS n_stress, sumIf(score, is_stress) AS stress_score
    FROM hackernews.hackernews
    WHERE type = 'story' AND time >= '2022-05-01' AND title != '' AND deleted = 0 AND dead = 0
    GROUP BY d ORDER BY d"""
    daily = pg.query_df(q)
    daily["d"] = pd.to_datetime(daily["d"])
    daily.to_csv(DATA_DIR / "news_daily_hn.csv", index=False)
    long = daily.melt(id_vars="d", var_name="feature", value_name="value")
    long = long.rename(columns={"d": "date"})
    long["date"] = long["date"].dt.date
    long["value"] = long["value"].astype(float)
    long["source"] = "hackernews"
    c.insert_df("news_daily", long[["date", "source", "feature", "value"]])
    print(f"news_daily: {len(daily)} days {daily.d.min().date()} -> {daily.d.max().date()}, "
          f"stories/day {daily.n_stories.mean():.0f}, fin/day {daily.n_fin.mean():.1f}, stress/day {daily.n_stress.mean():.1f}")

    q2 = f"""
    SELECT time AS seen, title, url, toUInt32(greatest(score, 0)) AS score, toUInt8(is_stress) AS is_stress FROM (
      SELECT time, title, url, score, match(lower(title), '{STRESS}') AS is_stress,
             row_number() OVER (PARTITION BY toDate(time) ORDER BY score DESC) AS rk
      FROM hackernews.hackernews
      WHERE type = 'story' AND time >= '2022-05-01' AND deleted = 0 AND dead = 0
        AND match(lower(title), '{FIN}')
    ) WHERE rk <= 5"""
    arts = pg.query_df(q2)
    arts["source"] = "hackernews"
    arts["url"] = arts["url"].fillna("")
    c.insert_df("news_articles", arts[["seen", "source", "title", "url", "score", "is_stress"]])
    print(f"news_articles: {len(arts)} finance-related titles (top 5 per day by score)")


if __name__ == "__main__":
    c = ch()
    init_db(c)
    print("tables:", sorted(r[0] for r in c.query("SHOW TABLES").result_rows))
    load_prices(c)
    load_news(c)
