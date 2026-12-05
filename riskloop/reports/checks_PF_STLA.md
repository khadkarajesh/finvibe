# Anti-bullshit checks, Stellantis (equity)

Forecasts `b10e5635`, loop `0e4914e9`, product model `timestral`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | FAIL | absurd return 25%; news on 79% of calendar days |
| no_lookahead | PASS | future changed from day 536 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 5.22e-08 vs ClickHouse |
| model_chosen_on_dev | PASS | best on dev: timestral; product model: timestral |
| calibration | PASS | test: coverage 0.90 (target 0.90), Kupiec p 0.669 |
| beats_baselines | WARN | test pinball (bp): timestral 45.41, +news 45.41, hist_sim 45.10, ewma 46.94; news helps (+0.00 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | PASS | 7/7 quoted percentages found in the data |
| label_stability | WARN | 67% of days keep the same diagnosis over 3 runs (3 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template_PF_STLA.csv and save it as labels_PF_STLA.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
