"""Shared settings and helpers for RiskLoop (see ../ARCHITECTURE.md and ../PLAN_EQUIPE.md)."""
import os
import uuid
from pathlib import Path

import clickhouse_connect
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")

ASSET_ID = "CAC40"
YAHOO_SYMBOL = "^FCHI"
PRICE_START = "2022-06-01"          # ~1150 trading days up to today
CONTEXT = 512                       # trading days of history per forecast
TEST_DAYS = 250                     # last forecasts = final test (code frozen); the rest = development
TIMESTRAL_CKPT = os.getenv("TIMESTRAL_CKPT", "mistralai/Timestral-209M")
QUANTILES = {"q01": 0.01, "q05": 0.05, "q10": 0.10, "q50": 0.50, "q90": 0.90, "q95": 0.95, "q99": 0.99}
QCOLS = list(QUANTILES)
MODELS = ["hist_sim", "ewma", "timestral", "timestral_news"]
NEWS_FEATURES = ["log_fin", "log_stress", "share_stress", "log_stress_score"]
MISTRAL_LARGE = os.getenv("MISTRAL_LARGE", "mistral-large-latest")   # check the exact Large 4 id
MISTRAL_SMALL = os.getenv("MISTRAL_SMALL", "mistral-small-latest")
LABELS = ["NEWS_SHOCK", "MODEL_MISS", "DATA_ISSUE", "UNKNOWN"]
SUGGESTIONS = ["ADD_NEWS_COVARIATES", "LONGER_CONTEXT", "SIMPLER_MODEL", "CHECK_DATA", "NONE"]
PORTFOLIO_EUR = 100_000
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
DATA_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)


def ch():
    """CH_MODE=local (default): ClickHouse server on this laptop (venue Wi-Fi blocks port 8443).
    CH_MODE=cloud: ClickHouse Cloud from .env (needs a network that allows port 8443, e.g. phone hotspot)."""
    if os.getenv("CH_MODE", "local") == "local":
        return clickhouse_connect.get_client(host="localhost", port=8123, username="default", password="")
    host = os.environ["CH_HOST"].replace("https://", "").split(":")[0].strip("/")
    return clickhouse_connect.get_client(host=host, port=8443, secure=True,
                                         username=os.getenv("CH_USER", "default"),
                                         password=os.environ["CH_PASSWORD"])


def playground():
    """Public ClickHouse playground (Hacker News). Quota: avoid repeating the same query."""
    return clickhouse_connect.get_client(host="sql-clickhouse.clickhouse.com", port=443,
                                         username="demo", password="", secure=True)


def new_run_id() -> str:
    return uuid.uuid4().hex[:8]


def last_run(kind: str) -> str:
    return (DATA_DIR / f"last_{kind}_run.txt").read_text().strip()


def save_run(kind: str, run_id: str) -> None:
    (DATA_DIR / f"last_{kind}_run.txt").write_text(run_id)
