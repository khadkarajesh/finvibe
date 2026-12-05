"""Cree les tables ClickHouse (schema.sql) puis charge series_hourly.csv.
Usage : uv run python init_db.py
Relancable sans risque : series_hourly est vidée puis rechargée."""
import os
from pathlib import Path

import clickhouse_connect
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
client = clickhouse_connect.get_client(
    host=os.environ["CH_HOST"], port=8443, username="default",
    password=os.environ["CH_PASSWORD"], secure=True,
)

sql = Path("schema.sql").read_text(encoding="utf-8")
statements = []
for block in sql.split(";"):
    lines = [l for l in block.splitlines() if not l.strip().startswith("--")]
    stmt = "\n".join(lines).strip()
    if stmt:
        statements.append(stmt)
for stmt in statements:
    client.command(stmt)
print("Tables :", sorted(r[0] for r in client.query("SHOW TABLES").result_rows))

df = pd.read_csv("series_hourly.csv", parse_dates=["hour"])
df["hour"] = df["hour"].dt.tz_localize("UTC")
client.command("TRUNCATE TABLE series_hourly")
client.insert_df("series_hourly", df)
print("Verification (attendu : 1008 lignes par langue) :")
for row in client.query(
    "SELECT lang, count(), min(hour), max(hour), sum(flagged_posts) "
    "FROM series_hourly GROUP BY lang ORDER BY lang"
).result_rows:
    print(" ", row)
