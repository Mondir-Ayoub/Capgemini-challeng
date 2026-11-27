# Orvanne SpecAI

Système multi-agents qui transforme des expressions de besoin hétérogènes en spécifications prêtes pour [Kiro](https://kiro.dev/docs/specs/) : **exigences, conception, tâches**.

> Projet réalisé dans le cadre d'un challenge proposé par **Capgemini** lors des **Data Days à l'UTT** (Université de Technologie de Troyes). MVP développé en un temps très limité.

## Le problème

Orvanne (entreprise fictive de e-commerce et de logistique) reçoit 9 expressions de besoin venant de services différents et dans des formats variés : e-mail, ticket, cahier des charges, notes de réunion, messagerie, message vocal, note de conformité, compte rendu, CSV. Ces besoins sont dispersés, parfois contradictoires et incomplets (sécurité, RGPD).

## La solution

Une chaîne de 5 agents spécialisés, orchestrée par LangGraph et propulsée par un LLM local :

| Agent | Rôle |
|---|---|
| Document Analyst | Analyse chaque document (département, acteurs, objectifs, besoins) |
| Business Analyst | Consolide un référentiel unifié d'exigences |
| Quality Analyst | Détecte contradictions, doublons et manques critiques |
| Solution Architect | Conçoit l'architecture technique et fonctionnelle |
| Kiro Generator | Produit `requirements.md`, `design.md`, `tasks.md` |

**Humain dans la boucle :** en cas de problème critique, le pipeline se met en pause. L'utilisateur répond aux questions dans l'interface, puis la génération reprend.

```
Documents → Document → Business → Quality ──(critique ?)──► Arbitrage humain
                                     │                            │
                                     └────────► Architect ◄───────┘
                                                    │
                                                  Kiro → output/
```

## Stack

- **Streamlit** : interface
- **LangGraph** : orchestration et état partagé (avec un repli séquentiel)
- **Ollama + Mistral 7B Instruct** : LLM 100 % local
- **Pydantic** : validation des sorties JSON du LLM
- **Pandas** : lecture des CSV

## Structure

```
app.py            Interface Streamlit
agents/           Les 5 agents
orchestrator/     graph.py, state.py, routing.py
llm/              Client Mistral (Ollama)
tools/            Lecture des fichiers, contrôles, export Markdown
models/           Schémas Pydantic
prompts/          Prompts de chaque agent
output/           Spécifications générées
```

## Lancer le projet

```bash
python -m venv venv
venv\Scripts\activate            # Windows (Linux/macOS : source venv/bin/activate)
pip install -r requirements.txt
ollama pull mistral:7b-instruct
ollama serve                     # dans un autre terminal
python -m streamlit run app.py
```

Importez les fichiers du challenge (`.txt`, `.md`, `.csv`), lancez l'analyse, répondez aux éventuelles questions, puis récupérez les specs dans `output/`.

## Limites

- Mistral 7B reste un modèle peu performant pour ce type de tâche.
- L'exécution sur CPU, sans GPU et avec environ 6 Go de RAM libre, prend plus de 45 minutes pour un traitement complet.
- C'est un MVP : pas de persistance ni de traitement parallèle.

## Pistes d'amélioration

GPU ou modèle plus grand, traitement parallèle des documents, historique des arbitrages, connexion aux outils sources, évaluation automatique de la qualité des specs.
