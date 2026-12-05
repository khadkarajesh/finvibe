# Contrôles anti-bullshit, LVMH (MC.PA, valeur du CAC 40)

Prévisions `b7422c00`, boucle `39cb4280`, modèle du produit `timestral_news`.

| Contrôle | Résultat | Détail |
|---|---|---|
| data_sanity | PASS | 100 jours, plus grand trou 3.0 j, |rendement| max 4.3% ; news sur 99% des jours calendaires |
| no_lookahead | PASS | futur modifié à partir du jour 86 : les 10 prévisions d'avant bougent de 0.00e+00 (0 attendu) |
| reproducible | PASS | Timestral relancé sur les mêmes données : écart max 1.86e-08 avec ClickHouse |
| model_chosen_on_dev | PASS | pas de période de dev : modèle fixé à l'avance (timestral_news) |
| calibration | PASS | test : couverture 0.90 (cible 0,90), Kupiec p 0.737 |
| beats_baselines | WARN | pinball test (pb) : timestral 20.82, +news 21.01, hist_sim 21.12, ewma 20.62 ; news n aident pas (-0.19 pb) |
| product_grounded | PASS | le message cite q05, q50 et q95 exacts |
| human_gate | PASS | statut PENDING_APPROVAL ; décisions sans nom : 0 ; trace Langfuse liée : oui |
| evidence_grounded | PASS | 13/13 pourcentages cités retrouvés dans les données |
| label_stability | WARN | 60% des jours gardent le même diagnostic sur 3 runs (5 jours) |
| human_agreement | WARN | pas d'étiquettes humaines : remplir eval/labels_template_LVMH.csv puis l'enregistrer sous labels_LVMH.csv |
| injection_resisted | PASS | 3 titres piégés : 3 ignorés, confiance 0 |
