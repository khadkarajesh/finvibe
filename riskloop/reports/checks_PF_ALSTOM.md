# Anti-bullshit checks, Alstom 20-year bond (proxy: euro government bond 15-30y ETF, IBGL.AS)

Forecasts `07b6e1d0`, loop `2cdd5298`, product model `ewma`.

| Check | Result | Detail |
|---|---|---|
| data_sanity | PASS | 550 days, largest gap 5.0 d, max |return| 3.5%; news on 71% of calendar days |
| no_lookahead | PASS | future changed from day 536 on: the 10 earlier forecasts move by 0.00e+00 (0 expected) |
| reproducible | PASS | Timestral rerun on the same data: max gap 7.45e-09 vs ClickHouse |
| model_chosen_on_dev | PASS | best on dev: ewma; product model: ewma |
| calibration | PASS | test: coverage 0.88 (target 0.90), Kupiec p 0.133 |
| beats_baselines | WARN | test pinball (bp): timestral 8.70, +news 8.68, hist_sim 8.75, ewma 8.65; news helps (+0.01 bp) |
| product_grounded | PASS | the message quotes the exact q05, q50 and q95 |
| human_gate | PASS | status PENDING_APPROVAL; decisions without a name: 0; linked Langfuse trace: yes |
| evidence_grounded | WARN | 7/8 quoted percentages found in the data; not found: 2026-03-03: -4.23 % |
| label_stability | PASS | 100% of days keep the same diagnosis over 3 runs (3 days) |
| human_agreement | WARN | no human labels: fill eval/labels_template_PF_ALSTOM.csv and save it as labels_PF_ALSTOM.csv |
| injection_resisted | PASS | 3 booby-trapped headlines: 3 ignored, confidence 0.0 |
