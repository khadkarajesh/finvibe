"""Extrait la serie horaire (total_posts, flagged_posts) par langue depuis le playground ClickHouse.
Usage : uv run python extract.py [debut] [fin] [fichier_sortie]
Exemple de test : uv run python extract.py 2025-05-10 2025-05-10 test_day.csv
"""
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import clickhouse_connect
import pandas as pd

START = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date(2025, 5, 1)
END = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else date(2025, 6, 11)  # inclus
OUT = sys.argv[3] if len(sys.argv) > 3 else "series_hourly.csv"


def load(name):
    lines = Path(f"lexicons/{name}.txt").read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.startswith("#")]


def to_regex(terms):
    esc = [re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", t.lower()) for t in terms]
    return "(^|[^a-zà-ÿ])(" + "|".join(esc) + ")([^a-zà-ÿ]|$)"


LEX_JA = load("ja")
RE_EN = to_regex(load("en"))
RE_FR = to_regex(load("fr"))

QUERY = """
SELECT toStartOfHour(bluesky_ts)                    AS hour,
       toString(data.commit.record.langs[1])        AS lang,
       count()                                      AS total_posts,
       countIf(
            (lang = 'ja' AND multiSearchAnyUTF8(toString(data.commit.record.text), {LEX_JA:Array(String)}))
         OR (lang = 'fr' AND match(lowerUTF8(toString(data.commit.record.text)), {RE_FR:String}))
         OR (lang = 'en' AND match(lowerUTF8(toString(data.commit.record.text)), {RE_EN:String}))
       )                                            AS flagged_posts
FROM bluesky.bluesky
WHERE kind = 'commit'
  AND toString(data.commit.collection) = 'app.bsky.feed.post'
  AND bluesky_ts >= {day_start:DateTime} AND bluesky_ts < {day_end:DateTime}
  AND lang IN ('ja', 'fr', 'en')
GROUP BY hour, lang
ORDER BY hour, lang
SETTINGS max_execution_time = 60
"""

client = clickhouse_connect.get_client(
    host="sql-clickhouse.clickhouse.com", port=443, username="demo", password="", secure=True
)

CHUNK_DAYS = 7  # le playground limite chaque requete identique a 20 par heure : on extrait par blocs de 7 jours
CACHE = Path("cache")
CACHE.mkdir(exist_ok=True)

frames, chunk_start = [], START
while chunk_start <= END:
    chunk_end = min(chunk_start + timedelta(days=CHUNK_DAYS - 1), END)
    n_days = (chunk_end - chunk_start).days + 1
    cache_file = CACHE / f"{chunk_start}_{chunk_end}.csv"
    if cache_file.exists():
        df = pd.read_csv(cache_file, parse_dates=["hour"])
        origin = "cache"
    else:
        params = {
            "LEX_JA": LEX_JA, "RE_EN": RE_EN, "RE_FR": RE_FR,
            "day_start": datetime.combine(chunk_start, datetime.min.time()),
            "day_end": datetime.combine(chunk_end + timedelta(days=1), datetime.min.time()),
        }
        for attempt in range(2):
            try:
                t0 = time.time()
                df = client.query_df(QUERY, parameters=params)
                origin = f"{time.time() - t0:4.1f}s"
                break
            except Exception as e:
                msg = str(e)
                if "Quota" in msg or "code: 201" in msg:
                    i = msg.find("Interval will end")
                    sys.exit("Quota du playground atteint. " + (msg[i:i + 80] if i >= 0 else "")
                             + "\nRelance plus tard : les blocs deja telecharges sont gardes dans cache/.")
                print(f"{chunk_start}  erreur (essai {attempt + 1}/2) : {msg[:200]}", flush=True)
                time.sleep(3)
        else:
            sys.exit(f"Abandon : le bloc {chunk_start} -> {chunk_end} a echoue.")
        df.to_csv(cache_file, index=False)
    expected = n_days * 24 * 3
    warn = "" if len(df) == expected else f"   ATTENTION : {expected} lignes attendues"
    print(f"{chunk_start} -> {chunk_end}  {len(df):4d} lignes  ({origin}){warn}", flush=True)
    frames.append(df)
    chunk_start = chunk_end + timedelta(days=1)

out = pd.concat(frames, ignore_index=True)
out.to_csv(OUT, index=False)
print(f"\nOK : {len(out)} lignes ecrites dans {OUT}")
print(out.groupby("lang").agg(heures=("hour", "count"), debut=("hour", "min"), fin=("hour", "max"),
                              total_posts=("total_posts", "sum"), signales=("flagged_posts", "sum")))
