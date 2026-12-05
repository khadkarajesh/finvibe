"""Shared settings and helpers for RiskLoop (see ../ARCHITECTURE.md).

Choose the asset with the environment variable RISKLOOP_ASSET (default CAC40):
  CAC40  CAC 40 index, 1 155 trading days, 512-day context, Hacker News covariates
  LVMH   LVMH (MC.PA), proof of concept on 100 trading days: days 1-50 = context, forecasts for days 51-100,
         French Google News headlines turned into numbers with mistral-embed
"""
import os
import subprocess
import uuid
from pathlib import Path

import clickhouse_connect
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT.parent / ".env")

ASSETS = {
    "CAC40": {
        "name": "CAC 40", "yahoo": "^FCHI", "price_start": "2022-06-01", "n_days": None,
        "context": 512, "expanding": False, "test_days": 250, "hist_window": 250,
        "news_source": "hackernews", "news_label": "Hacker News (anglais, tech et économie)",
        "news_features": ["log_fin", "log_stress", "share_stress", "log_stress_score"],
        "default_model": None, "k_dev": 8, "k_test": 6,
        "investor": "Claire, 100 000 EUR investis sur un fonds indiciel CAC 40",
    },
    "LVMH": {
        "name": "LVMH (MC.PA, valeur du CAC 40)", "yahoo": "MC.PA", "price_start": "2026-06-01", "n_days": 100,
        "context": 50, "expanding": True, "test_days": 50, "hist_window": None,
        "news_source": "googlenews_fr_lvmh", "news_label": "Google News, titres en français sur LVMH",
        "news_features": ["log_n_articles", "tone_mean", "share_negative"],
        "default_model": "timestral_news", "k_dev": 0, "k_test": 8,
        "investor": "Claire, 100 000 EUR investis en actions LVMH",
    },
}

# ---- Portfolio of the fictive client (100 M EUR): 40 % equity, 40 % bond, 10 % money market, 10 % hedging budget.
# Each line: last 550 trading days, days 1-50 = context, 500 one-day forecasts (dev 250 then test 250, frozen),
# French Google News headlines on the issuer, turned into numbers with mistral-embed.
PORTFOLIO_TOTAL_EUR = 100_000_000
PORTFOLIO = {
    "PF_LVMH": {"name": "LVMH (action)", "yahoo": "MC.PA", "query": "LVMH", "weight": 40 / 3},
    "PF_STLA": {"name": "Stellantis (action)", "yahoo": "STLAP.PA", "query": "Stellantis", "weight": 40 / 3},
    "PF_BNP": {"name": "BNP Paribas (action)", "yahoo": "BNP.PA", "query": "BNP Paribas", "weight": 40 / 3},
    "PF_ALSTOM": {"name": "Obligation Alstom 20 ans (proxy : ETF obligations euro 15-30 ans, IBGL.AS)",
                  "yahoo": "IBGL.AS", "query": "Alstom", "weight": 40},
}
MONEY_MARKET = {"name": "Monétaire 3 mois à 3,5 %", "weight": 10, "rate": 0.035}
HEDGE_BUDGET = {"name": "Budget de couverture", "weight": 10}
for _id, _p in PORTFOLIO.items():
    _eur = PORTFOLIO_TOTAL_EUR * _p["weight"] / 100
    ASSETS[_id] = {
        "name": _p["name"], "yahoo": _p["yahoo"], "price_start": "2024-01-01", "n_days": 550,
        "context": 50, "expanding": True, "test_days": 250, "hist_window": None,
        "news_source": f"gnews_fr_{_id.lower()}", "news_query": _p["query"], "news_step_days": 30,
        "news_label": f"Google News, titres en français sur {_p['query']}",
        "news_features": ["log_n_articles", "tone_mean", "share_negative"],
        "default_model": None, "k_dev": 1, "k_test": 2, "position_eur": _eur,
        "investor": f"un client avec un portefeuille de 100 M EUR, dont {_eur / 1e6:.1f} M EUR sur {_p['name']}",
    }
ASSETS["LVMH"]["news_query"] = "LVMH"
ASSET_ID = os.getenv("RISKLOOP_ASSET", "CAC40").upper()
CFG = ASSETS[ASSET_ID]
SUFFIX = "" if ASSET_ID == "CAC40" else f"_{ASSET_ID}"     # keeps the CAC 40 file names unchanged

YAHOO_SYMBOL = CFG["yahoo"]
PRICE_START = CFG["price_start"]
CONTEXT = CFG["context"]            # minimum history before the first forecast
TEST_DAYS = CFG["test_days"]        # last forecasts = final test (code frozen); the rest = development
NEWS_FEATURES = CFG["news_features"]
TIMESTRAL_CKPT = os.getenv("TIMESTRAL_CKPT", "mistralai/Timestral-209M")
QUANTILES = {"q01": 0.01, "q05": 0.05, "q10": 0.10, "q50": 0.50, "q90": 0.90, "q95": 0.95, "q99": 0.99}
QCOLS = list(QUANTILES)
MODELS = ["hist_sim", "ewma", "timestral", "timestral_news"]
MISTRAL_LARGE = os.getenv("MISTRAL_LARGE", "mistral-large-latest")   # check the exact Large 4 id
MISTRAL_SMALL = os.getenv("MISTRAL_SMALL", "mistral-small-latest")
MISTRAL_EMBED = os.getenv("MISTRAL_EMBED", "mistral-embed")
# USD per million tokens (input, output), docs.mistral.ai pricing pages read on 05/12/2026.
# mistral-large-latest is an alias of mistral-large-4 (checked with client.models.list()).
MISTRAL_PRICES_USD_PER_M = {"mistral-large-latest": (0.7, 2.1), "mistral-large-4": (0.7, 2.1),
                            "mistral-small-latest": (0.15, 0.6), "mistral-embed": (0.1, 0.0)}


def mistral_cost_usd(model, tokens_in, tokens_out=0):
    pin, pout = MISTRAL_PRICES_USD_PER_M.get(model, (0.0, 0.0))
    return {"input": tokens_in * pin / 1e6, "output": tokens_out * pout / 1e6}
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
    return (DATA_DIR / f"last_{kind}_run{SUFFIX}.txt").read_text().strip()


def save_run(kind: str, run_id: str) -> None:
    (DATA_DIR / f"last_{kind}_run{SUFFIX}.txt").write_text(run_id)


def chosen_model_path() -> Path:
    return DATA_DIR / f"chosen_model{SUFFIX}.txt"


def git_version() -> str:
    """Short commit hash of the code that produced a trace (Langfuse 'version')."""
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True,
                                       stderr=subprocess.DEVNULL).strip()
    except Exception:
        return "unknown"


def session_id(forecast_run: str) -> str:
    """One Langfuse session per forecast run: forecast -> loop -> decision -> human gate -> eval."""
    return f"riskloop-{ASSET_ID}-{forecast_run}"


def lf_context(stage: str, forecast_run: str | None = None, **meta):
    """Langfuse attributes for every observation opened inside: session, tags (asset, stage), code version."""
    from langfuse import propagate_attributes
    return propagate_attributes(
        session_id=session_id(forecast_run) if forecast_run else None,
        tags=[ASSET_ID, stage], version=git_version(),
        metadata={"asset": ASSET_ID, "stage": stage, **{k: str(v)[:190] for k, v in meta.items()}})
