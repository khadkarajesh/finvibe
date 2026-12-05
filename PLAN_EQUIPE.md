# Plan d'équipe v2 : dernière ligne droite (14:45 → 16:00)

Soumission à **16:00** : dépôt GitHub, vidéo de démo courte, lien du projet Langfuse.
Le produit tourne de bout en bout (voir `README.md`). Ce plan dit qui finit quoi.

---

## 0. Pour l'assistant de code (Claude Code ou ChatGPT) de chaque membre

Tu aides **une** personne. Demande-lui son rôle (A, B, Qi ou D) si elle ne l'a pas dit.

1. Lis `README.md` et `ARCHITECTURE.md`, puis seulement la section de ce rôle (§2).
2. Le code est dans `riskloop/`. **Ne change pas** `schema.sql`, ni les noms de tables, de colonnes ou de modèles. Si c'est nécessaire, arrête-toi et dis-le.
3. Lance les commandes depuis `riskloop/` avec `../.venv/bin/python`. ClickHouse est **local** (`CH_MODE=local`) : le Wi-Fi de la salle bloque ClickHouse Cloud.
4. Après chaque étape, montre la preuve (sortie de commande ou requête). Pas de « c'est fini » sans preuve.
5. Pas de fuite du futur, pas de données inventées, aucun secret dans le code ou dans git (`.env` est ignoré).
6. Petits commits fréquents. Faire `git pull --rebase` avant `git push`. **Gel du code à 15:20.**

---

## 1. État à 14:45 (fait et vérifié)

- [x] Données dans ClickHouse :
  - CAC 40 (Yahoo), 1 155 jours ;
  - Hacker News, 1 680 jours de chiffres quotidiens et 8 392 titres finance.
- [x] 643 prévisions × 4 modèles (`hist_sim`, `ewma`, `timestral`, `timestral_news`), avec les métriques séparées entre développement et test.
- [x] Modèle choisi sur le développement : `timestral_news`. Les news corrigent la calibration (le test de Kupiec passe de 0,026 à 0,59).
- [x] Boucle : 73 exceptions. 14 enquêtes de l'agent erreurs (Mistral Large et Small), rapport dans `riskloop/reports/error_report.md`.
- [x] Agent produit : recommandation pour le 07/12/2026 en `PENDING_APPROVAL`.
- [x] Langfuse : une session par run avec les traces `forecast_run`, `riskloop_loop`, `riskloop_decision` et `evaluation`, des scores, et `injection_resisted = 1`.
- [ ] Porte humaine (`approve.py`) : **à faire pendant la démo, par un humain**.
- [ ] `label_accuracy` : il faut les étiquettes humaines (rôle B).
- [ ] Données dans ClickHouse Cloud : uniquement avec un partage de connexion (rôle Qi).
- [ ] Vidéo et soumission (rôle D).

---

## 2. Rôles jusqu'à 16:00

### A, Finance 1 : lire et défendre les résultats (14:45–15:20)

- Préparer 3 phrases sur le tableau des résultats du README :
  - qu'est-ce que la couverture à 90 %, le test de Kupiec et la perte pinball ;
  - pourquoi « ne pas battre EWMA en test » reste un résultat honnête ;
  - ce que les news apportent en développement.
- Vérifier sur 3 jours d'exception (le 19/09/2024, le 03/04/2025 et un `MODEL_MISS`) que l'explication de l'agent est juste, avec une vraie source.
- **Preuve** : 3 phrases écrites dans le doc partagé du pitch.

### B, Finance 2 : étiquettes humaines et pitch (14:45–15:15)

- Ouvrir `riskloop/eval/labels_template.csv` : il contient les 14 jours investigués.
- Pour chaque jour, remplir `label` **sans regarder l'étiquette de l'agent**, en appliquant cette règle :
  - `NEWS_SHOCK` : une news publiée la veille ou le jour même explique la direction et l'ampleur du mouvement ;
  - `MODEL_MISS` : grand mouvement sans news identifiable ;
  - `DATA_ISSUE` : prix faux ou jour férié ;
  - `UNKNOWN` : tous les autres cas.
- Remplir aussi `labeled_by` et `note`, puis enregistrer sous `riskloop/eval/labels.csv`.
- Lancer `cd riskloop && ../.venv/bin/python eval.py` : le score `label_accuracy` part dans Langfuse.
- Écrire le script de la vidéo (§3).
- **Preuve** : la ligne `label_accuracy: X % on 14 days` dans la sortie de `eval.py`.

### Qi, Tech 1 : option de données et ClickHouse Cloud (14:45–15:20)

1. **ClickHouse Cloud** (10 min) :
   - passer sur le partage de connexion du téléphone ;
   - mettre `CH_MODE=cloud` dans `.env` ;
   - relancer `ingest.py` puis `forecast.py`, et `loop.py --no-llm` si le temps le permet ;
   - revenir ensuite à `CH_MODE=local`.

   **Preuve** : un `SELECT count() FROM forecasts` dans la console Cloud.
2. **Option** (20 min au maximum, sinon on coupe) : VIX en covariable, **ou** embeddings `mistral-embed` des titres réduits à 2 nombres. C'est un nouveau modèle à côté des autres, et on ne change **pas** le modèle du test final après coup.

### D, Tech 2 : Langfuse, vidéo, soumission (14:45–16:00)

- Vérifier dans Langfuse la session `riskloop-LVMH-b7422c00` (4 traces) et le coût par run.
- **Fait** : les 4 traces de la session LVMH sont publiques, avec les liens en haut du README. Mets-les dans la soumission.
- Pour donner aussi l'accès à tout le projet, deux façons :
  - inviter ses membres dans le projet (Settings → Members, rôle Viewer) ;
  - rendre publiques les traces clés (bouton Share sur chaque trace) et mettre ces liens dans la soumission.
- Enregistrer la vidéo à 15:20 (§3).
- Relire le README, pousser le dernier commit, puis soumettre avant 15:50 : lien du dépôt, vidéo, lien Langfuse.

---

## 3. Vidéo (3 minutes au maximum)

1. **Le problème** (20 s) : « Claire a 100 000 € sur le CAC 40. Quel risque demain, et faut-il se couvrir ? »
2. **Les données dans ClickHouse** (20 s) : prix Yahoo, news Hacker News devenues 4 chiffres par jour.
3. **Les prévisions** (30 s) : la sortie de `forecast.py`, avec 643 jours, 4 modèles, développement et test, et l'effet des news en développement.
4. **L'agent erreurs** (40 s) : la trace Langfuse du 03/04/2025 (droits de douane), avec les outils appelés, puis l'étiquette et la suggestion.
5. **L'agent produit** (30 s) : le message pour lundi, ses limites, puis `approve.py` en direct (la porte humaine).
6. **Observabilité** (20 s) : les scores Langfuse et le coût par run.

---

## 4. Ce qu'on ne coupe jamais

- Le dépôt poussé avec le README.
- La vidéo.
- Le lien Langfuse.
- La porte humaine montrée en démo.
- La soumission avant 16:00.

L'option VIX ou embeddings et la copie vers le Cloud passent **après** ces points.
