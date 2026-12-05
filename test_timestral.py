"""Premier test de Timestral sur tes donnees : une prevision de 72 h pour `ja`,
comparee au reel et a la methode naive (meme heure la semaine precedente).
Usage : uv run python test_timestral.py"""
import numpy as np
import pandas as pd
from timestral import TimestralForecaster

LANG = "ja"
ORIGIN = pd.Timestamp("2025-05-28 23:00")   # derniere heure connue (premiere origine du backtest)
H = 72

s = pd.read_csv("series_hourly.csv", parse_dates=["hour"])
s = s[s.lang == LANG].set_index("hour")["flagged_posts"].astype(float)

context = s[:ORIGIN].values                                            # 672 heures = 4 semaines
actual = s[ORIGIN + pd.Timedelta(hours=1): ORIGIN + pd.Timedelta(hours=H)].values
naive = s[ORIGIN - pd.Timedelta(hours=167): ORIGIN - pd.Timedelta(hours=96)].values  # lag 168 h
print(f"contexte : {len(context)} h | a prevoir : {len(actual)} h | naive : {len(naive)} h")

forecaster = TimestralForecaster.from_pretrained("mistralai/Timestral-209M")
f = forecaster.forecast(context.reshape(1, 1, -1), prediction_length=H)
p10, p50, p90 = (np.asarray(x) for x in (f.quantile(0.1)[0, 0], f.median[0, 0], f.quantile(0.9)[0, 0]))

print(f"\nlangue {LANG}, origine {ORIGIN}")
print(f"MAE Timestral (P50)       : {np.abs(p50 - actual).mean():.1f}")
print(f"MAE naive (lag 168 h)     : {np.abs(naive - actual).mean():.1f}")
print(f"Couverture P10-P90        : {((actual >= p10) & (actual <= p90)).mean():.0%}  (attendu environ 80 %)")
print("\nheure | reel | P10 | P50 | P90 (6 premieres heures)")
for i in range(6):
    print(f"  +{i+1:>2}h  {actual[i]:6.0f} {p10[i]:6.0f} {p50[i]:6.0f} {p90[i]:6.0f}")
