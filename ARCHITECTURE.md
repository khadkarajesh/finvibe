# Architecture du projet : qui fait quoi, où, et ce que voit Langfuse

## 1. Trois familles d'agents (à ne pas confondre)

| Famille | Exemples | Rôle | Dans le produit ? | Tracé dans Langfuse ? |
|---|---|---|---|---|
| **Agents de code** | Claude Code, ChatGPT | Aident l'équipe à écrire et corriger le code | Non, ce sont nos outils (comme un éditeur de code) | Non. On les déclare dans le README |
| **Agent erreurs** | Mistral, via l'API | Pendant la boucle, enquête sur les jours où la prévision rate (news ? modèle ? données ?) et propose des améliorations | Oui, dans le **système** (l'utilisateur final ne le voit pas, mais le jury l'évalue) | **Oui** |
| **Agent produit** | Mistral Large, via l'API | À la fin de la boucle, lit tout ClickHouse et rend la prévision du jour suivant, sa fourchette, la fiabilité mesurée et les limites | Oui, c'est ce que voit l'utilisateur | **Oui** |

Pourquoi l'agent erreurs doit tourner sur Mistral, et pas sur Claude :
- le règlement demande des LLM Mistral dans la solution ;
- la note « design multi-agents » (25 points) compte les agents du système. Avec l'agent produit seul, on n'en a qu'un.

## 2. Schéma

```mermaid
flowchart TB
  subgraph BUILD["Construction, hors produit (pas dans Langfuse)"]
    TEAM["Équipe de 4"]
    CODERS["Agents de code<br/>Claude Code, ChatGPT"]
  end

  subgraph SYS["Système du produit, API Mistral (évalué par le jury)"]
    FIN["Dataset finance<br/>prix quotidiens, ~1000 jours"] --> CH[("ClickHouse<br/>données, prévisions, erreurs, sorties d'agents")]
    NEWS["Dataset news<br/>titres datés, fr et en"] --> CH
    CH --> TS["Timestral<br/>512 jours → jour suivant"]
    TS --> CMP["Comparer au réel<br/>code, sans LLM"]
    CMP -- "exception" --> ERR["Agent erreurs<br/>Mistral"]
    ERR --> CH
    CMP -- "jour suivant ↻" --> TS
    CH -- "fin de boucle" --> PROD["Agent produit<br/>Mistral Large"]
    PROD --> HUM["Humain<br/>valide ou refuse"]
  end

  TEAM --> CODERS
  CODERS -. "écrivent le code" .-> SYS
  ERR -. "rapports d'erreurs" .-> TEAM
  SYS -. "traces, scores, coût" .-> LF["Langfuse"]
```

## 3. La boucle jour par jour

- On dispose d'environ 1000 jours de bourse. Les jours 1 à 512 servent de **contexte de départ** : ils ne sont jamais prévus.
- Timestral lit les jours 1 à 512 et prévoit le jour 513. Puis il lit les jours 2 à 513 et prévoit le 514, et ainsi de suite jusqu'au jour 1000.
- Chaque prévision est une fourchette (P05, P50, P95), pas un seul chiffre.
- Chaque jour, **le code** (pas le LLM) compare la prévision au réel et écrit l'erreur dans ClickHouse.
- **Exception** = le réel sort de la fourchette P05–P95. On en attend environ 10 %, soit à peu près 50 jours sur 488. L'agent erreurs n'est réveillé **que ces jours-là**. Appeler Mistral 488 fois coûterait cher et prendrait du temps.
- Techniquement, toutes les prévisions Timestral se calculent d'un seul coup en lot, en quelques minutes. La boucle relit ensuite les jours dans l'ordre : c'est le même résultat, en beaucoup plus rapide.

## 4. Découpage des jours : obligatoire pour que l'amélioration ne soit pas de la triche

| Jours | Période | Ce qu'on a le droit de faire |
|---|---|---|
| 1 → 512 | Contexte de départ | Rien n'est prévu |
| 513 → ~800 | **Développement** | L'agent erreurs analyse, l'équipe améliore le pipeline (paramètres, news en covariables, choix du modèle). On relance autant qu'on veut. |
| ~801 → 1000 | **Test final** | Code gelé. On lance **une seule fois** à la fin. Ce sont les seuls chiffres présentés comme résultat. |
| 1001 | **Jour suivant** | L'agent produit donne la prévision, la fourchette, la fiabilité mesurée sur le test final, et les limites |

Si on améliore le pipeline en regardant les jours 801 à 1000, les résultats sont gonflés et le jury le verra.

## 5. Langfuse : ce qu'il trace

- **Oui** :
  - chaque appel à Mistral (agent erreurs et agent produit), avec ses tokens, sa latence et son coût ;
  - les étapes Timestral et les requêtes ClickHouse, comme simples « spans », sans LLM.
- **Scores** à envoyer : couverture P05–P95 sur le test final, nombre d'exceptions, accord entre l'étiquette de l'agent erreurs et une étiquette humaine (environ 15 jours), coût par run.
- **Non** : Claude Code et ChatGPT. Ce sont nos outils de développement, pas le produit. On écrit dans le README qu'on s'en est servi.

## 6. Ce que rend l'agent produit (et ce qu'il ne fait pas)

- **Il rend** :
  - la prévision du jour suivant, avec sa fourchette ;
  - la fiabilité mesurée sur le test final (« la fourchette a contenu le réel X % du temps ») ;
  - les news récentes qui comptent ;
  - les **limites** : marché proche d'une marche aléatoire, période de test courte, news partielles ;
  - en option, une proposition d'assurance (0 à 100 %).
- **Il ne fait pas** :
  - pas de calcul « à la main » : il lit des chiffres déjà calculés dans ClickHouse ;
  - pas de transaction ;
  - pas de conseil en investissement personnalisé ;
  - aucune action sans validation humaine.

## 7. Lien avec PLAN_EQUIPE.md

Le plan d'équipe reste valable. Seuls deux réglages changent :
- `TEST_DAYS` passe de 100 à environ 488, découpés en développement et test final ;
- l'agent erreurs produit en plus des rapports pour l'équipe.
