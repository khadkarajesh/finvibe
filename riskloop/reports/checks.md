# Anti-bullshit checks, CAC 40

Forecasts `a0c6d011`, loop `1278846a`, product model `timestral_news`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | PASS | 1155 days, largest gap 5.0 d, max |return| 4.8%; news on 102% of calendar days |
| no_lookahead | PASS | future changed from day 1141 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 2.24e-08 vs ClickHouse |
| model_chosen_on_dev | PASS | best on dev: timestral_news; product model: timestral_news |
| calibration | PASS | test: coverage 0.89 (target 0.90), Kupiec p 0.669 |
| beats_baselines | WARN | test pinball (bp): timestral 13.37, +news 13.35, hist_sim 13.33, ewma 13.35; news helps (+0.03 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | WARN | 33/40 quoted percentages found in the data; not found: 2024-11-12: +1.20 %, 2025-01-16: +2.24 %, 2025-04-03: +34.00 %, 2025-04-03: +20.00 % |
| label_stability | WARN | 43% of days keep the same diagnosis over 5 runs (14 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template.csv and save it as labels.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
