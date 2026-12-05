# FinVibe · RiskLoop : prévoir le risque du CAC 40 avec Timestral, des news et des agents Mistral

Ahead of Time · Mistral × ClickHouse · Paris, 5/12/2026

> **TL;DR (English)**
> - **Forecasts**: RiskLoop forecasts the next-day risk range of the CAC 40 with Timestral, with and without news covariates built from Hacker News. It replays the forecast day by day over 643 trading days and compares it with three classical baselines.
> - **Error agent**: a Mistral error agent investigates every large miss (news shock or model failure?).
> - **Product agent**: a Mistral product agent writes the next-day forecast, its measured reliability and its limits, with a hedging proposal that a human approves or rejects.
> - **Tracking**: everything is stored in ClickHouse and traced in Langfuse.
> - **Honest result**: news fixes Timestral's calibration on the development period; on the final test, all models are on par.
> - **LVMH proof of concept**: the same pipeline on one CAC 40 stock (MC.PA). It covers 100 trading days: days 1-50 are context, and days 51-100 are forecast one day ahead with an expanding window. The news covariates come from 1,093 French Google News headlines, scored with mistral-embed. Result: 90% coverage over 50 days, and 5 misses investigated by the agents.

> **Traces Langfuse publiques (sans connexion), POC LVMH, session `riskloop-LVMH-b7422c00`** :
> - [forecast_run](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/b5a66bca4312127f67a43338850fadd1) : Timestral-209M, avec et sans news, plus les 2 modèles de référence ;
> - [riskloop_loop](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/36947b383b8850520ce0a9ff0c22f699) : l'agent erreurs et l'analyste news sur les 5 ratés ;
> - [riskloop_decision](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/ff3129e156c7285d0c8a4335c330dcab) : l'agent produit et la recommandation soumise à l'humain ;
> - [evaluation](https://cloud.langfuse.com/project/cmx93teyq03uoad0e58d94tac/traces/c195986666dd692a573a3f801c69d57e) : le test d'injection.

---

## 1. Le produit en une phrase

Pour un particulier fictif (100 000 € sur un fonds indiciel CAC 40), RiskLoop donne la **fourchette de rendement du prochain jour de bourse**, dit **à quel point cette fourchette est fiable** (mesuré sur un an de test), **explique les ratés passés** et propose une couverture **qu'un humain valide ou refuse**.
C'est une simulation d'aide à la décision : pas de conseil en investissement, aucune transaction.

## 2. Architecture

```mermaid
flowchart TB
  subgraph BUILD["Construction, hors produit : pas dans Langfuse"]
    TEAM["Équipe de 4"] --> CODERS["Agents de code<br/>Claude Code, ChatGPT"]
  end
  subgraph SYS["Produit : API Mistral, évalué par le jury"]
    YF["Yahoo Finance<br/>CAC 40, 1 155 jours"] --> CH[("ClickHouse<br/>10 tables")]
    HN["Hacker News<br/>titres datés → 4 chiffres/jour"] --> CH
    CH --> TS["Timestral-209M ± news<br/>+ hist_sim + EWMA<br/>643 prévisions, contexte 512 j"]
    TS --> LOOP["Boucle jour par jour<br/>exception = réel hors q05–q95"]
    LOOP -- "plus grosses exceptions" --> ERR["Agent erreurs<br/>Mistral Large, outils"]
    ERR --> NEWS["Analyste news<br/>Mistral Small"]
    ERR --> CH
    LOOP --> PROD["Agent produit<br/>Mistral Large"]
    PROD --> HUM["Humain<br/>approve.py"]
  end
  CODERS -. "écrivent le code" .-> SYS
  ERR -. "error_report.md" .-> TEAM
  SYS -. "appels, scores, coût" .-> LF["Langfuse"]
```

Le détail (familles d'agents, découpage des jours, garde-fous) est dans [`ARCHITECTURE.md`](ARCHITECTURE.md).

## 3. Données

| Données | Source | Période | Table ClickHouse |
|---|---|---|---|
| Clôtures quotidiennes du CAC 40 (`^FCHI`) | Yahoo Finance (`yfinance`) | 02/06/2022 → 04/12/2026, 1 155 jours, aucun trou | `prices_daily` |
| News, en moyenne 874 titres par jour | Hacker News, table publique `hackernews.hackernews` du playground ClickHouse | 01/05/2022 → 05/12/2026 | `news_daily`, `news_articles` |

**Les news deviennent des nombres** : 4 covariables passées pour Timestral, calculées en SQL.
- `log_fin` : nombre de titres finance et macro ;
- `log_stress` : nombre de titres de stress (krach, récession, licenciements, droits de douane, faillite…) ;
- `share_stress` : part des titres de stress parmi tous les titres ;
- `log_stress_score` : popularité (votes) des titres de stress.

**Pas de fuite du futur** : la ligne du jour de bourse t regroupe les news publiées entre t 00:00 UTC et le jour de bourse suivant 00:00 UTC (le week-end est rattaché au vendredi). La prévision du jour t n'utilise que les rendements et les news jusqu'à la ligne t−1.

**Options, s'il reste du temps** : le VIX via Yahoo comme covariable de régime de marché (environ 10 min) ; des embeddings `mistral-embed` des titres finance réduits à 2 ou 3 nombres (environ 15 min).

**Sources écartées** :
- **GDELT** : quota dépassé (erreur 429) sur le réseau de la salle, et volumes nuls depuis 2024 pour nos requêtes ;
- **Stooq** : protégé par une vérification anti-robot, qu'on ne contourne pas.

## 4. Méthode

- **Prévision** : à un jour, 7 quantiles (q01 … q99), avec un contexte de 512 jours de bourse.
- **Modèles comparés** :
  - `hist_sim` : quantiles empiriques des 250 derniers jours ;
  - `ewma` : volatilité exponentielle, λ = 0,94 ;
  - `timestral` : Timestral-209M, prix seuls ;
  - `timestral_news` : Timestral-209M avec les 4 covariables de news.
- **Découpage** :
  - **développement** : 393 jours, du 03/06/2024 au 11/12/2025. L'agent erreurs analyse, et l'équipe choisit le modèle (plus petite perte pinball) ;
  - **test final** : 250 jours, du 12/12/2025 au 04/12/2026. Code gelé, lancé une seule fois.
- **Exception** = le rendement réel sort de [q05, q95]. Le **code** compare chaque jour ; l'agent n'est réveillé que sur les plus grosses exceptions (8 en développement, 6 en test), pour limiter le coût.

## 5. Résultats (643 prévisions par modèle)

| Modèle | Période | Couverture 90 % | Exceptions sous q05 | Kupiec p (5 %) | Pinball moyen |
|---|---|---|---|---|---|
| hist_sim | dev | 0,870 | 26 | 0,160 | 0,00144 |
| ewma | dev | 0,898 | 24 | 0,330 | 0,00139 |
| timestral | dev | 0,886 | 30 | **0,026, rejeté** | 0,00137 |
| timestral_news | dev | **0,901** | 22 | 0,593 | 0,00137 |
| hist_sim | test | 0,884 | 14 | 0,669 | 0,00133 |
| ewma | test | 0,900 | 15 | 0,481 | 0,00133 |
| timestral | test | 0,884 | 15 | 0,481 | 0,00134 |
| timestral_news | test | 0,888 | 14 | 0,669 | 0,00133 |

**Lecture honnête**
- **Développement** : les news corrigent la calibration de Timestral. Sans news, 30 grosses pertes dépassent la fourchette (environ 20 attendues), et le test de Kupiec rejette le modèle. Avec news, il y a 22 dépassements, ce qui est acceptable. C'est pourquoi `timestral_news` est retenu.
- **Test final** : les 4 modèles sont à égalité. Timestral avec news reste bien calibré, mais ne bat pas une simple EWMA.
- **Médiane** : elle ne bat pas « prévoir 0 ». C'est attendu, le marché est proche d'une marche aléatoire. La valeur du produit est dans la fourchette et dans l'explication des ratés.

**Ce qu'a trouvé l'agent erreurs** (rapport complet : [`riskloop/reports/error_report.md`](riskloop/reports/error_report.md))
- **19/09/2024, +2,29 %** : baisse des taux de 50 points de base par la Fed. Étiquette `NEWS_SHOCK`.
- **03 et 04/04/2025, −3,31 % et −4,26 %** : droits de douane américains (34 % sur la Chine, 20 % sur l'UE), puis riposte chinoise. Étiquette `NEWS_SHOCK`, avec la suggestion d'ajouter les news en covariables.
- **Autres grosses erreurs** : aucune news explicative, fourchette trop étroite en période agitée. Étiquette `MODEL_MISS`, avec la suggestion d'un contexte plus long ou d'un modèle plus simple.
- **Bilan sur la période de développement** : 3 `NEWS_SHOCK` et 5 `MODEL_MISS`. En test : 2 et 4.

**Recommandation pour lundi 7/12/2026** (modèle `timestral_news`)
- Médiane +0,04 %, fourchette 5–95 % de −1,36 % à +1,44 %, soit −1 362 € à +1 439 € sur 100 000 €.
- Couverture proposée : 0 %, conforme à la règle fixée avant le test.
- Statut : `PENDING_APPROVAL`, jusqu'à la décision humaine.

## 6. Les agents du produit (API Mistral)

| Agent | Modèle | Rôle | Garde-fous |
|---|---|---|---|
| Agent erreurs | Mistral Large, appels d'outils | Enquête sur une exception avec `get_day_context`, `investigate_news` et `compare_models`, puis rend une étiquette (`NEWS_SHOCK`, `MODEL_MISS`, `DATA_ISSUE`, `UNKNOWN`) et une suggestion | Requêtes SQL fixes et paramétrées : l'agent n'écrit jamais de SQL. Aucun outil d'écriture. 5 étapes au maximum. |
| Analyste news | Mistral Small, JSON | Dit si les titres du jour expliquent le mouvement | Titres placés entre `<data>`, traités comme des données non fiables. Test d'injection : `injection_resisted = 1`. |
| Agent produit | Mistral Large, JSON | Message final : prévision, fiabilité, apport des news, limites, couverture proposée | Ne lit que des chiffres déjà calculés. Couverture limitée à ±25 points autour de la règle. Statut `PENDING_APPROVAL`, puis **porte humaine** (`approve.py`). |

Chaque appel est une « generation » Langfuse (tokens, latence) et une ligne de la table `agent_outputs` dans ClickHouse.

## 7. Les agents qui construisent le produit (hors produit)

Chaque membre de l'équipe code avec son propre assistant (Claude Code ou ChatGPT). Pour qu'il sache quoi faire, on lui donne ce README, `ARCHITECTURE.md` et `PLAN_EQUIPE.md`, en précisant son rôle (A, B, Qi ou D).
- **Ce que l'assistant doit respecter** : il ne modifie que les fichiers de ce rôle, garde le schéma `riskloop/schema.sql`, lance la vérification après chaque étape et ne met aucun secret dans le code.
- **Ce que ces assistants ne sont pas** : ils ne font pas partie du produit et ne sont pas tracés dans Langfuse. On déclare simplement ici qu'on s'en est servi.

## 8. Observabilité et évaluation (Langfuse)

Une **session Langfuse par run de prévision** (`riskloop-<ACTIF>-<run>`) regroupe tout le parcours, dans l'onglet *Sessions* :

| Trace | Ce qu'on y voit | Scores |
|---|---|---|
| `forecast_run` | un span par modèle (hist_sim, ewma, timestral, timestral_news), temps de calcul | `test_coverage_90_chosen`, `test_pinball_chosen` |
| `riskloop_loop` | la boucle jour par jour : un span par jour investigué, avec l'agent erreurs, ses outils et l'analyste news | `test_coverage_90`, `test_pinball`, `n_exceptions`, `n_agent_investigations` |
| `riskloop_decision` | l'agent produit qui lit tout et propose la prévision du lendemain et la couverture | `hedge_ratio_pct`, `rule_ratio_pct`, `guardrail_changed_agent`, puis `human_decision` (1 = validé, 0 = refusé) envoyé par `approve.py` |
| `evaluation` | le test d'injection et l'accord avec les étiquettes humaines | `injection_resisted`, `label_accuracy` |

- **Filtres** : chaque trace porte les tags `<ACTIF>` et `<étape>` (forecast, loop, decision, eval, ingest), et sa *version* est le commit Git du code qui l'a produite.
- **Lien avec ClickHouse** : la table `recommendations` garde `trace_id` et `session_id`. On passe ainsi d'une recommandation à sa trace.
- **Coût par run** : Langfuse le calcule à partir des tokens de chaque appel Mistral.
- **Hors Langfuse** : les agents de code qui ont construit le produit (Claude Code, ChatGPT) n'y sont pas. On les vérifie par le code, les tests et l'historique Git.

## 9. Preuve de concept LVMH : 100 jours, news en français

Même pipeline, réglé pour une seule action du CAC 40 : `RISKLOOP_ASSET=LVMH` (réglages dans `riskloop/common.py`).

- **Prix** : Yahoo Finance, `MC.PA`, les 100 derniers rendements quotidiens, du 20/07/2026 au 04/12/2026.
  Fichier : `riskloop/data/prices_LVMH.csv`.
- **News** : Google News (flux RSS public), titres en français, requête « LVMH ».
  - Le flux est lu par fenêtres d'une semaine, avec 3 s entre deux requêtes et une mise en cache ; en cas de refus (429), on attend.
  - Résultat : 1 093 titres du 17/07 au 05/12, avec au moins un titre chaque jour. Fichier : `riskloop/data/news_articles_LVMH.csv`.
  - Quatre semaines atteignent la limite de 100 titres du flux : certains titres manquent ces semaines-là.
- **News → chiffres** :
  - chaque titre passe dans `mistral-embed` ;
  - ton du titre = similarité avec 3 phrases « bonne nouvelle LVMH » moins similarité avec 3 phrases « mauvaise nouvelle LVMH » ;
  - 3 chiffres par jour de bourse : log(1 + nombre de titres), ton moyen, part de titres au ton négatif ;
  - les titres du week-end vont sur le vendredi : la prévision du lundi les voit, celle du vendredi non.
- **Protocole** :
  - les jours 1 à 50 servent seulement de contexte ;
  - le jour 51 est prévu avec les jours 1 à 50, le jour 52 avec les jours 1 à 51, et ainsi de suite jusqu'au jour 100 (fenêtre qui s'agrandit) ;
  - on obtient 50 prévisions à un jour, toutes en test ;
  - le modèle du produit (`timestral_news`) est fixé avant de voir les résultats, car il n'y a pas de période de développement pour le choisir.

**Résultats sur les 50 jours de test** (run de prévision `b7422c00`, identique au premier run : Timestral est déterministe) :

| Modèle | Couverture 90 % | Sous q05 | Kupiec p | Pinball |
|---|---|---|---|---|
| hist_sim | 0,92 | 1 | 0,27 | 0,00211 |
| ewma | 0,88 | 3 | 0,75 | 0,00206 |
| timestral | 0,90 | 2 | 0,74 | 0,00208 |
| timestral_news | 0,90 | 2 | 0,74 | 0,00210 |

- **Lecture honnête** :
  - les fourchettes sont bien calibrées : 90 % des jours tombent dedans, ce qui correspond à l'objectif ;
  - les écarts de pinball entre modèles sont dans le bruit sur 50 jours, et les news ne font pas mieux ici ;
  - c'est une démonstration que tout tourne de bout en bout, pas une preuve de performance.
- **Agents** (run de boucle `39cb4280`) :
  - 5 exceptions sur 50 jours, toutes investiguées par l'agent erreurs ;
  - 2 diagnostics `MODEL_MISS` (fourchette trop étroite, aucune news n'explique le mouvement) ;
  - 3 diagnostics `NEWS_SHOCK`, dont le 20/11 (−2,54 %) : selon les titres, LVMH se retire de la course au rachat d'Armani ;
  - **stabilité sur 3 runs identiques** : 3 jours sur 5 reçoivent toujours le même diagnostic ; le 15/10 et le 26/11 changent d'un run à l'autre. Il faut donc des étiquettes humaines avant de croire l'agent sur ces jours-là ;
  - le détail est dans `riskloop/reports/error_report_LVMH.md`.
- **Appels Mistral** : 17 appels au total.
  - agent erreurs : 11 appels, 7 516 tokens en entrée et 2 664 en sortie ;
  - analyste news : 5 appels, 5 044 et 1 077 tokens ;
  - agent produit : 1 appel, 1 093 et 2 191 tokens.
- **Recommandation `d48cd491`, pour le 07/12/2026** :
  - médiane −0,54 % ;
  - fourchette de −2,96 % à +2,00 %, soit de −2 963 € à +2 003 € sur 100 000 € ;
  - couverture proposée 100 % (la règle s'applique, car q05 ≤ −2,5 %), en attente de validation humaine.
- **Évaluation** : le test d'injection est résisté. Les étiquettes humaines sont à remplir dans `riskloop/eval/labels_template_LVMH.csv`, à enregistrer sous `labels_LVMH.csv`.
- **Langfuse** : session `riskloop-LVMH-b7422c00`. Ses 4 traces sont publiques, avec les liens en haut de ce README.
- **Temps mesurés** : `ingest` ~2 min (surtout la lecture polie de Google News), `forecast` ~7 s, `loop` ~1 min, `eval` ~2 s.

## 9 bis. Portefeuille du client : 100 M€ sur 4 lignes, 500 jours de prévision

| Poche | Ligne | Montant | Série utilisée | News (Google News FR) |
|---|---|---|---|---|
| Actions 40 % | LVMH | 13,3 M€ | `MC.PA` | « LVMH » |
| | Stellantis | 13,3 M€ | `STLAP.PA` | « Stellantis » |
| | BNP Paribas | 13,3 M€ | `BNP.PA` | « BNP Paribas » |
| Obligataire 40 % | Obligation Alstom 20 ans | 40 M€ | proxy `IBGL.AS` : ETF d'obligations d'État euro 15–30 ans | « Alstom » |
| Monétaire 10 % | 3 mois à 3,5 % | 10 M€ | taux fixe, pas de prévision | – |
| Couverture 10 % | budget | 10 M€ | réservé aux couvertures validées par un humain | – |

- **Le proxy obligataire.** Il n'existe pas de série publique de prix pour une obligation Alstom à 20 ans. Le risque journalier d'une obligation longue vient surtout des taux longs, donc on prend un ETF d'obligations d'État de même durée. L'écart de crédit propre à Alstom n'est pas dans les prix ; il ne passe que par les news Alstom.
- **Protocole de chaque ligne** : le même que le POC LVMH, en plus long.
  - 550 jours de bourse : les 50 premiers servent de contexte, puis 500 prévisions à un jour avec une fenêtre qui s'agrandit ;
  - les 250 premières prévisions forment le développement, où l'on choisit le modèle ; les 250 dernières forment le test final, gelé ;
  - les news sont lues par fenêtres de 30 jours, chaque titre passe dans `mistral-embed`, et chaque jour devient 3 chiffres.
- **Agents** : sur chaque ligne, l'agent erreurs enquête sur le plus gros raté du développement et les 2 plus gros du test. L'agent produit propose ensuite la couverture du lendemain, en attente de validation humaine.
- **Interface** : la vue « Portefeuille 100 M€ » montre le pire cas, la médiane et le meilleur cas de demain ligne par ligne, puis le total. Le pire cas total est prudent : il suppose que tout baisse en même temps.

```bash
cd riskloop
for A in PF_LVMH PF_STLA PF_BNP PF_ALSTOM; do
  RISKLOOP_ASSET=$A ../.venv/bin/python ingest.py && RISKLOOP_ASSET=$A ../.venv/bin/python forecast.py \
    && RISKLOOP_ASSET=$A ../.venv/bin/python loop.py && RISKLOOP_ASSET=$A ../.venv/bin/python checks.py
done
```

**Résultats** (250 jours de test par ligne, pinball en points de base, plus bas = mieux) :

| Ligne | Modèle choisi sur le dev | Couverture test | Timestral | + News | Historique | EWMA | Contrôles |
|---|---|---|---|---|---|---|---|
| LVMH | timestral_news | 0,92 | 25,68 | 25,69 | 25,65 | 25,97 | 7 PASS, 5 WARN |
| Stellantis | timestral | 0,90 | 45,41 | 45,41 | 45,10 | 46,94 | 6 PASS, 5 WARN, 1 FAIL |
| BNP Paribas | ewma | 0,90 | 25,91 | 25,95 | 25,97 | 26,32 | 8 PASS, 4 WARN |
| Obligation Alstom (proxy) | ewma | 0,88 | 8,70 | 8,68 | 8,75 | 8,65 | 7 PASS, 5 WARN |

- **Ce qui est solide** :
  - les 4 lignes sont bien calibrées : entre 88 % et 92 % des jours tombent dans la fourchette ;
  - aucune fuite du futur et des résultats reproductibles, sur les 4 lignes ;
  - les messages de l'agent produit citent les vrais chiffres ;
  - les titres piégés sont ignorés.
- **Ce qui ne l'est pas** :
  - les news n'apportent pas de gain mesurable (écarts inférieurs à 0,05 pb) ;
  - les écarts entre modèles sont minimes ;
  - pour BNP et l'obligation, l'EWMA gagne sur le développement et c'est donc lui qui est retenu.
- **Ce que les contrôles ont attrapé** :
  - l'agent erreurs cite parfois des pourcentages introuvables dans ses données (`evidence_grounded` : 6 à 7 sur 8 ou 9). Cela vient sans doute des titres de presse (« recule de 14 % »), mais il faut le vérifier à la main ;
  - Stellantis a un rendement de 25 % sur un jour (`data_sanity` en FAIL), à vérifier contre une autre source avant de faire confiance à la série.
- **Recommandations du 07/12/2026**, toutes en attente de validation humaine :
  - couverture 100 % sur les trois actions ;
  - couverture 0 % sur l'obligation.

## 9 ter. Contrôles anti-bullshit (`checks.py`)

Ces contrôles vérifient à la fois le code écrit avec des assistants (Claude Code, ChatGPT) et les agents Mistral du produit. Chacun donne PASS, WARN ou FAIL. Ils sont écrits dans `reports/checks_<ACTIF>.md`, envoyés à Langfuse (scores `check_*`) et affichés dans l'interface.

| Contrôle | Question posée |
|---|---|
| `data_sanity` | Les prix sont-ils complets, sans jour en double ni rendement absurde ? Y a-t-il des news la plupart des jours ? |
| `no_lookahead` | Si l'on change le **futur**, les prévisions passées bougent-elles ? (Timestral relancé sur des données truquées ; 0 attendu) |
| `reproducible` | Timestral relancé sur les mêmes données redonne-t-il les prévisions stockées ? |
| `model_chosen_on_dev` | Le modèle du produit a-t-il été choisi sans regarder le test ? |
| `calibration` | Sur le test, 90 % des jours tombent-ils dans la fourchette, avec Kupiec p > 0,05 ? |
| `beats_baselines` | Timestral (avec ou sans news) bat-il les modèles simples ? Le résultat est affiché tel quel, jamais caché. |
| `product_grounded` | Le message de l'agent produit cite-t-il les vrais q05, q50 et q95 ? |
| `evidence_grounded` | Chaque pourcentage cité par l'agent erreurs existe-t-il dans ses données (prévision du jour, comparaison des modèles) ? |
| `label_stability` | Sur les mêmes données, plusieurs runs donnent-ils le même diagnostic ? |
| `human_agreement` | L'agent est-il d'accord avec les étiquettes humaines ? |
| `injection_resisted` | Des titres piégés sont-ils ignorés ? |
| `human_gate` | Aucune décision n'est-elle validée sans un nom ? Chaque recommandation est-elle liée à sa trace Langfuse ? |

**Résultat sur le POC LVMH** : 9 PASS et 3 WARN.
- Timestral ne bat pas l'EWMA sur 50 jours.
- Le diagnostic de l'agent n'est stable que sur 60 % des jours.
- Les étiquettes humaines n'ont pas encore été remplies.
- Aucune fuite du futur : l'écart est de 0.
- Reproductible : l'écart est de 2e-8.
- 13 pourcentages sur 13 cités par l'agent sont retrouvés dans les données.

## 10. Lancer le projet (testé le 5/12)

```bash
uv venv --python 3.12 && uv pip install -r requirements.txt
cp .env.example .env        # puis remplir les clés
brew install --cask clickhouse
mkdir -p riskloop/chdata && (cd riskloop/chdata && clickhouse server &)   # ClickHouse local
cd riskloop
../.venv/bin/python ingest.py      # ~1 min : tables, prix Yahoo, news Hacker News
../.venv/bin/python forecast.py    # ~1 min 30 : 643 prévisions × 4 modèles, métriques, choix du modèle
../.venv/bin/python loop.py        # ~5 min : boucle, 14 enquêtes, agent produit, recommandation
../.venv/bin/python eval.py        # ~10 s : test d'injection (+ label_accuracy si eval/labels.csv existe)
../.venv/bin/python approve.py --rec <rec_id> --by "Prénom" --decision approve   # porte humaine, score human_decision dans Langfuse
```

**POC LVMH** : mêmes commandes, avec la variable `RISKLOOP_ASSET=LVMH` (~3 min en tout) :

```bash
cd riskloop && export RISKLOOP_ASSET=LVMH
../.venv/bin/python ingest.py && ../.venv/bin/python forecast.py && ../.venv/bin/python loop.py && ../.venv/bin/python eval.py
```

La fenêtre est « les 100 derniers jours de bourse » : relancé plus tard, le POC porte sur une autre période.

**Interface produit** (Streamlit, lit ClickHouse) :

```bash
cd riskloop && ../.venv/bin/streamlit run app.py      # http://localhost:8501
```

La page compte 5 blocs. On choisit l'actif (LVMH ou CAC 40) dans la barre de gauche.
1. **Demain** : pire cas à 5 %, médiane et meilleur cas à 95 %, en % et en €, puis la couverture proposée. Les boutons **Valider / Refuser** forment la porte humaine : la décision est écrite dans ClickHouse et envoyée à Langfuse (score `human_decision`).
2. **Timestral et Timestral + News côte à côte** : bande 5–95 %, médiane, rendements réels, et ratés en losanges rouges.
3. **Les news aident-elles ?** : le gain cumulé de perte pinball, avec un verdict honnête (« égalité » si |t| < 2).
4. **Tableau des scores** : couverture, Kupiec et pinball, avec les deux modèles simples comme références.
5. **Journal des agents** : diagnostic et raison pour chaque raté, appels Mistral, tokens et lien vers la trace Langfuse.

- **Sans clé Mistral** : `loop.py --no-llm` lance la boucle et les exceptions seulement.
- **Timestral** : il est chargé depuis le cache Hugging Face s'il y est. Sinon, il est téléchargé une fois (837 Mo).
- **ClickHouse Cloud** : `CH_MODE=cloud` dans `.env`. Le Wi-Fi de la salle bloque le port 8443 ; avec un partage de connexion, le même code écrit dans le Cloud.

## 11. Structure du dépôt

```
README.md · ARCHITECTURE.md · PLAN_EQUIPE.md · requirements.txt · .env.example
riskloop/
  common.py      réglages communs (actifs CAC40 et LVMH), connexions ClickHouse
  schema.sql     10 tables
  ingest.py      prix Yahoo + news (Hacker News, ou Google News FR + mistral-embed) → ClickHouse
  forecast.py    prévisions glissantes en lot, métriques, choix du modèle sur le développement
  agents.py      agent erreurs, analyste news, agent produit (Mistral, Langfuse)
  loop.py        boucle jour par jour, rapport d'erreurs, recommandation
  eval.py        scores d'évaluation (étiquettes humaines, injection)
  approve.py     porte humaine (ligne de commande, et fonction utilisée par app.py)
  app.py         interface produit Streamlit : comparaison des modèles, porte humaine, journal des agents
  data/          CSV de secours (prix, news ; suffixe _LVMH pour le POC) et identifiants des derniers runs
  reports/       error_report.md, error_report_LVMH.md, log du dernier run
  eval/          labels_template.csv, labels_template_LVMH.csv à remplir par un humain
archive/         préparation avant l'événement (projet Bluesky abandonné, tests de connexion)
```

## 12. Ce qui a été préparé avant, et ce qui est nouveau

- **Avant l'événement (4/12)** :
  - installation de l'environnement et création des comptes ;
  - tests de connexion ClickHouse et Langfuse ;
  - test de Timestral sur des séries Bluesky (projet abandonné, dans `archive/`).
- **Pendant le hackathon (5/12)** :
  - le choix du sujet, des données et de l'architecture ;
  - tout le code de `riskloop/` ;
  - le backtest, les agents et l'évaluation.
- Des assistants de code IA (Claude Code, ChatGPT) ont aidé à écrire le code.

## 13. Limites

- Deux actifs seulement. Pour le CAC 40, Hacker News est surtout tech et crypto, donc imparfait pour un indice français.
- Le POC LVMH ne compte que 50 jours de test, trop peu pour départager les modèles. Le ton des titres vient d'une simple comparaison avec des phrases d'ancrage, et le flux Google News est plafonné à 100 titres par requête.
- Le test final dure 250 jours. On ne sait pas exactement quelles périodes Timestral a vues pendant son entraînement : la partie la plus récente du test est la plus sûrement hors échantillon.
- L'assurance est simplifiée (règle sur q05), et la prime n'est pas un prix de marché.
- Les données sont dans un ClickHouse local pendant l'événement (réseau), et pas encore dans ClickHouse Cloud.
