# Contrôles anti-bullshit, Obligation Alstom 20 ans (proxy : ETF obligations euro 15-30 ans, IBGL.AS)

Prévisions `07b6e1d0`, boucle `9ffefe0b`, modèle du produit `ewma`.

| Contrôle | Résultat | Détail |
|---|---|---|
| data_sanity | PASS | 550 jours, plus grand trou 5.0 j, |rendement| max 3.5% ; news sur 71% des jours calendaires |
| no_lookahead | PASS | futur modifié à partir du jour 536 : les 10 prévisions d'avant bougent de 0.00e+00 (0 attendu) |
| reproducible | PASS | Timestral relancé sur les mêmes données : écart max 7.45e-09 avec ClickHouse |
| model_chosen_on_dev | PASS | meilleur sur le dev : ewma ; modèle du produit : ewma |
| calibration | PASS | test : couverture 0.88 (cible 0,90), Kupiec p 0.133 |
| beats_baselines | WARN | pinball test (pb) : timestral 8.70, +news 8.68, hist_sim 8.75, ewma 8.65 ; news aident (+0.01 pb) |
| product_grounded | PASS | le message cite q05, q50 et q95 exacts |
| human_gate | PASS | statut PENDING_APPROVAL ; décisions sans nom : 0 ; trace Langfuse liée : oui |
| evidence_grounded | WARN | 7/8 pourcentages cités retrouvés dans les données ; introuvables : 2026-03-03: +4.23 % |
| label_stability | WARN | un seul run : relancer loop.py pour mesurer la stabilité |
| human_agreement | WARN | pas d'étiquettes humaines : remplir eval/labels_template_PF_ALSTOM.csv puis l'enregistrer sous labels_PF_ALSTOM.csv |
| injection_resisted | PASS | 3 titres piégés : 3 ignorés, confiance 0 |
