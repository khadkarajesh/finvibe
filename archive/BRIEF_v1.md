# Brief projet — Hackathon Mistral × ClickHouse « Ahead of Time » (forecast, then prescribe)

> À coller en tout premier message à ton LLM assistant le jour J (samedi 5 décembre 2026).
> Ensuite, colle-lui la doc du starter kit (Timestral, accès ClickHouse Cloud, modèle Mistral) dès que tu l'as.

---

## 0. Ton rôle (pour le LLM)

Tu es mon binôme technique pendant un hackathon de 7 heures (code de 10:00 à 17:00, soumission obligatoire à 17:00, pitch devant le jury à partir de 18:00). Je travaille seule ou en petite équipe (décidé à 9:45).
Mon profil : chercheuse en NLP multilingue (cyberharcèlement) à l'Université de Tokyo, je lis japonais, chinois, anglais, français ; à l'aise avec les LLM et l'orchestration d'agents ; **débutante en SQL, en backend et en séries temporelles**. Je comprends les concepts (fuite de données, quantiles P10/P50/P90, backtest, boucle d'agent) mais je veux que tu écrives le code.

Règles de travail :
- Donne-moi du code **complet, copiable, qui tourne**, en **Python 3.12**, **un fichier à la fois**.
- Va au plus simple qui marche. Pas d'architecture superflue, pas de Docker, pas de framework d'agents lourd : boucle d'agent écrite à la main avec le SDK `mistralai`.
- **Ne jamais inventer** une API ou un nom de modèle. Quand une info dépend du starter kit (nom du modèle, fonction Timestral, connexion ClickHouse) ou de la version d'un SDK, **demande-la-moi**. Versions installées : `mistralai 3.11.0`, `langfuse 5.3.0`, `clickhouse-connect 1.14.0`, `streamlit 1.68.0`, `plotly 7.2.0`, `pandas 3.1.2`. Vérifie la syntaxe de ces versions avant d'écrire du code, ou dis-moi de coller la doc.
- Après chaque étape, dis-moi **comment vérifier** qu'elle marche (une commande, un résultat attendu).
- **Montre-moi toujours les chiffres** (nombre de lignes, min/max, trous) au lieu de me dire « c'est propre ».
- Si on prend du retard sur le planning (§8), propose-moi quoi couper (§7).
- Crédits Mistral limités (40 $) : teste toujours sur un petit échantillon et estime le coût avant de lancer une grande boucle d'appels.

---

## 1. Environnement déjà prêt (ne pas refaire)

- Dossier de projet : `~/hackathon-ahead-of-time` (Python 3.12, `.venv` avec tous les paquets installés : mistralai, clickhouse-connect, langfuse, pandas, python-dotenv, streamlit, plotly).
- Fichier `.env` (chargé avec `python-dotenv`) : `CH_HOST`, `CH_PASSWORD`, `MISTRAL_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` (https://cloud.langfuse.com, région EU).
- ClickHouse Cloud : service créé et connexion testée (port 8443, utilisateur `default`, `secure=True`, via `clickhouse_connect.get_client`). Aucune table n'est encore créée.
- Langfuse : `get_client().auth_check()` renvoie `True`.
- Scripts : `extract.py` (extraction depuis le playground public, testée sur 1 jour) et `lexicons/ja.txt`, `en.txt`, `fr.txt` (listes de départ, relues par moi).
- `series_hourly.csv` est **déjà extrait** (3 024 lignes = 42 jours × 24 h × 3 langues ; blocs en cache dans `cache/`). Voir §4 pour les contrôles déjà faits.

---

## 2. Règles du hackathon (contraintes non négociables)

1. Construire sur **Timestral** (prévision), **Mistral Large 4** (LLM), **ClickHouse** (données), **Langfuse** (traçage). Le reste est libre.
2. **Timestral fait la prévision, les agents décident** quoi en faire.
3. **Chaque exécution d'agent est tracée dans Langfuse.**
4. Montrer **un backtest sur des données que le modèle n'a jamais vues**.
5. **Rien ne touche le monde réel sans qu'un humain dise oui.**

Le jury est composé d'experts IA et techniques de Mistral et ClickHouse. Les critères exacts seront annoncés au briefing de 9:30 (je te les donnerai).

---

## 3. Le projet en une phrase

**Planificateur de modération multilingue** : prévoir, langue par langue, les vagues de posts agressifs sur Bluesky dans les 72 heures, et en déduire un planning de modérateurs (combien, quelle langue, quel créneau) qu'un responsable Trust & Safety valide avant application.

- **Forecast** : Timestral prévoit le volume horaire de posts signalés par langue (ja / en, et fr si le volume le permet).
- **Prescribe** : un agent Mistral Large 4 transforme la prévision en planning justifié, dimensionné par défaut sur le scénario haut (P90).
- **Humain** : valide / modifie / refuse dans une interface Streamlit. Seul un « oui » enregistre le planning.
- **Preuve** : backtest de la **décision** (heures en sous-effectif, coût, SLA) contre des plannings naïfs.

**Cadrage business** : problème de **planification des ressources sous incertitude** pour une équipe Trust & Safety. Résultats exprimés en :
- **coût** en € (heures-modérateur payées) ;
- **niveau de service (SLA)** : % de posts à revoir traités en moins d'1 heure (objectif 95 %) ;
- **risque** : heures où le SLA n'est pas tenu (exposition des victimes, risque réglementaire DSA).
Message : « Mistral détecte, notre agent dit combien de personnes mobiliser, et quand. Le même schéma s'applique à tout service qui doit dimensionner une équipe face à une charge variable. »

---

## 4. Données

### Source
Playground public ClickHouse `sql-clickhouse.clickhouse.com` (utilisateur `demo`, mot de passe vide, port 443, secure), table `bluesky.bluesky` (firehose Bluesky, JSON).
- ⚠️ Le compte `demo` **tronque silencieusement** toute requête qui lit plus d'un milliard de lignes. → Toujours extraire **jour par jour** (~1-5 s/jour). `extract.py` le fait déjà.
- ~4 M posts/jour (en ≫ ja ≫ fr).
- Le dernier jour disponible (12 juin 2025) est partiel : l'exclure.

### Fenêtre retenue : 6 semaines
- **Données : du 2025-05-01 au 2025-06-11 inclus** (42 jours, 1 008 heures par langue attendues).
- **Contexte du modèle** : du 2025-05-01 au 2025-05-28 (4 semaines = 672 heures).
- **Période de test** (jamais vue au départ) : du 2025-05-29 au 2025-06-11.
- **Origines du backtest** : une par jour à 23:00 UTC, du **2025-05-28 au 2025-06-08** (12 origines), chacune prévoit 72 h. Chaque prévision n'utilise que des données antérieures à son origine.

### Schéma de la série (`series_hourly.csv`)
| colonne | type | description |
|---|---|---|
| `hour` | DateTime (UTC) | début de l'heure |
| `lang` | String | `ja` / `en` / `fr` |
| `total_posts` | UInt64 | posts publiés dans cette langue |
| `flagged_posts` | UInt64 | posts qui matchent le lexique |

### Ce que je sais déjà (extraction réelle faite, `series_hourly.csv`, 3 024 lignes)
- Complétude : **1 008 heures par langue, 0 heure manquante, 0 doublon, 0 valeur manquante**.
- `en` : ~1 117 posts signalés/heure en moyenne (min 346, max 2 579), 0 anomalie. `ja` : ~146/heure (min 19, max 881), 1 anomalie à examiner.
- **`fr` (lexique élargi à 68 termes, extraction refaite)** : ~22 posts signalés/heure en moyenne (min 0, max 87), 5 heures à zéro, 403 heures sur 1 008 sous 20, 15 « anomalies » (surtout du bruit de petits nombres). **En tranches de 4 h : ~90 posts par tranche, seulement 8 tranches sur 252 sous 20** → utilisable en agrégation 4 h ; l'horaire reste bruité. Précision du lexique `fr` à mesurer à l'étape 2 (l'élargissement a pu la dégrader). Lexique figé avant la période de test.
- **Tendance** : sur janvier → mai, le volume total Bluesky baissait (≈ 234 k → 168 k posts/heure), mais **sur notre fenêtre (mai–juin) il est stable** (≈ 22 M posts/semaine toutes langues ; ≈ 180 k posts signalés/semaine en `en`, ≈ 24 k en `ja`, ≈ 3,7 k en `fr` après élargissement du lexique, sur les semaines complètes). L'hypothèse « la méthode naïve surestime à cause d'une tendance baissière » est donc **peu probable sur cette fenêtre** : à vérifier dans le backtest, sans présumer du résultat.
- Les lexiques sont des indicateurs approchés : `flagged_posts` mesure des mots, pas du harcèlement ciblé. D'où l'étape 2.

### Contrôles qualité à faire (et à me montrer en chiffres, par langue)
1. **Trous** : 1 008 heures attendues par langue. Lister les heures manquantes.
2. **Anomalies** : valeurs > 3× ou < ⅓ de la normale pour la même heure de la semaine.
3. **Tendance** : comparer les semaines entre elles.
4. **Petits nombres** : moyenne par heure < ~20 → agréger.
Dire explicitement comment les trous et anomalies sont traités (interpolation, lissage).

---

## 5. Architecture

```
series_hourly.csv ──► ① ClickHouse Cloud
                         tables : series_hourly, forecasts, staffing_plans, lexicon_precision
                              │
                              ▼
                      ② Timestral (via starter kit) ──► table forecasts (P10/P50/P90)
                              │
                              ▼
                      ③ compute_staffing() en Python (déterministe)
                              │
                              ▼
                      ④ Agent Mistral Large 4 (function calling)
                         outils : get_forecast, get_precision, compute_staffing, evaluate_plan, get_examples
                              │   ◄── tracé dans Langfuse (trace + spans + score humain)
                              ▼
                      ⑤ Streamlit : graphique + proposition + [Valider] [Modifier] [Refuser]
                              │ seulement si « Valider »
                              ▼
                         INSERT dans staffing_plans (status = 'approved')
```

Principe : **le LLM comprend, décide, explique ; les outils déterministes comptent et calculent.**
- SQL compte, Timestral prévoit, Python calcule le nombre de modérateurs (pas le LLM).
- Mistral Large 4 : (a) mesure la qualité du lexique sur un échantillon, (b) orchestre les outils, arbitre l'incertitude, rédige la proposition, réagit aux retours humains.
- **L'agent n'a aucun outil qui écrit** : seul le bouton « Valider » de l'interface écrit dans `staffing_plans`.

---

## 6. Étapes détaillées

### Étape 1 — Charger les données (10:00–10:30)
- `series_hourly.csv` existe déjà. Créer la table :
  ```sql
  CREATE TABLE series_hourly (
      hour DateTime('UTC'), lang LowCardinality(String),
      total_posts UInt64, flagged_posts UInt64
  ) ENGINE = MergeTree ORDER BY (lang, hour);
  ```
- Insérer le CSV avec `clickhouse-connect` (`client.insert_df`).
- **Vérif** : `SELECT lang, count(), min(hour), max(hour), sum(flagged_posts) FROM series_hourly GROUP BY lang` → ~1 008 lignes par langue, du 2025-05-01 au 2025-06-11. Appliquer les contrôles qualité du §4.

### Étape 2 — Précision du lexique avec Mistral (en parallèle de l'étape 3)
- Échantillon de contrôle : tirer au hasard des posts signalés **antérieurs au 2025-05-16**, par langue, **anonymisés** (pas d'identifiant, `@mentions` → `@user`). **Commencer par 50 posts par langue** et estimer le coût avant d'en faire plus.
- Pour chaque post, appeler Mistral Large 4 en sortie JSON :
  `{"label": "targeted_harassment | untargeted_insult | not_harmful", "target": "person | group | none", "confidence": 0.0}`
- `precision[lang]` = part classée `targeted_harassment`. Je vérifie à la main ~30 posts par langue pour un taux d'accord humain/LLM.
- Sauver dans `lexicon_precision(lang, precision, n, human_agreement)`. Chaque appel est tracé dans Langfuse.

### Étape 3 — Prévision Timestral (10:30–11:30)
- Interface du starter kit : **me la demander**.
- Paramètres : fréquence horaire, horizon **72 h**, contexte **4 semaines (672 points)**, quantiles **P10 / P50 / P90**, cible `flagged_posts` par langue.
- Table :
  ```sql
  CREATE TABLE forecasts (
      run_id String, origin DateTime('UTC'), lang LowCardinality(String),
      hour DateTime('UTC'), p10 Float64, p50 Float64, p90 Float64
  ) ENGINE = MergeTree ORDER BY (run_id, lang, hour);
  ```
- **Vérif** : graphique historique + P50 + bande P10–P90 pour `ja`, origine au 2025-05-28 23:00 UTC.

### Étape 4 — Backtest (11:30–12:30)
- Origines glissantes : une prévision de 72 h chaque jour du 28 mai au 8 juin (12 origines × langues). Aucune donnée postérieure à l'origine.
- **Baselines** : (a) naïve saisonnière = même heure la semaine précédente (lag 168 h) ; (b) moyenne de la même heure sur les 4 semaines précédentes.
- **Métriques de prévision** : MAE et MAPE par langue ; couverture de la bande P10–P90 (attendu ≈ 80 %).
- **Métriques de décision (le cœur du pitch)** : pour chaque créneau de 4 h, comparer les modérateurs planifiés (via `compute_staffing` sur chaque méthode) aux modérateurs réellement nécessaires (via `compute_staffing` sur le réel) :
  - heures en sous-effectif = Σ max(0, nécessaires − planifiés) × 4
  - heures-modérateur gaspillées = Σ max(0, planifiés − nécessaires) × 4
- **Métriques business** (via `simulate_queue` sur le volume **réel**) : coût total (€), SLA (% traité < 1 h), heures hors SLA, coût par point de SLA gagné vs la baseline naïve.
- **Tableau final** : lignes = {Naïve, Moyenne, Timestral P50, Timestral P90} ; colonnes = {MAE, sous-effectif, gaspillage, coût €, SLA %, heures hors SLA}.
- Résultat présenté **honnêtement**, même s'il est moins bon qu'espéré. Ne pas conclure sans les chiffres.

### Étape 5 — Calcul du planning (13:00–13:20)
```python
def compute_staffing(forecast_rows, precision, capacity_per_hour=100, shift_hours=4, min_staff=1):
    """
    forecast_rows : liste de dicts {hour, p50, p90} pour une langue.
    posts_a_revoir(h) = valeur_prevue(h) * precision[lang]
    moderateurs(creneau) = max(min_staff, ceil(max_h_dans_creneau(posts_a_revoir(h)) / capacity_per_hour))
    Retourne : liste de creneaux {start, end, moderators_p50, moderators_p90, peak_hour, peak_value}
    """
```
- Créneaux de 4 h alignés sur l'heure **locale** (ja → JST, fr → Europe/Paris, en → UTC), affichage en heure locale.
- `capacity_per_hour` et `shift_hours` sont des hypothèses **paramétrables et affichées**.
```python
def simulate_queue(arrivals, moderators, capacity_per_hour=100, cost_per_hour=25.0, sla_target=0.95):
    """
    File FIFO : chaque heure, la capacité traite d'abord l'arriéré, puis les nouveaux posts.
      capacity_t = moderators_t * capacity_per_hour
      within_1h_t = max(0, min(arrivals_t, capacity_t - backlog_{t-1}))
      backlog_t   = max(0, backlog_{t-1} + arrivals_t - capacity_t)
    Retourne : {cost_eur, sla = sum(within_1h) / sum(arrivals), hours_below_sla, max_backlog}
    """
```
- Hypothèses par défaut (présentées comme des hypothèses, pas des chiffres du marché) : **25 €/heure-modérateur**, **100 posts revus/heure**, **SLA cible 95 % en moins d'1 h**.
- 2–3 tests unitaires rapides (pas de pic → SLA 100 % ; pic non anticipé → arriéré ; sureffectif → coût plus élevé, SLA 100 %).
- Exemple de contrôle : prévision P50 = 450, P90 = 650, réalité = 620 ⇒ P50 donne 5 modérateurs (SLA ≈ 81 % cette heure), P90 donne 7 (OK), surcoût 50 €.

### Étape 6 — Agent Mistral Large 4 (13:20–14:45)
- Modèle : nom exact à prendre dans le starter kit (me le demander).
- Boucle d'agent manuelle : appel chat avec `tools`, exécuter les tool calls, renvoyer les résultats, répéter jusqu'à une réponse finale. **Vérifier la syntaxe du SDK `mistralai` 3.11.0** avant d'écrire le code.
- **Outils** :
  | outil | entrée | sortie |
  |---|---|---|
  | `get_forecast` | `lang`, `origin` | lignes horaires {hour, p10, p50, p90} |
  | `get_precision` | `lang` | {precision, n, human_agreement} |
  | `compute_staffing` | `lang`, `origin`, `quantile`, `capacity_per_hour`, `available_staff` (optionnel) | créneaux et modérateurs |
  | `evaluate_plan` | `lang`, `origin`, `plan`, `quantile` | `simulate_queue` sur la prévision → coût €, SLA prévu, heures hors SLA |
  | `get_examples` | `lang`, `hour_start`, `hour_end`, `k=3` | posts anonymisés (optionnel, à couper en premier) |
- **Prompt système** (à affiner) :
  > Tu es l'assistant de planification d'une équipe Trust & Safety multilingue. À partir des prévisions de volume de posts agressifs par langue, tu proposes un planning de modérateurs pour les 72 prochaines heures. Tu dois : (1) appeler les outils plutôt que calculer toi-même ; (2) dimensionner par défaut sur le scénario haut (P90), car un sous-effectif expose des victimes alors qu'un sureffectif coûte seulement des heures ; (3) signaler les créneaux où l'incertitude est forte (écart P90/P50 important) ; (4) respecter les contraintes de personnel données par l'humain et, si elles dégradent le service, chiffrer le risque restant sans jamais le minimiser ; (5) chiffrer chaque proposition avec `evaluate_plan` (coût en €, SLA prévu, heures à risque) et la comparer à l'option moins chère (P50) pour rendre l'arbitrage coût/risque explicite ; (6) répondre en français pour un responsable opérations non technique : résumé en 3 lignes (coût, SLA, principal risque), tableau par langue et créneau, justification, risques. Dis « scénario haut » plutôt que « P90 ». Tu ne déclenches aucune action : tu proposes, l'humain décide.
- **Retour humain** : « Modifier » renvoie la contrainte de l'humain à l'agent (ex. « seulement 2 modérateurs japonais samedi »). Il rappelle `compute_staffing` avec `available_staff`, puis `evaluate_plan`, et présente une nouvelle proposition chiffrée avec le risque résiduel.
- **Langfuse** (vérifier la syntaxe de la v5.3.0) : une **trace** par exécution d'agent (métadonnées : origine, langues, quantile, capacité), un **span** par appel d'outil, et la décision humaine en **score** sur la trace (`human_decision` = approved / modified / rejected).
- **Garde-fou de présentation** : le tableau affiché vient directement des sorties d'outils, pas seulement du texte du LLM.

### Étape 7 — Interface Streamlit (14:45–16:00)
- Barre latérale : origine (défaut 2025-05-28 23:00 UTC), langues, capacité par modérateur, quantile, coût horaire (€), SLA cible (%).
- Bandeau de 3 KPI : coût prévu des 72 h, SLA prévu, heures à risque, pour le planning proposé comparé au planning naïf.
- Page principale : (1) graphique Plotly par langue (historique 7 j + prévision P50 + bande P10–P90, + réel en pointillés si l'origine est dans la période de test) ; (2) bouton « Générer la proposition » ; (3) boutons **Valider / Modifier / Refuser** ; (4) **seul « Valider »** fait `INSERT INTO staffing_plans (plan_id, created_at, origin, lang, shift_start, shift_end, moderators, status, approved_at)` avec `status='approved'` ; (5) onglet « Backtest » avec le tableau de l'étape 4 ; (6) lien vers la trace Langfuse.
- Ne pas afficher de vrais posts agressifs à l'écran (extraits courts ou masqués).

### Étape 8 — Slides, démo, soumission (16:00–17:00)
Pitch de 3 minutes devant un jury technique, cadré business mais appuyé sur les chiffres :
1. **Problème** (20 s) : arbitrer entre coût et niveau de service ; les vagues sont prévisibles mais les plannings sont faits à l'aveugle.
2. **Données** (20 s) : ~4 M posts Bluesky/jour comptés en SQL dans ClickHouse avec des lexiques natifs ja/en (/fr) ; précision du lexique mesurée par Mistral et vérifiée à la main.
3. **Prévision** (30 s) : Timestral, 72 h, par langue, scénarios bas / médian / haut.
4. **Décision en direct** (60 s) : l'agent propose un planning chiffré en € et SLA → contrainte humaine → replanification avec risque résiduel → validation → enregistrement.
5. **Preuve** (30 s) : backtest sur des jours jamais vus : coût et SLA contre le planning naïf (phrase de synthèse de l'étape 4, uniquement si les chiffres la confirment).
6. **Business case** (20 s) : un slide « coût / SLA / heures hors SLA » ; qui paie (plateformes soumises au DSA, prestataires de modération) ; hypothèses (25 €/h, 100 posts/h, ajustables) ; trace Langfuse pour l'auditabilité.
Points d'éthique : volumes agrégés, aucun ciblage d'individu, exemples anonymisés, la machine propose et l'humain décide. Être prêt à répondre à : « pourquoi P90 ? », « que mesure `flagged_posts` ? », « y a-t-il de la fuite de données ? », « pourquoi votre erreur moyenne n'est-elle pas meilleure que la méthode naïve ? ».

---

## 7. Coupes possibles si retard (dans cet ordre)
1. Langue `fr` → démo sur `ja` + `en` seulement.
2. Origines glissantes → 3-4 origines au lieu de 12.
3. Bouton « Modifier » → garder seulement Valider / Refuser.
4. Streamlit → notebook avec les graphiques et l'agent en ligne de commande.
5. `get_examples` → supprimé.

**À ne jamais couper** : Timestral, Mistral Large 4, ClickHouse, trace Langfuse, un backtest, la validation humaine, les chiffres coût € / SLA.

**Plan B si Timestral ne marche pas à 13:00** : prendre un jeu de données du starter kit et garder l'idée multilingue / planification.

---

## 8. Planning (jour J)
| Heure | Étape |
|---|---|
| 09:30 | Briefing (critères du jury, ce qu'il faut soumettre, crédits Mistral) |
| 09:45 | Formation des équipes |
| 10:00–10:30 | 1. Chargement des données |
| 10:30–11:30 | 3. Timestral (+ 2. précision du lexique en parallèle) |
| 11:30–12:30 | 4. Backtest |
| 12:30–13:00 | Déjeuner |
| 13:00–13:20 | 5. `compute_staffing` / `simulate_queue` |
| 13:20–14:45 | 6. Agent + Langfuse |
| 14:45–16:00 | 7. Streamlit |
| 16:00–16:45 | 8. Slides + répétition ×2 |
| 16:45–17:00 | Soumission (hard stop 17:00) |
| 18:00– | Pitchs devant le jury |
