"""Step 1: create tables, load daily prices (Yahoo Finance) and news features into ClickHouse.

  python ingest.py                         # CAC 40 + Hacker News
  RISKLOOP_ASSET=LVMH python ingest.py     # LVMH, last 100 trading days + French Google News + mistral-embed tone
"""
import time
import warnings
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime

import numpy as np
import pandas as pd
import requests

from common import (ASSET_ID, CFG, DATA_DIR, MISTRAL_EMBED, PRICE_START, ROOT, SUFFIX, YAHOO_SYMBOL, ch,
                    mistral_cost_usd, playground)

warnings.filterwarnings("ignore")

FIN = (r"\\b(stocks?|stock market|markets?|recession|inflation|fed|interest rates?|banks?|banking|layoffs?|"
       r"tariffs?|crash|bubble|ipo|nasdaq|s&p|dow jones|euro|ecb|bitcoin|crypto|economy|economic|selloff|"
       r"sell-off|bonds?|treasury|dollar|oil price|gdp|unemployment)\\b")
STRESS = (r"\\b(crash|crashes|recession|layoffs?|laid off|bankrupt|bankruptcy|collapse|collapses|selloff|"
          r"sell-off|bubble|crisis|tariffs?|default|downturn|panic|plunge|plunges|slump|fraud|war)\\b")

# Anchor sentences stay in FRENCH on purpose: they are data compared with French headlines (same language = better
# embedding match). Tone of a headline = similarity to "good news" minus similarity to "bad news".
# English meaning: "LVMH posts record sales and the stock soars" / "LVMH stock falls after disappointing sales", etc.
POS_ANCHORS = ["LVMH publie des ventes record et l'action s'envole en Bourse",
               "Résultats meilleurs que prévu pour LVMH, les investisseurs saluent la croissance",
               "Le luxe rebondit, LVMH termine en forte hausse"]
NEG_ANCHORS = ["L'action LVMH chute après des ventes décevantes",
               "LVMH lance un avertissement sur ses résultats, le titre plonge",
               "Le luxe en crise, LVMH recule nettement en Bourse"]


def init_db(c):
    sql = (ROOT / "schema.sql").read_text()
    for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
        c.command(stmt)
    c.command("ALTER TABLE news_articles ADD COLUMN IF NOT EXISTS tone Float64 DEFAULT 0")
    for col in ("trace_id", "session_id"):     # link each recommendation to its Langfuse decision trace
        c.command(f"ALTER TABLE recommendations ADD COLUMN IF NOT EXISTS {col} String DEFAULT ''")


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
    if CFG["n_days"]:
        px = px.tail(CFG["n_days"]).reset_index(drop=True)
    px["asset_id"], px["source"] = ASSET_ID, "yahoo"
    px.to_csv(DATA_DIR / f"prices{SUFFIX}.csv", index=False)
    out = px[["asset_id", "date", "close", "ret", "source"]].copy()
    out["date"] = out["date"].dt.date
    c.command(f"ALTER TABLE prices_daily DELETE WHERE asset_id = '{ASSET_ID}'")
    c.insert_df("prices_daily", out)
    big = px[px.ret.abs() > 0.05]
    print(f"prices {ASSET_ID}: {len(px)} rows {px.date.min().date()} -> {px.date.max().date()}, "
          f"std {px.ret.std():.4f}, |ret|>5%: {len(big)} day(s) {list(big.date.dt.date.astype(str))}")
    return px


def load_news_hackernews(c):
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
    long = daily.melt(id_vars="d", var_name="feature", value_name="value").rename(columns={"d": "date"})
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


def _get_polite(url, cache, tries=6):
    """One RSS page, cached on disk; on HTTP 429 wait (Retry-After or growing pause) and try again later."""
    if cache.exists():
        return cache.read_bytes()
    wait = 20
    for _ in range(tries):
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (hackathon research client)"}, timeout=30)
        if r.status_code != 429:
            r.raise_for_status()
            cache.write_bytes(r.content)
            time.sleep(3.0)
            return r.content
        pause = int(r.headers.get("Retry-After", wait)) if str(r.headers.get("Retry-After", "")).isdigit() else wait
        print(f"  Google News rate limit (429): waiting {pause}s")
        time.sleep(pause)
        wait = min(wait * 2, 300)
    raise RuntimeError("Google News still rate-limited; run ingest.py again later (pages already fetched are cached)")


def fetch_google_news_fr(query, start, end, step_days=7):
    """French Google News RSS, in weekly windows (each answer is capped at about 100 items; ~30 per week here)."""
    cache_dir = DATA_DIR / "news_cache" / f"{query}_{step_days}d"
    cache_dir.mkdir(parents=True, exist_ok=True)
    rows, d = [], pd.Timestamp(start)
    while d <= pd.Timestamp(end):
        e = d + pd.Timedelta(days=step_days)
        url = (f"https://news.google.com/rss/search?q={query}+after:{d.date()}+before:{e.date()}"
               f"&hl=fr&gl=FR&ceid=FR:fr")
        content = _get_polite(url, cache_dir / f"{d.date()}_{e.date()}.xml")
        n_items = 0
        for it in ET.fromstring(content).findall(".//item"):
            n_items += 1
            title = it.findtext("title") or ""
            src = it.findtext("source") or ""
            if src and title.endswith(" - " + src):
                title = title[: -len(src) - 3]
            rows.append({"seen": parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).replace(tzinfo=None),
                         "title": title.strip(), "url": it.findtext("link") or "", "domain": src})
        if n_items >= 95:
            print(f"  warning: {n_items} items for {d.date()} -> {e.date()}, the feed cap may hide some headlines")
        d = e
    df = pd.DataFrame(rows).drop_duplicates("title")
    return df[(df.seen >= pd.Timestamp(start)) & (df.seen < pd.Timestamp(end) + pd.Timedelta(days=1))]


