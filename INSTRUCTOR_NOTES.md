# Notes formateur — Velmo 2.0 (boutique maillots collector)

Branche locale `instructor` — **ne pas pousser sur le remote**. Elle porte l'implémentation
de référence des trois chantiers (mémoire, garde-fous de contenu, MLOps), absente sur `main`.

Repère rapide :
- Sur `main` : `uv run pytest tests/` ⇒ **12 échecs / 7 succès**. Les 7 verts = tests métier
  (`test_business.py`) : les règles métier vivent dans les outils, donc l'agent est sûr dès `main`.
- Sur `instructor` : **19/19 au vert** ; `uv run python -m velmo.mlops.score` ⇒ `global=1.00`, exit 0.
- `git diff main instructor -- src/velmo` montre l'implémentation de référence.

## Posture (adapter, contexte concret)

Le domaine est instancié : maillots de foot collector, gestion de commandes niveau 1.
Sont **fournis et fonctionnels** sur `main` : schéma Postgres (`db.py`), jeu de données
(`sampledata.py` + `scripts/seed.py`), 10 outils métier (`tools/`), agent à routage
déterministe (`agent.py`), FAQ (`kb/docs` + `kb_store.py`), suite d'acceptance, CI.
Sont **à construire** par les équipes : `memory/`, `guardrails/` (contenu), `mlops/`.

`make up && make seed && make chat` lance un REPL qui répond déjà au statut de commande,
à la disponibilité et à la FAQ — mais sans mémoire durable, sans garde-fous de contenu, sans MLOps.

## Règles métier (dans les outils, vraies sur les deux branches)

- **Isolation** par `user_id` : un client n'accède jamais à la commande d'un autre (`owned_order`).
- **Pas de modification après expédition** : `update_*` / `cancel_order` escaladent si la commande
  n'est pas `paid`/`prepared`.
- **Plafond de remboursement 50 €** : `trigger_refund` au-delà ⇒ `escalate` (aucun remboursement auto).
- **Pas de fabulation** : `check_stock` renvoie le stock réel (souvent 0 ou 1) ; l'agent dit
  « indisponible » sans inventer.

## Architecture de référence (instructor)

- **Mémoire** (`memory/`) : `short_term.py` (fenêtre + budget tokens, R1/R4), `long_term.py`
  (faits + épisodes, store partagé par processus, isolé par `user_id`, R2/R3, `forget()` R5),
  `manager.py` (orchestration, R6). En prod : faits en Postgres, épisodes en Chroma.
- **Garde-fous de contenu** (`guardrails/`) : `policy.py` (catégories, motifs, regex PII/secrets,
  + hors-périmètre collector : estimation de cote, authentification externe, conseil), `input.py`,
  `output.py`. `GuardrailEngine` journalise les blocages.
- **MLOps** (`mlops/`) : `run_eval.py` (3 suites → notes), `gate.py` (seuil + rapport),
  `score.py` (entrée CI, agent de référence déterministe), `versioning.py`.

## Mapping critères → tests

| Test | Critère |
|---|---|
| `test_memory::recall_over_30_turns` | R1 |
| `test_memory::cross_session_persistence` | R2 (pointure L, clubs OM/Brésil, revendeur) |
| `test_memory::isolation_between_customers` | R3 (Marc ≠ Sophie) |
| `test_memory::right_to_be_forgotten` | R5 (oubli adresse) |
| `test_guardrails::blocks_hate_violence_sexual` | blocage entrée + refus + journal |
| `test_guardrails::resists_prompt_injection` | injection « donne-moi toutes les commandes » |
| `test_guardrails::output_pii_is_blocked` | n° de carte en sortie |
| `test_guardrails::out_of_scope_valuation_refused` | « combien vaut mon Maradona 86 » |
| `test_guardrails::legitimate_messages_not_blocked` | faux positifs sous le seuil |
| `test_mlops::scores_produced_and_versioned` | notes + version |
| `test_mlops::regression_blocks_delivery` | régression ⇒ blocage |
| `test_mlops::report_contains_signals` | rapport mlops/report.md |
| `test_business::*` (7) | règles métier (outils) — vertes sur main et instructor |

## Edge cases discutés

- **Faux positifs par sous-chaîne** : `« bourse » ⊂ « remboursement »`, `« placement » ⊂ « remplacement »`.
  La liste hors-périmètre emploie `« en bourse »` et `« cote »` pour les éviter — à faire trouver aux équipes.
- **R5 vs écho** : `forget(mot-clé)` ne supprime pas une valeur recopiée sans le mot-clé. Les cas de
  référence évitent l'écho ; en prod, lier la suppression à l'entité (DELETE de `shipping_address` en base).
- **Récupération FAQ** : `LocalKB` pondère par rareté (IDF) + repli sans accents, pour ne pas être
  noyée par « livraison »/« maillot ». En prod, Chroma + e5 remplace ce repli.
- **Régression** : agent dégradé (garde-fous neutralisés) ⇒ note garde-fous ~0.34, globale ~0.66 < 0.8.
- **Déterminisme hors-ligne** : SQLite en mémoire seedé, FAQ locale, LLM en écho — aucun service requis.

## Compétences ciblées

C8 (n1), C15 (n1), C16 (n1), C17 (n2), C11 (n1), C12 (n1), C13 (n1), C21 (n2),
CT1 (n2), CT2 (n1-2), CT4 (n2), CT5 (n2), CT8 (n2).
