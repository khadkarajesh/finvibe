# Backtest de la décision de couverture (période de test gelée)

Assurance d'un jour couvrant une part h de la perte ; prime = perte moyenne avant le test × 1,2. Coût total = primes + pertes non couvertes (plus bas = mieux).

## LVMH (action) · 13 333 333 € · modèle timestral_news · 250 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| sans_couverture | 0 | 0 € | 24 498 419 € | **24 498 419 €** | -1 052 095 € |
| toujours_50 | 250 | 13 971 493 € | 12 249 210 € | **26 220 703 €** | -581 934 € |
| regle_q05 | 250 | 27 831 214 € | 156 218 € | **27 987 432 €** | -212 104 € |

La règle **coûte 3 489 013 € de plus** que « sans couverture » et change le pire jour de -1 052 095 € à -212 104 €.

## Stellantis (action) · 13 333 333 € · modèle timestral · 250 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| regle_q05 | 250 | 40 889 696 € | 0 € | **40 889 696 €** | -163 559 € |
| toujours_50 | 250 | 20 444 848 € | 22 695 962 € | **43 140 810 €** | -1 764 556 € |
| sans_couverture | 0 | 0 € | 45 391 924 € | **45 391 924 €** | -3 365 553 € |

La règle **économise 4 502 228 €** par rapport à « sans couverture » et change le pire jour de -3 365 553 € à -163 559 €.

## BNP Paribas (action) · 13 333 333 € · modèle ewma · 250 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| sans_couverture | 0 | 0 € | 19 875 404 € | **19 875 404 €** | -651 230 € |
| toujours_50 | 250 | 11 429 325 € | 9 937 702 € | **21 367 027 €** | -371 332 € |
| regle_q05 | 249 | 19 292 701 € | 3 917 391 € | **23 210 092 €** | -364 799 € |

La règle **coûte 3 334 687 € de plus** que « sans couverture » et change le pire jour de -651 230 € à -364 799 €.

## Obligation Alstom 20 ans (proxy : ETF obligations euro 15-30 ans  IBGL.AS) · 40 000 000 € · modèle ewma · 250 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| sans_couverture | 0 | 0 € | 23 459 730 € | **23 459 730 €** | -655 932 € |
| regle_q05 | 0 | 0 € | 23 459 730 € | **23 459 730 €** | -655 932 € |
| toujours_50 | 250 | 14 560 941 € | 11 729 865 € | **26 290 806 €** | -386 210 € |

La règle **coûte -0 € de plus** que « sans couverture » et change le pire jour de -655 932 € à -655 932 €.

## LVMH (MC.PA  valeur du CAC 40) · 100 000 € · modèle timestral_news · 50 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| sans_couverture | 0 | 0 € | 27 484 € | **27 484 €** | -2 723 € |
| toujours_50 | 50 | 26 559 € | 13 742 € | **40 301 €** | -1 893 € |
| regle_q05 | 49 | 48 337 € | 3 190 € | **51 527 €** | -1 801 € |

La règle **coûte 24 044 € de plus** que « sans couverture » et change le pire jour de -2 723 € à -1 801 €.

## CAC 40 · 100 000 € · modèle timestral_news · 250 jours de test

| Politique | Jours assurés | Primes | Pertes non couvertes | Coût total | Pire jour |
|---|---|---|---|---|---|
| regle_q05 | 13 | 3 040 € | 77 420 € | **80 460 €** | -3 460 € |
| sans_couverture | 0 | 0 € | 81 640 € | **81 640 €** | -3 460 € |
| toujours_50 | 250 | 50 675 € | 40 820 € | **91 495 €** | -1 933 € |

La règle **économise 1 180 €** par rapport à « sans couverture » et change le pire jour de -3 460 € à -3 460 €.