def embed_tone(titles, pos_anchors=POS_ANCHORS, neg_anchors=NEG_ANCHORS):
    """mistral-embed on every headline; tone = cos(headline, good-news centroid) - cos(headline, bad-news centroid)."""
    import os
    from langfuse import get_client
    from mistralai.client import Mistral
    client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    lf = get_client()

    def emb(texts):
        out = []
        for s in range(0, len(texts), 64):
            batch = texts[s:s + 64]
            with lf.start_as_current_observation(name="mistral-embed", as_type="embedding", model=MISTRAL_EMBED,
                                                 input={"n_texts": len(batch)}):
                for attempt in range(4):        # transient 503 / dropped connection: wait and retry
                    try:
                        resp = client.embeddings.create(model=MISTRAL_EMBED, inputs=batch)
                        break
                    except Exception:
                        if attempt == 3:
                            raise
                        time.sleep(5 * (attempt + 1))
                try:
                    lf.update_current_generation(usage_details={"input": resp.usage.prompt_tokens},
                                                 cost_details=mistral_cost_usd(MISTRAL_EMBED, resp.usage.prompt_tokens))
                except Exception:
                    pass
            out += [d.embedding for d in resp.data]
        v = np.array(out, dtype=float)
        return v / np.linalg.norm(v, axis=1, keepdims=True)

    from common import lf_context
    with lf_context("ingest"), \
            lf.start_as_current_observation(name="news_embedding_tone", as_type="chain", input={"n_titles": len(titles)}):
        pos, neg = emb(pos_anchors).mean(0), emb(neg_anchors).mean(0)
        H = emb(list(titles))
        tone = H @ pos / np.linalg.norm(pos) - H @ neg / np.linalg.norm(neg)
    lf.flush()
    return tone


def anchors(co):
    """Good-news / bad-news anchor sentences; LVMH keeps its original luxury sentences (POC unchanged)."""
    if co == "LVMH":
        return POS_ANCHORS, NEG_ANCHORS
    return ([f"{co} publie des résultats record et l'action s'envole en Bourse",
             f"Résultats meilleurs que prévu pour {co}, les investisseurs saluent la croissance",
             f"{co} termine en forte hausse à la Bourse de Paris"],
            [f"L'action {co} chute après des résultats décevants",
             f"{co} lance un avertissement sur ses résultats, le titre plonge",
             f"{co} recule nettement en Bourse, les investisseurs inquiets"])


def load_news_google(c, px):
    start = px.date.min() - pd.Timedelta(days=3)
    end = pd.Timestamp.today().normalize()
    co = CFG["news_query"]
    arts = fetch_google_news_fr(co.replace(" ", "+"), start.date(), end.date(), step_days=CFG.get("news_step_days", 7))
    arts["tone"] = embed_tone(arts["title"].tolist(), *anchors(co))
    arts["source"], arts["score"], arts["is_stress"] = CFG["news_source"], 0, (arts["tone"] < 0).astype(int)
    arts.to_csv(DATA_DIR / f"news_articles{SUFFIX}.csv", index=False)
    c.command(f"ALTER TABLE news_articles DELETE WHERE source = '{CFG['news_source']}'")
    c.command(f"ALTER TABLE news_daily DELETE WHERE source = '{CFG['news_source']}'")
    c.insert_df("news_articles", arts[["seen", "source", "title", "url", "score", "is_stress", "tone"]])
    arts["d"] = arts.seen.dt.normalize()
    daily = arts.groupby("d").agg(n_articles=("title", "size"), tone_sum=("tone", "sum"),
                                  n_negative=("is_stress", "sum")).reset_index()
    long = daily.melt(id_vars="d", var_name="feature", value_name="value").rename(columns={"d": "date"})
    long["date"] = long["date"].dt.date
    long["value"] = long["value"].astype(float)
    long["source"] = CFG["news_source"]
    c.insert_df("news_daily", long[["date", "source", "feature", "value"]])
    print(f"news {ASSET_ID}: {len(arts)} French headlines, {len(daily)} days with news "
          f"({arts.seen.min().date()} -> {arts.seen.max().date()}), {arts.is_stress.mean():.0%} negative tone, "
          f"most negative: {arts.sort_values('tone').title.iloc[0][:90]!r}")


if __name__ == "__main__":
    c = ch()
    init_db(c)
    print("tables:", sorted(r[0] for r in c.query("SHOW TABLES").result_rows))
    px = load_prices(c)
    if CFG["news_source"] == "hackernews":
        load_news_hackernews(c)
    else:
        load_news_google(c, px)
