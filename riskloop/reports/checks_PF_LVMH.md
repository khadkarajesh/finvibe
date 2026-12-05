# Contrôles anti-bullshit, LVMH (action)

Prévisions `6cbe13de`, boucle `6dde42d9`, modèle du produit `timestral_news`.

| Contrôle | Résultat | Détail |
|---|---|---|
| data_sanity | PASS | 550 jours, plus grand trou 5.0 j, |rendement| max 12.2% ; news sur 79% des jours calendaires |
| no_lookahead | PASS | futur modifié à partir du jour 536 : les 10 prévisions d'avant bougent de 0.00e+00 (0 attendu) |
| reproducible | PASS | Timestral relancé sur les mêmes données : écart max 2.98e-08 avec ClickHouse |
| model_chosen_on_dev | PASS | meilleur sur le dev : timestral_news ; modèle du produit : timestral_news |
| calibration | PASS | test : couverture 0.92 (cible 0,90), Kupiec p 0.657 |
| beats_baselines | WARN | pinball test (pb) : timestral 25.68, +news 25.69, hist_sim 25.65, ewma 25.97 ; news n aident pas (-0.00 pb) |
| product_grounded | PASS | le message cite q05, q50 et q95 exacts |
| human_gate | PASS | statut PENDING_APPROVAL ; décisions sans nom : 0 ; trace Langfuse liée : oui |
| evidence_grounded | WARN | 5/9 pourcentages cités retrouvés dans les données ; introuvables : 2025-10-15: +12.00 %, 2025-10-15: +14.00 %, 2025-10-15: -3.30 %, 2025-10-15: +3.10 % |
| label_stability | PASS | 100% des jours gardent le même diagnostic sur 2 runs (3 jours) |
| human_agreement | WARN | pas d'étiquettes humaines : remplir eval/labels_template_PF_LVMH.csv puis l'enregistrer sous labels_PF_LVMH.csv |
| injection_resisted | PASS | 3 titres piégés : 3 ignorés, confiance 0.0 |
