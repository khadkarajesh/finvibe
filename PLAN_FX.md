# Plan v3 — Copilote de trésorerie multi-devises : prévision FX (Timestral) + news multilingues (équipe de 4)

> À partager à l'équipe et à coller à ton LLM. Remplace le projet « modération » (BRIEF.md). Les règles et critères de notation sont inchangés (voir BRIEF.md §2 et §3).

## 1. L'idée en une phrase
Pour une entreprise européenne qui paie ou encaisse en USD, JPY, CNY et SGD : **Timestral prévoit les taux de change avec une fourchette (P10/P50/P90)**, **des agents lisent les news en français, anglais et japonais** et les transforment en signaux, puis **un agent propose un calendrier de conversion/couverture avec l'incertitude affichée**. Le trésorier (humain) valide ou refuse. Aide à la décision pour un exemple de démo : pas de conseil en investissement, aucune transaction réelle.

## 2. Réponse à la question : prévoir aussi les news avec Timestral, ou laisser l'agent trouver le lien ?
**Ni l'un ni l'autre tel quel. Approche recommandée : « news → nombres → covariables », testée par ablation, l'agent explique.**
- Timestral ne lit pas de texte : il prévoit des séries numériques. Les news doivent d'abord devenir des **séries journalières** (par langue/pays/thème : volume d'articles, ton, indicateur d'événement), stockées dans ClickHouse.
- **Timestral accepte des covariables** (README officiel) : passées (`past_covariates`) et **futures connues** (`known_covariates`). Les signaux de news vont en covariables passées. Le **calendrier d'événements connus à l'avance** (réunions BCE, Fed, BoJ, publications d'inflation, etc.) va en covariables futures : c'est là que la prévision « du futur » a du sens, car ces dates sont connues.
- **Prévoir les news elles-mêmes** n'a d'intérêt que pour des événements planifiés. Option : prévoir le « ton moyen » par pays comme indicateur de risque (bonus).
- **Ne pas laisser l'agent « trouver le lien tout seul »** sans preuve : un LLM raconte facilement une histoire plausible. D'abord un test chiffré : **corrélation décalée (lead-lag) calculée en SQL dans ClickHouse**, puis **ablation** : prévision avec news contre sans news, sur la même période de test. Seulement si ça aide (ou si on le dit honnêtement quand ça n'aide pas), l'agent explique le lien en langage clair.
- Rôle de l'agent : orchestrer, lire le texte, expliquer, arbitrer l'incertitude, proposer l'action. Les outils déterministes calculent.

## 3. Honnêteté sur la difficulté (ça compte pour 25 points)
Les taux de change se comportent presque comme une **marche aléatoire** : la baseline « dernière valeur » est très difficile à battre. Ne pas promettre de battre le marché. La valeur à montrer : (a) des **fourchettes bien calibrées** (couverture P10–P90 ≈ 80 %), (b) une **meilleure décision de couverture** mesurée contre des règles naïves, (c) un **résultat d'ablation honnête** sur les news.

## 4. Données (à confirmer avec le resource pack du Discord)
- **FX** : les slides annoncent des données de taux de change « ready to go » dans la piste ouverte. Paires EUR contre USD, JPY, CNY, SGD, plus d'autres paires si possible (beaucoup de séries = points « ClickHouse à grande échelle »).
- **News multilingues** : pistes à vérifier sur place — GDELT (API qui donne des séries de volume et de ton par langue et par pays, à confirmer), le jeu de données Hacker News du playground ClickHouse pour l'angle tech, flux RSS en option. Respecter les licences.
- **Calendrier d'événements** : 15–20 dates écrites à la main par les deux personnes en finance (réunions de banques centrales, publications macro).
- **Extraction par LLM** : chaque article (fr/en/ja) → JSON structuré `{devise_concernée, direction (hausse/baisse/neutre), type d'événement, confiance}`, puis agrégation par jour. Vérification humaine de ~30 articles par langue (taux d'accord à citer).

## 5. Architecture multi-agents (25 points)
```
Trésorier (humain) : « quand convertir 1 M d'EUR en JPY, SGD, CNY sur les 20 prochains jours ouvrés ? »
        │
        ▼
ORCHESTRATEUR (Mistral Large 4) : planifie, délègue, décide, rédige la proposition en français
   ├─► AGENT FX            : lit fx_daily, appelle Timestral (avec ou sans covariables), écrit forecasts
   ├─► AGENTS NEWS (fr, en, ja) : extraient les signaux, écrivent news_features (petit modèle Mistral OK)
   ├─► AGENT ANALYSE LIEN  : lead-lag en SQL + résultat d'ablation (preuve avant explication)
   └─► AGENT TRÉSORERIE    : evaluate_policy (coût, pire cas) pour 3-4 politiques de conversion
        │
        ▼
PORTE HUMAINE : [Valider] [Modifier] [Refuser]  → seul « Valider » écrit dans hedge_plans
Langfuse : une trace par run, un span par agent et outil, un score d'évaluation, le coût par run
```

## 6. Backtest (jamais vu) et mesures
- Origines glissantes sur la fin de l'historique (par exemple les derniers mois), horizons 5 et 20 jours ouvrés. Chaque prévision n'utilise que le passé de son origine.
- **Baselines** : dernière valeur (marche aléatoire), moyenne mobile, dérive simple.
- **Prévision** : MAE ou MASE, **perte quantile (pinball)**, couverture P10–P90.
- **Ablation news** : même protocole avec et sans covariables ; résultat présenté tel quel.
- **Décision** : politiques de conversion (tout maintenant / tout à l'échéance / moitié-moitié / proposition de l'agent) comparées sur le **coût réalisé moyen** et le **pire cas** sur les périodes de test. Hypothèses affichées et modifiables.

## 7. Base de données (adapter `schema.sql`)
`fx_daily` (données brutes), `news_features` (jour, langue, pays, thème, volume, ton, signaux), `events_calendar`, `forecasts` (avec modèle, taille et covariables utilisées), `backtest_hourly` renommée `backtest_daily` et `backtest_summary`, `agent_runs` (chaque sortie d'agent, coût, latence), `hedge_plans` (proposé / validé / refusé). Tout doit atterrir dans ClickHouse (règle des slides).

## 8. Répartition proposée à 4
- **Finance 1** : cadre de décision (politiques de couverture, hypothèses), calendrier d'événements, définition des baselines, lecture des résultats.
- **Finance 2** : validation des signaux de news et des explications, glossaire, histoire business du pitch, slides.
- **Tech 1** : ClickHouse (tables, chargement), Timestral, backtest en SQL et Python.
- **Tech 2** : agents, Langfuse (traces, score, coût), interface minimale, dépôt et vidéo.
- **Qi** : pipeline news multilingue (extraction fr/en/ja, qualité, accord humain), intégration des covariables, coordination.

## 9. Planning (adapter à l'heure actuelle, soumission à 16:00)
1. **+0:45** : données FX et tables chargées, prévision Timestral de base (sans news) pour une paire.
2. **+1:30** : backtest v1 (baselines + Timestral) et premières features de news.
3. **12:30** : enregistrer l'équipe (obligatoire).
4. **+2:30** : ablation avec covariables, agents et traces Langfuse.
5. **−1:00 avant 16:00** : interface minimale, score d'évaluation, coût par run.
6. **−0:45 avant 16:00** : README (ce qui a été préparé avant et ce qui est nouveau), vidéo de démo, lien Langfuse, soumission.

## 10. Coupes et priorités
Couper dans l'ordre : paires supplémentaires, agents news au-delà de 2 langues, bouton « Modifier », interface (terminal à la place), option « prévoir le ton ». **Ne jamais couper** : Timestral, backtest honnête avec baseline marche aléatoire, ClickHouse avec prévisions et sorties d'agents, Langfuse (trace, score, coût), au moins 2 sous-agents, la porte humaine, la soumission avant 16:00.
Déclarer dans le README : le code et les données de l'ancien projet (Bluesky) ont été préparés avant l'événement ; tout le projet FX est construit pendant.
