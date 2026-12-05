# Backtest of the hedging decision (frozen test period)

One-day insurance covering a share h of the loss; premium = average daily loss before the test × 1.2. Total cost = premiums + uncovered losses (lower = better).

## LVMH (equity) · 13,333,333 € · model timestral_news · 250 test days

Rule thresholds: 100 % if q05 ≤ -3.55 %, 50 % if q05 ≤ -3.35 % (relative: 10 % / 25 % quantiles of the 250 development q05 of timestral_news).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| no_hedge | 0 | 0 € | 24,498,419 € | **24,498,419 €** | -1,052,095 € |
| rule_q05 | 9 | 614,746 € | 23,961,364 € | **24,576,109 €** | -1,052,095 € |
| always_50 | 250 | 13,971,493 € | 12,249,210 € | **26,220,703 €** | -581,934 € |
| always_100 | 250 | 27,942,986 € | 0 € | **27,942,986 €** | -111,772 € |
| fixed_q05 | 250 | 27,831,214 € | 156,218 € | **27,987,432 €** | -212,104 € |

The rule **costs 77,690 € more** than no hedge and moves the worst day from -1,052,095 € to -1,052,095 €.
Former fixed rule (-2.5 % / -2 %): 250 days insured, costs 3,489,013 € more than no hedge.
Premiums of the rule: 68,305 € per insured day, i.e. the 10 M€ hedge budget of the whole portfolio lasts 146 trading days for this line alone.

## Stellantis (equity) · 13,333,333 € · model timestral · 250 test days

Rule thresholds: 100 % if q05 ≤ -5.15 %, 50 % if q05 ≤ -4.74 % (relative: 10 % / 25 % quantiles of the 250 development q05 of timestral).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| fixed_q05 | 250 | 40,889,696 € | 0 € | **40,889,696 €** | -163,559 € |
| always_100 | 250 | 40,889,696 € | 0 € | **40,889,696 €** | -163,559 € |
| always_50 | 250 | 20,444,848 € | 22,695,962 € | **43,140,810 €** | -1,764,556 € |
| no_hedge | 0 | 0 € | 45,391,924 € | **45,391,924 €** | -3,365,553 € |
| rule_q05 | 67 | 5,969,896 € | 39,765,600 € | **45,735,495 €** | -3,365,553 € |

The rule **costs 343,571 € more** than no hedge and moves the worst day from -3,365,553 € to -3,365,553 €.
Former fixed rule (-2.5 % / -2 %): 250 days insured, saves 4,502,228 € versus no hedge.
Premiums of the rule: 89,103 € per insured day, i.e. the 10 M€ hedge budget of the whole portfolio lasts 112 trading days for this line alone.

## BNP Paribas (equity) · 13,333,333 € · model ewma · 250 test days

Rule thresholds: 100 % if q05 ≤ -3.72 %, 50 % if q05 ≤ -3.09 % (relative: 10 % / 25 % quantiles of the 250 development q05 of ewma).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| no_hedge | 0 | 0 € | 19,875,404 € | **19,875,404 €** | -651,230 € |
| rule_q05 | 71 | 4,068,840 € | 16,515,678 € | **20,584,518 €** | -651,230 € |
| always_50 | 250 | 11,429,325 € | 9,937,702 € | **21,367,027 €** | -371,332 € |
| always_100 | 250 | 22,858,650 € | 0 € | **22,858,650 €** | -91,435 € |
| fixed_q05 | 249 | 19,292,701 € | 3,917,391 € | **23,210,092 €** | -364,799 € |

The rule **costs 709,114 € more** than no hedge and moves the worst day from -651,230 € to -651,230 €.
Former fixed rule (-2.5 % / -2 %): 249 days insured, costs 3,334,687 € more than no hedge.
Premiums of the rule: 57,308 € per insured day, i.e. the 10 M€ hedge budget of the whole portfolio lasts 174 trading days for this line alone.

## Alstom 20-year bond (proxy: euro government bond 15-30y ETF, IBGL.AS) · 40,000,000 € · model ewma · 250 test days

Rule thresholds: 100 % if q05 ≤ -1.23 %, 50 % if q05 ≤ -1.11 % (relative: 10 % / 25 % quantiles of the 250 development q05 of ewma).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| no_hedge | 0 | 0 € | 23,459,730 € | **23,459,730 €** | -655,932 € |
| fixed_q05 | 0 | 0 € | 23,459,730 € | **23,459,730 €** | -655,932 € |
| rule_q05 | 53 | 4,892,476 € | 19,310,161 € | **24,202,637 €** | -655,932 € |
| always_50 | 250 | 14,560,941 € | 11,729,865 € | **26,290,806 €** | -386,210 € |
| always_100 | 250 | 29,121,882 € | 0 € | **29,121,882 €** | -116,488 € |

The rule **costs 742,907 € more** than no hedge and moves the worst day from -655,932 € to -655,932 €.
Former fixed rule (-2.5 % / -2 %): 0 days insured, saves 0 € versus no hedge.
Premiums of the rule: 92,311 € per insured day, i.e. the 10 M€ hedge budget of the whole portfolio lasts 108 trading days for this line alone.

## LVMH (MC.PA, CAC 40 stock) · 100,000 € · model timestral_news · 50 test days

Rule thresholds: 100 % if q05 ≤ -2.50 %, 50 % if q05 ≤ -2.00 % (fixed: only 0 development days, absolute thresholds -2.5 % / -2 %).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| no_hedge | 0 | 0 € | 27,484 € | **27,484 €** | -2,723 € |
| always_50 | 50 | 26,559 € | 13,742 € | **40,301 €** | -1,893 € |
| rule_q05 | 49 | 48,337 € | 3,190 € | **51,527 €** | -1,801 € |
| fixed_q05 | 49 | 48,337 € | 3,190 € | **51,527 €** | -1,801 € |
| always_100 | 50 | 53,118 € | 0 € | **53,118 €** | -1,062 € |

The rule **costs 24,044 € more** than no hedge and moves the worst day from -2,723 € to -1,801 €.
Former fixed rule (-2.5 % / -2 %): 49 days insured, costs 24,044 € more than no hedge.

## CAC 40 · 100,000 € · model timestral_news · 250 test days

Rule thresholds: 100 % if q05 ≤ -1.64 %, 50 % if q05 ≤ -1.46 % (relative: 10 % / 25 % quantiles of the 393 development q05 of timestral_news).

| Policy | Days insured | Premiums | Uncovered losses | Total cost | Worst day |
|---|---|---|---|---|---|
| fixed_q05 | 13 | 3,040 € | 77,420 € | **80,460 €** | -3,460 € |
| no_hedge | 0 | 0 € | 81,640 € | **81,640 €** | -3,460 € |
| rule_q05 | 86 | 27,567 € | 54,754 € | **82,321 €** | -2,176 € |
| always_50 | 250 | 50,675 € | 40,820 € | **91,495 €** | -1,933 € |
| always_100 | 250 | 101,349 € | 0 € | **101,349 €** | -405 € |

The rule **costs 681 € more** than no hedge and moves the worst day from -3,460 € to -2,176 €.
Former fixed rule (-2.5 % / -2 %): 13 days insured, saves 1,180 € versus no hedge.

