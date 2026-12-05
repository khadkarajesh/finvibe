# Anti-bullshit checks, BNP Paribas (equity)

Forecasts `f18eefdb`, loop `0e8293ad`, product model `ewma`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | PASS | 550 days, largest gap 5.0 d, max |return| 7.7%; news on 81% of calendar days |
| no_lookahead | PASS | future changed from day 536 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 3.35e-08 vs ClickHouse |
| model_chosen_on_dev | PASS | best on dev: ewma; product model: ewma |
| calibration | PASS | test: coverage 0.90 (target 0.90), Kupiec p 0.481 |
| beats_baselines | PASS | test pinball (bp): timestral 25.91, +news 25.95, hist_sim 25.97, ewma 26.32; news does not help (-0.03 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | WARN | 6/7 quoted percentages found in the data; not found: 2025-10-20: +8.00 % |
| label_stability | WARN | 67% of days keep the same diagnosis over 3 runs (3 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template_PF_BNP.csv and save it as labels_PF_BNP.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
