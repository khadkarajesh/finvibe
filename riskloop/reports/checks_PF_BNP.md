# Contrôles anti-bullshit, BNP Paribas (action)

Prévisions `f18eefdb`, boucle `53121a8f`, modèle du produit `ewma`.

| Contrôle | Résultat | Détail |
|---|---|---|
| data_sanity | PASS | 550 jours, plus grand trou 5.0 j, |rendement| max 7.7% ; news sur 81% des jours calendaires |
| no_lookahead | PASS | futur modifié à partir du jour 536 : les 10 prévisions d'avant bougent de 0.00e+00 (0 attendu) |
| reproducible | PASS | Timestral relancé sur les mêmes données : écart max 3.35e-08 avec ClickHouse |
| model_chosen_on_dev | PASS | meilleur sur le dev : ewma ; modèle du produit : ewma |
| calibration | PASS | test : couverture 0.90 (cible 0,90), Kupiec p 0.481 |
| beats_baselines | PASS | pinball test (pb) : timestral 25.91, +news 25.95, hist_sim 25.97, ewma 26.32 ; news n aident pas (-0.03 pb) |
| product_grounded | PASS | le message cite q05, q50 et q95 exacts |
| human_gate | PASS | statut PENDING_APPROVAL ; décisions sans nom : 0 ; trace Langfuse liée : oui |
| evidence_grounded | WARN | 6/8 pourcentages cités retrouvés dans les données ; introuvables : 2025-10-20: +8.00 %, 2026-01-09: +3.51 % |
| label_stability | WARN | un seul run : relancer loop.py pour mesurer la stabilité |
| human_agreement | WARN | pas d'étiquettes humaines : remplir eval/labels_template_PF_BNP.csv puis l'enregistrer sous labels_PF_BNP.csv |
| injection_resisted | PASS | 3 titres piégés : 3 ignorés, confiance 0.0 |
