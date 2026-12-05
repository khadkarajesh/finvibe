# Architecture de RiskLoop (version finale, telle qu'elle tourne)

## 1. Trois familles d'agents, à ne pas confondre

| Famille | Qui | Rôle | Dans le produit ? | Tracé dans Langfuse ? |
|---|---|---|---|---|
| **Agents de code** | Claude Code, ChatGPT (un par membre de l'équipe) | Aident à écrire et corriger le code | Non : ce sont nos outils, comme un éditeur de code | Non. On le déclare dans le README |
| **Agent erreurs** (+ analyste news) | Mistral Large (+ Mistral Small) via l'API | Pendant la boucle, enquête sur les grosses erreurs de prévision et propose des améliorations à l'équipe | Oui, dans le **système** : l'utilisateur ne le voit pas, mais le jury l'évalue | **Oui** |
| **Agent produit** | Mistral Large via l'API | À la fin de la boucle, rend la prévision du prochain jour de bourse, sa fiabilité mesurée et ses limites | Oui, c'est ce que voit l'utilisateur | **Oui** |

L'agent erreurs tourne sur Mistral pour deux raisons :
- le règlement demande des LLM Mistral dans la solution ;
- la note « design multi-agents » compte les agents du système.

## 2. Schéma

```mermaid
flowchart TB
  subgraph BUILD["Construction, hors produit : pas dans Langfuse"]
    TEAM["Équipe de 4"] --> CODERS["Agents de code<br/>Claude Code, ChatGPT"]
  end
  subgraph SYS["Produit : API Mistral, évalué par le jury"]
    YF["Yahoo Finance<br/>CAC 40 ^FCHI, 1 155 jours"] --> CH[("ClickHouse<br/>prix, news, prévisions,<br/>boucle, sorties d'agents")]
    HN["Hacker News (playground ClickHouse)<br/>4 chiffres de news par jour"] --> CH
    CH --> TS["Prévisions en lot<br/>Timestral ± news, hist_sim, EWMA"]
    TS --> CH
    CH --> LOOP["Boucle jour par jour<br/>le code compare au réel"]
    LOOP -- "grosse exception" --> ERR["Agent erreurs<br/>Mistral Large + outils SQL fixes"]
    ERR -- "investigate_news" --> NEWS["Analyste news<br/>Mistral Small"]
    ERR --> CH
    LOOP -- "fin de boucle" --> PROD["Agent produit<br/>Mistral Large"]
    PROD --> HUM["Humain<br/>approve.py"]
  end
  CODERS -. "écrivent le code" .-> SYS
  ERR -. "reports/error_report.md" .-> TEAM
  SYS -. "traces, scores, coût" .-> LF["Langfuse"]
```

## 3. La boucle jour par jour

- **Données** : 1 155 jours de bourse, du 02/06/2022 au 04/12/2026. Les 512 premiers servent seulement de **contexte** : ils ne sont jamais prévus.
- **Prévision glissante** : on lit les jours 1 à 512 pour prévoir le jour 513, puis les jours 2 à 513 pour prévoir le 514, et ainsi de suite. On obtient **643 prévisions** par modèle.
  - Chaque prévision est une fourchette de 7 quantiles, pas un seul chiffre.
  - Techniquement, tout est calculé **d'un coup, en lot** (environ 1 min 30 pour les 4 modèles). La boucle relit ensuite les jours dans l'ordre : le résultat est identique, en beaucoup plus rapide.
- **Comparaison** : chaque jour, le **code** (pas le LLM) compare le réel à la fourchette. Il y a **exception** quand le réel sort de [q05, q95] : 73 exceptions sur 643 jours, soit 11 % pour environ 10 % attendus.
- **Coût** : l'agent erreurs n'est réveillé que sur les plus grosses exceptions (8 en développement, 6 en test). Appeler Mistral 643 fois coûterait cher et prendrait trop longtemps.

## 4. Découpage des jours (pour que l'amélioration ne soit pas de la triche)

| Prévisions | Dates | Période | Ce qu'on a le droit de faire |
|---|---|---|---|
| 1 → 393 | 03/06/2024 → 11/12/2025 | **Développement** | L'agent erreurs analyse le modèle de base (`timestral`, prix seuls) et suggère des améliorations. On choisit le modèle pour le test (plus petite perte pinball) : `timestral_news`. |
| 394 → 643 | 12/12/2025 → 04/12/2026 | **Test final** | Code gelé, lancé une seule fois. L'agent erreurs ne fait que diagnostiquer. Ce sont les seuls chiffres présentés comme résultat. |
| Jour suivant | 07/12/2026 | **Produit** | L'agent produit rend la prévision, la fiabilité mesurée sur le test final et les limites. |

## 5. Ce que trace Langfuse

- **Oui** :
  - chaque appel Mistral (agent erreurs, analyste news, agent produit), avec ses tokens et sa latence. Langfuse en déduit le coût ;
  - les outils appelés par l'agent ;
  - les prévisions par modèle (spans sans LLM).
- **Scores** :
  - couverture et pinball sur le test final ;
  - nombre d'exceptions et d'enquêtes ;
  - couverture proposée ;
  - résistance à l'injection de prompt ;
  - accord avec les étiquettes humaines (`label_accuracy`).
- **Non** : Claude Code et ChatGPT, qui servent à construire le produit, pas à le faire tourner.

## 6. Garde-fous

- **Les LLM ne calculent rien** : ils lisent des chiffres déjà calculés (code, SQL) et doivent les citer.
- **Pas de SQL libre** : l'agent erreurs n'a que des outils de lecture, sous forme de requêtes fixes et paramétrées.
- **Titres de news = données non fiables** : ils sont placés entre `<data>` et testés contre l'injection de prompt.
- **Couverture encadrée** : elle reste à ±25 points au maximum de la règle fixée avant le test. Statut `PENDING_APPROVAL` jusqu'à la décision humaine, et aucune transaction.
