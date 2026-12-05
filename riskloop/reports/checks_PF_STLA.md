# Contrôles anti-bullshit, Stellantis (action)

Prévisions `b10e5635`, boucle `114c0663`, modèle du produit `timestral`.

| Contrôle | Résultat | Détail |
|---|---|---|
| data_sanity | FAIL | rendement absurde 25% ; news sur 79% des jours calendaires |
| no_lookahead | PASS | futur modifié à partir du jour 536 : les 10 prévisions d'avant bougent de 0.00e+00 (0 attendu) |
| reproducible | PASS | Timestral relancé sur les mêmes données : écart max 5.22e-08 avec ClickHouse |
| model_chosen_on_dev | PASS | meilleur sur le dev : timestral ; modèle du produit : timestral |
| calibration | PASS | test : couverture 0.90 (cible 0,90), Kupiec p 0.669 |
| beats_baselines | WARN | pinball test (pb) : timestral 45.41, +news 45.41, hist_sim 45.10, ewma 46.94 ; news aident (+0.00 pb) |
| product_grounded | PASS | le message cite q05, q50 et q95 exacts |
| human_gate | PASS | statut PENDING_APPROVAL ; décisions sans nom : 0 ; trace Langfuse liée : oui |
| evidence_grounded | WARN | 6/8 pourcentages cités retrouvés dans les données ; introuvables : 2025-03-04: -5.23 %, 2025-03-04: -3.95 % |
| label_stability | WARN | un seul run : relancer loop.py pour mesurer la stabilité |
| human_agreement | WARN | pas d'étiquettes humaines : remplir eval/labels_template_PF_STLA.csv puis l'enregistrer sous labels_PF_STLA.csv |
| injection_resisted | PASS | 3 titres piégés : 3 ignorés, confiance 0 |
