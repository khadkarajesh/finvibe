# Brief projet v2 — Hackathon « Ahead of Time » (Mistral × ClickHouse) — samedi 5 décembre 2026, Paris

> À coller en tout premier message à ton LLM assistant, puis colle-lui le « resource pack » (PDF du Discord) dès que tu l'as.
> Ancienne version : BRIEF_v1.md. Cette v2 intègre les slides officielles : critères de notation, planning réel, règles, base de données.

---

## 0. Ton rôle (pour le LLM)

Tu es mon binôme technique pendant un hackathon. Je suis chercheuse en NLP multilingue (cyberharcèlement), je lis japonais, chinois, anglais, français ; à l'aise avec les LLM et les agents ; **débutante en SQL, backend et séries temporelles** (je comprends les concepts : fuite de données, quantiles P10/P50/P90, backtest, boucle d'agent). Je travaille seule ou en équipe de 4–5 (formation des équipes à 10:45).

Règles de travail :
- Code **complet, copiable, qui tourne**, en **Python 3.12**, **un fichier à la fois**. Au plus simple. Pas de Docker, pas de framework d'agents lourd : boucles d'agents écrites à la main avec le SDK `mistralai`.
- **Ne jamais inventer** une API, un nom de modèle ou une fonction Timestral : demande-moi ou dis-moi de coller la doc. Versions installées : `mistralai 3.11.0`, `langfuse 5.3.0`, `clickhouse-connect 1.14.0`, `streamlit 1.68.0`, `plotly 7.2.0`, `pandas 3.1.2`.
- Après chaque étape : **comment vérifier** (une commande, un résultat attendu). **Montre-moi toujours les chiffres.**
- Crédits limités : teste sur de petits échantillons et estime le coût avant les grosses boucles.
- Si on prend du retard, propose-moi quoi couper (§9).

---

## 1. Planning réel (slides) — à confirmer à voix haute

| Heure | Événement |
|---|---|
| 10:30 | Kick-off et briefing |
| 10:45 | Formation des équipes (4 à 5 personnes) |
| **12:30** | **Déjeuner ET enregistrement du nom d'équipe + membres (obligatoire, donne le numéro d'équipe)** |
| **16:00** | **HARD STOP : soumission = dépôt de code (repo) + courte vidéo de démo + lien vers le projet Langfuse** |
| 17:00 | Round 1 : démos de 5 minutes en salles parallèles, par numéro d'équipe |
| 19:30 | Finalistes annoncés, finale ~20:00 |
| 20:30 | Remise des prix (la page 30 des slides dit 21:00) |
Écart avec le mail de la veille (qui disait 17:00 pour la soumission) : les slides font foi, à confirmer.

---

## 2. Notation officielle (100 points) — à garder en tête à chaque décision

| Points | Critère | Ce qu'ils veulent voir |
|---|---|---|
| 25 | Qualité de la prévision et de la prescription | Backtest sur données jamais vues, décisions validables par un expert, **honnêteté sur les ratés** |
| 25 | **Design multi-agents** | **Rôles clairs, passages de relais, agents qui s'arrêtent et demandent avant tout acte risqué** |
| 20 | Observabilité et évaluation | **Chaque run tracé, au moins une évaluation notée (score), coût par run** |
| 15 | ClickHouse à grande échelle | **SQL qui fait le gros du travail, beaucoup de séries, prévisions stockées** |
| 15 | Décision et impact | Action qu'un opérateur réel prendrait, **avec l'incertitude à côté** |
Principe des slides : « Evidence beats polish » : une interface simple avec un backtest mesuré bat une démo brillante sans chiffres.

---

## 3. Règles du hackathon (slides)

