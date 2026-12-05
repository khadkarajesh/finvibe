# Anti-bullshit checks, LVMH (equity)

Forecasts `6cbe13de`, loop `d41c04af`, product model `timestral_news`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | PASS | 550 days, largest gap 5.0 d, max |return| 12.2%; news on 79% of calendar days |
| no_lookahead | PASS | future changed from day 536 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 2.98e-08 vs ClickHouse |
| model_chosen_on_dev | PASS | best on dev: timestral_news; product model: timestral_news |
| calibration | PASS | test: coverage 0.92 (target 0.90), Kupiec p 0.657 |
| beats_baselines | WARN | test pinball (bp): timestral 25.68, +news 25.69, hist_sim 25.65, ewma 25.97; news does not help (-0.00 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | WARN | 6/8 quoted percentages found in the data; not found: 2025-10-15: -14.00 %, 2026-01-28: +7.00 % |
| label_stability | PASS | 100% of days keep the same diagnosis over 4 runs (3 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template_PF_LVMH.csv and save it as labels_PF_LVMH.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
