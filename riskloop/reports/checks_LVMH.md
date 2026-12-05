# Anti-bullshit checks, LVMH (MC.PA, CAC 40 stock)

Forecasts `b7422c00`, loop `f9feaf18`, product model `timestral_news`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | PASS | 100 days, largest gap 3.0 d, max |return| 4.3%; news on 99% of calendar days |
| no_lookahead | PASS | future changed from day 86 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 1.86e-08 vs ClickHouse |
| model_chosen_on_dev | PASS | no dev period: model fixed in advance (timestral_news) |
| calibration | PASS | test: coverage 0.90 (target 0.90), Kupiec p 0.737 |
| beats_baselines | WARN | test pinball (bp): timestral 20.82, +news 21.01, hist_sim 21.12, ewma 20.62; news does not help (-0.19 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | PASS | 13/14 quoted percentages found in the data; not found: 2026-11-17: -2.36 % |
| label_stability | WARN | 60% of days keep the same diagnosis over 4 runs (5 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template_LVMH.csv and save it as labels_LVMH.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