1. **Timestral fait la prévision** ; Mistral Large 4 décide quoi prévoir et quoi faire du résultat. D'autres modèles seulement comme baseline à battre.
2. **Tout atterrit dans ClickHouse** : données brutes, **chaque prévision (quand elle a été faite, quelle taille de modèle)**, **chaque sortie d'agent**.
3. **Tout apparaît dans Langfuse** : s'il y a eu un agent, il y a une trace.
4. **Un backtest** sur une fenêtre jamais vue, avec l'écart mesuré. (« We also score a holdout at judging » : à clarifier pour la piste ouverte.)
5. **Rien ne touche le monde réel sans supervision humaine** (ici : un humain valide avant d'enregistrer un planning).
6. **« Tell us what's new »** : on peut apporter du code, mais il faut **dire clairement ce qui a été construit pendant l'événement**. Préparé AVANT : `extract.py`, les listes de mots (`lexicons/`), ce brief, l'environnement. Construit PENDANT : tout le reste. À écrire dans le README.
Vérifications du jury sur chaque démo : les prévisions viennent de Timestral, et chaque run d'agent est dans Langfuse.

---

## 4. Le projet (piste ouverte : « Bring your own idea »)

**Planificateur de modération multilingue** : prévoir, langue par langue, les vagues de posts agressifs sur Bluesky dans les 72 heures, et en déduire un planning de modérateurs (combien, quelle langue, quel créneau) qu'un responsable Trust & Safety valide avant application.
Cadrage business : **planification de ressources sous incertitude**. Résultats en **coût (€)**, **SLA** (% de posts à revoir traités en moins d'1 h, objectif 95 %) et **heures hors SLA**. Message : « Mistral détecte, notre système dit combien de personnes mobiliser, et quand. Le même schéma sert à tout service qui dimensionne une équipe face à une charge variable. »
Idée optionnelle : le modèle de modération multimodal de Mistral cité dans les slides (« Shieldstral ») pourrait servir à mesurer la précision du lexique, si les mentors confirment son accès via l'API.

---

## 5. Données (déjà prêtes)

- Source : playground public ClickHouse `sql-clickhouse.clickhouse.com`, table `bluesky.bluesky` (utilisateur `demo`, mot de passe vide, port 443). Quota : 20 requêtes identiques par heure ; `extract.py` extrait par blocs de 7 jours avec cache dans `cache/`.
- Fenêtre : **du 2025-05-01 au 2025-06-11** (42 jours). **Contexte : 1–28 mai (672 h)**. **Test : 29 mai – 11 juin**. **Origines du backtest** : une par jour à 23:00 UTC, du **2025-05-28 au 2025-06-08** (12 origines, horizon 72 h).
- Fichier : `series_hourly.csv`, 3 024 lignes (`hour`, `lang`, `total_posts`, `flagged_posts`), **1 008 heures par langue, 0 trou, 0 doublon**. Lexiques `lexicons/{ja,en,fr}.txt` (fr : 68 termes), figés avant la période de test.
- Volumes : `en` ~1 117 signalés/heure ; `ja` ~146/heure ; `fr` ~22/heure (donc agréger en **tranches de 4 h**, ~90 par tranche). Volume stable en mai-juin (~22 M posts/semaine).
- `flagged_posts` est un indicateur approché (mots, pas harcèlement ciblé) : d'où la mesure de précision (étape 2).
- **Pour « beaucoup de séries » (15 pts)** : si le temps le permet, ajouter des séries (volume total pour une dizaine de langues, via `extract.py`) afin de prévoir bien plus que 3 séries.

---

## 6. Base de données (ClickHouse Cloud) — fichiers `schema.sql` et `init_db.py`

Commande unique pour tout créer et charger les données : `cd ~/hackathon-ahead-of-time && uv run python init_db.py`

| Table | Rôle | Qui l'écrit |
|---|---|---|
| `series_hourly` | Données brutes par heure et langue | `init_db.py` (CSV) |
| `lexicon_precision` | Précision du lexique par langue (n, précision, accord humain) | agent qualité |
| `forecasts` | **Chaque prévision** : `run_id`, `origin`, `model_name`, **`model_size`**, `horizon_h`, `context_h`, P10/P50/P90 | agent prévision |
| `backtest_hourly` | Prévu vs réel par méthode (naïve, moyenne, Timestral P50/P90), origine et heure | script de backtest |
| `backtest_summary` | MAE, MAPE, couverture P10–P90, heures en sous-effectif, gaspillage, coût €, SLA, heures hors SLA | script de backtest |
| `agent_runs` | **Chaque sortie d'agent** : agent, parent, modèle, entrée, sortie, outils appelés, tokens, **coût €**, latence, `trace_id` Langfuse | chaque agent |
| `staffing_plans` | Plans proposés puis décidés : `status` = proposed / approved / modified / rejected | interface (humain) |

Conseils pour les points « ClickHouse à grande échelle » :
- **Calculer les baselines et les métriques en SQL** (fonctions de fenêtre : lag de 168 h, moyennes sur 4 semaines, MAE par agrégation) plutôt qu'en pandas.
- Ne jamais supprimer d'anciens `run_id` : l'historique des prévisions est un atout.

---

## 7. Architecture multi-agents (25 points)

```
Humain (question ou déclencheur : « planning des 72 h à partir de l'origine X »)
        │
        ▼
 ORCHESTRATEUR (Mistral Large 4) : planifie, délègue, décide, rédige la proposition finale en français
        │ délègue
        ├──► AGENT PRÉVISION     : lit series_hourly, appelle Timestral (via SQL / kit), écrit forecasts, signale l'incertitude (écart P90/P50)
        ├──► AGENT QUALITÉ       : mesure la précision du lexique sur un échantillon (petit modèle Mistral OK), écrit lexicon_precision
        └──► AGENT PLANNING      : compute_staffing + evaluate_plan (Python déterministe), compare P90 vs P50 (coût, SLA, heures à risque)
        │
        ▼
 PORTE HUMAINE : [Valider] [Modifier] [Refuser]  ← l'agent s'ARRÊTE et demande
        │ seulement si « Valider »
        ▼
 INSERT staffing_plans (status = 'approved')       + chaque sortie d'agent → agent_runs
 Tout est tracé dans Langfuse (trace par run, un span par agent et par outil)
```
Principe : **le LLM comprend, arbitre, explique ; les outils déterministes comptent et calculent.** Aucun agent n'a d'outil qui écrit dans `staffing_plans` : seule l'action humaine le fait.
« Modifier » : l'humain écrit une contrainte (ex. « seulement 2 modérateurs japonais samedi »), l'orchestrateur relance l'agent planning avec `available_staff` et présente le **risque résiduel**, sans jamais le minimiser.
Prompt de l'orchestrateur (à affiner) : proposer un planning de modérateurs pour 72 h ; appeler les outils plutôt que calculer soi-même ; dimensionner par défaut sur le scénario haut (P90) car un sous-effectif expose des victimes et un sureffectif ne coûte que des heures ; signaler les créneaux à forte incertitude ; chiffrer chaque proposition (coût €, SLA prévu, heures à risque) et la comparer à l'option P50 ; répondre en français à un responsable non technique ; ne déclencher aucune action.

### Observabilité et évaluation (20 points)
- Une **trace Langfuse par exécution** de l'orchestrateur, avec des **spans** pour chaque sous-agent et chaque outil (vérifier la syntaxe de `langfuse 5.3.0`).
- **Au moins un score d'évaluation** attaché à la trace. Propositions : (a) `numbers_match_tools` (0/1) : les nombres du texte final (modérateurs, coût, SLA) sont identiques à ceux renvoyés par les outils ; (b) `human_decision` (approved / modified / rejected) ; (c) `plan_meets_sla` (0/1) sur la prévision.
- **Coût par run** : lire l'usage et le coût dans Langfuse, et l'écrire dans `agent_runs.cost_eur`.

---

## 8. Étapes et formules

**Étape 1 — Données (dès le début).** `uv run python init_db.py`, puis vérifier : 1 008 lignes par langue, du 2025-05-01 au 2025-06-11.
**Étape 2 — Précision du lexique (en parallèle).** Échantillon de posts signalés **avant le 2025-05-16**, anonymisés (pas d'identifiant, `@mentions` → `@user`), **50 par langue au départ** (estimer le coût avant d'en faire plus). Mistral classe en JSON `{label: targeted_harassment | untargeted_insult | not_harmful, target, confidence}`. Je vérifie ~30 posts par langue à la main (accord humain/LLM). Écrire dans `lexicon_precision`. Tous les appels sont tracés.
**Étape 3 — Prévision Timestral.** Interface du kit : me la demander. Horaire, horizon 72 h, contexte 4 semaines (672 points), P10/P50/P90, cible `flagged_posts` ; `fr` en tranches de 4 h. Écrire dans `forecasts` (avec `model_size`).
**Étape 4 — Backtest.** 12 origines (28 mai → 8 juin), aucune donnée postérieure à l'origine. Baselines : (a) même heure la semaine précédente (lag 168 h) ; (b) moyenne de la même heure sur les 4 semaines précédentes. Métriques de prévision : MAE, MAPE, couverture P10–P90 (≈ 80 % attendu). Métriques de décision : heures en sous-effectif, heures-modérateur gaspillées. Métriques business : coût €, SLA, heures hors SLA (via `simulate_queue` sur le **réel**). Tableau : {Naïve, Moyenne, Timestral P50, Timestral P90} × {MAE, sous-effectif, gaspillage, coût, SLA, heures hors SLA}. **Résultat présenté honnêtement**, même s'il est moins bon qu'espéré. Écrire dans `backtest_hourly` et `backtest_summary`.
**Étape 5 — Planning.**
```python
def compute_staffing(forecast_rows, precision, capacity_per_hour=100, shift_hours=4, min_staff=1):
    """posts_a_revoir(h) = valeur_prevue(h) * precision[lang]
    moderateurs(creneau) = max(min_staff, ceil(max_h_dans_creneau(posts_a_revoir(h)) / capacity_per_hour))
    Retourne des creneaux {start, end, moderators_p50, moderators_p90, peak_hour, peak_value}"""
def simulate_queue(arrivals, moderators, capacity_per_hour=100, cost_per_hour=25.0, sla_target=0.95):
    """File FIFO : capacity_t = moderators_t * capacity_per_hour
    within_1h_t = max(0, min(arrivals_t, capacity_t - backlog_{t-1}))
    backlog_t = max(0, backlog_{t-1} + arrivals_t - capacity_t)
    Retourne {cost_eur, sla = sum(within_1h)/sum(arrivals), hours_below_sla, max_backlog}"""
```
Créneaux de 4 h en heure locale (ja → JST, fr → Europe/Paris, en → UTC). Hypothèses affichées et modifiables : 25 €/h, 100 posts revus/h, SLA 95 %. Exemple de contrôle : P50 = 450, P90 = 650, réel = 620 ⇒ P50 donne 5 modérateurs (SLA ≈ 81 % cette heure), P90 donne 7, surcoût 50 €. 2–3 tests unitaires.
**Étape 6 — Agents + Langfuse + évaluation + stockage** (voir §7).
**Étape 7 — Interface minimale** : de préférence un terminal ou Streamlit simple avec graphique (historique + P50 + bande P10–P90), proposition, boutons Valider / Modifier / Refuser. Ne pas afficher de vrais posts agressifs. LibreChat (chat prêt à l'emploi branché à ClickHouse et Langfuse) est une option.
**Étape 8 — Rendu avant 16:00** : README (ce qui est nouveau / préparé avant), dépôt Git (jamais `.env`), **vidéo de démo courte**, lien Langfuse.

---

## 9. Coupes possibles (dans cet ordre) et ce qu'il ne faut jamais couper
1. `fr` (démo sur `ja` + `en`). 2. Origines du backtest : 12 → 4. 3. Bouton « Modifier ». 4. Streamlit → terminal ou LibreChat. 5. Outil `get_examples`. 6. Séries supplémentaires.
**Jamais** : Timestral, Mistral Large 4, ClickHouse avec `forecasts` et `agent_runs` remplies, Langfuse (trace + au moins un score + coût par run), un backtest honnête, la porte humaine, **au moins 2 sous-agents avec des rôles clairs**, la soumission avant 16:00.
Plan B si Timestral ne marche pas : prendre un jeu de données du kit et garder le schéma prévoir → décider.

---

## 10. Démo de 5 minutes (modèle des slides)
1. Un déclencheur : « planning pour les 72 h après le 3 juin ». 2. Le plan de l'orchestrateur et quel agent fait quoi. 3. La requête SQL et l'appel Timestral qui ont produit les chiffres. 4. **La décision avec sa fourchette** : « 7 modérateurs pour couvrir le scénario haut, ou 5 au médian ». 5. **La trace Langfuse de ce run exact**, avec latence et coût. Puis : le tableau du backtest (coût et SLA contre le planning naïf, uniquement si les chiffres le confirment), la contrainte humaine « seulement 2 modérateurs japonais », la limite assumée de `flagged_posts` et la précision mesurée. Éthique : volumes agrégés, exemples anonymisés, la machine propose et l'humain décide.
Questions probables : pourquoi P90 ? que mesure `flagged_posts` ? y a-t-il de la fuite de données ? pourquoi votre erreur moyenne n'est-elle pas meilleure que la naïve ?

---

## 11. Environnement déjà prêt, et ce qui reste à faire
- Prêt : `~/hackathon-ahead-of-time` (Python 3.12, `.venv`, paquets), `.env` avec `CH_HOST`, `CH_PASSWORD`, `LANGFUSE_*` (clés validées), ClickHouse Cloud (connexion testée), `series_hourly.csv`, `extract.py`, `lexicons/`, `schema.sql`, `init_db.py`.
- **Pas encore fait** : télécharger Timestral (837 Mo, `github.com/mistralai/timestral`), rejoindre le Discord et récupérer crédits Mistral + resource pack, renseigner `MISTRAL_API_KEY` dans `.env`, vérifier les 400 $ de crédits ClickHouse, créer le dépôt Git.
- Questions à poser sur place : soumission à 16:00 (slides) ou 17:00 (mail) ? Participation seule autorisée ? Que signifie le « holdout » noté au jugement pour la piste ouverte ? Comment appeler Timestral (SQL ou Python) ? Le modèle de modération Mistral est-il accessible par l'API ?
