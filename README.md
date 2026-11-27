# 🧠 Orvanne SpecAI

**Un système multi-agents d'IA générative qui transforme des expressions de besoin brutes et hétérogènes en spécifications logicielles structurées, prêtes à être exploitées par [Kiro](https://kiro.dev/docs/specs/) : exigences, conception et tâches.**

> 🏆 Projet réalisé dans le cadre d'un **challenge proposé par Capgemini** lors des **Data Days à l'UTT** (Université de Technologie de Troyes).
> MVP conçu, développé et présenté en un temps très court, avec un LLM exécuté **100 % en local**.

---

## 🎯 Contexte et problématique

Dans une entreprise, la DSI reçoit en permanence des demandes venant des métiers. Ces demandes arrivent rarement sous une forme exploitable :

- elles sont **dispersées** entre plusieurs services (logistique, service client, finance, marketing, entrepôt, conformité, approvisionnement, marketplace…) ;
- elles prennent des **formats très variés** : e-mail, ticket, cahier des charges, notes de réunion, fil de messagerie, transcription de message vocal, note interne, compte rendu d'atelier, tableau CSV ;
- elles sont souvent **ambiguës, redondantes ou contradictoires** d'un service à l'autre ;
- elles oublient des **points critiques**, comme la sécurité ou la conformité RGPD.

Le challenge s'appuie sur une entreprise fictive, **Orvanne** (e-commerce et logistique), et sur **9 expressions de besoin réelles dans leur forme** (B01 à B09). L'objectif est de produire automatiquement des spécifications au format Kiro.

Aujourd'hui, ce travail d'analyse est fait à la main par des business analysts. Il est long et coûteux, et les incohérences y passent facilement inaperçues.

---

## 💡 Notre solution

**Orvanne SpecAI** reproduit le travail d'une équipe projet complète grâce à **5 agents IA spécialisés**. Chacun maîtrise une seule tâche et passe le relais au suivant, exactement comme une vraie équipe.

| # | Agent | Ce qu'il fait | Ce qu'il produit |
|---|---|---|---|
| 1 | 📄 **Document Analyst** | Lit chaque document séparément et identifie le département, les acteurs, les objectifs et les besoins bruts | Une analyse structurée par document |
| 2 | 🧩 **Business Analyst** | Croise toutes les analyses pour construire un référentiel unifié | Exigences avec ID, titre, description, règle métier et priorité |
| 3 | 🔍 **Quality Analyst** | Détecte les contradictions entre services, les doublons et les manques critiques (sécurité, RGPD…) | Un rapport qualité, avec des questions si besoin |
| 4 | 🏗️ **Solution Architect** | Conçoit l'architecture technique et fonctionnelle | Composants, flux de données, stack |
| 5 | ⚙️ **Kiro Generator** | Met le tout au format standard de Kiro | `requirements.md`, `design.md`, `tasks.md` |

### 👤 L'humain dans la boucle (Human-in-the-loop)

L'IA ne décide pas seule quand c'est important. Si l'agent qualité détecte un **problème critique** (une contradiction entre deux services ou un manque réglementaire), le pipeline **se met en pause** :

1. les questions de clarification s'affichent dans l'interface ;
2. l'utilisateur (un chef de projet ou un comité d'arbitrage) tranche ;
3. sa décision est intégrée au référentiel, puis la génération reprend.

On combine ainsi la **vitesse de l'IA** et le **jugement humain**.

---

## 🔄 Pipeline

```mermaid
flowchart TD
  A([Upload B01..B09<br/>txt, md, csv]) --> B[Lecture et normalisation]
  B --> C[📄 Document Analyst]
  C --> D[🧩 Business Analyst]
  D --> E[🔍 Quality Analyst]
  E --> F{Problème critique ?}
  F -->|Oui| H[⏸ Questions affichées dans Streamlit]
  H --> I[👤 Arbitrage humain]
  I --> E
  F -->|Non| J[🏗️ Solution Architect]
  J --> K[⚙️ Kiro Generator]
  K --> L([requirements.md · design.md · tasks.md])
```

---

## 🏛️ Architecture technique

```mermaid
flowchart LR
  U([👤 Utilisateur]) --> UI[Streamlit<br/>app.py]
  UI --> G[Orchestrateur<br/>LangGraph]
  G <--> S[(État partagé<br/>OrvanneState)]
  G --> AG[5 agents spécialisés]
  AG --> L[ChatOllama]
  L --> O[(Mistral 7B<br/>local via Ollama)]
  AG --> V[Validation<br/>Pydantic]
  AG --> OUT[/output/ : specs Kiro/]
```

### Les choix clés

- **🔒 LLM 100 % local (Mistral 7B via Ollama).** Les besoins d'une entreprise sont des données internes, parfois personnelles. Ici, rien ne sort de la machine : la confidentialité est respectée par conception, et il n'y a aucun coût d'API.
- **🧭 Orchestration avec LangGraph.** Le flux est un graphe : les agents sont les nœuds et les transitions les arêtes. Une **arête conditionnelle** décide de solliciter l'humain ou de poursuivre. Un **orchestrateur séquentiel de secours**, avec exactement le même routage, prend le relais si LangGraph ne peut pas se charger (par exemple quand une DLL est bloquée par Windows).
- **📦 État partagé.** Les agents ne communiquent pas directement : chacun lit et enrichit sa propre partie d'un état commun (`raw_files` → `extracted_docs` → `requirements` → `quality_report` → `design_doc` → `kiro_outputs`). Le flux reste ainsi simple, traçable et facile à déboguer.
- **✅ Robustesse avec Pydantic.** Les schémas valident et normalisent chaque réponse JSON du LLM : valeurs par défaut, conversion de types, nettoyage. Si une réponse est inexploitable, un **repli sans LLM** évite que le pipeline plante.
- **🧱 Architecture modulaire.** Les prompts, les agents, les outils et les schémas sont séparés. On peut changer de modèle, ajuster un prompt ou ajouter un agent sans toucher au reste.

---

## 🗂️ Structure du projet

```
orvanne-specai/
├── app.py                  # Interface Streamlit
├── agents/                 # Les 5 agents spécialisés
│   ├── document_agent.py
│   ├── business_agent.py
│   ├── quality_agent.py
│   ├── architect_agent.py
│   └── kiro_agent.py
├── orchestrator/
│   ├── graph.py            # Graphe LangGraph (+ repli séquentiel)
│   ├── state.py            # État partagé OrvanneState
│   └── routing.py          # Décision : arbitrage humain ou suite
├── llm/
│   └── mistral.py          # Client ChatOllama (JSON / Markdown)
├── tools/
│   ├── file_reader.py      # Lecture .txt / .md / .csv
│   ├── csv_parser.py       # CSV → texte lisible (pandas)
│   ├── requirement_checker.py  # Contrôles qualité déterministes
│   └── markdown_exporter.py    # Export des specs
├── models/
│   └── schemas.py          # Schémas Pydantic
├── prompts/                # Un prompt dédié par agent
├── output/                 # Spécifications Kiro générées
└── requirements.txt
```

---

## 🚀 Installation et lancement

**Prérequis :** Python 3.11 ou plus récent, et [Ollama](https://ollama.com) installé.

```bash
# 1. Environnement
python -m venv venv
venv\Scripts\activate            # Windows (Linux/macOS : source venv/bin/activate)
pip install -r requirements.txt

# 2. Modèle local
ollama pull mistral:7b-instruct
ollama serve                     # dans un autre terminal

# 3. Application
python -m streamlit run app.py
```

**Utilisation :**
1. Importez les expressions de besoin (`.txt`, `.md`, `.csv`).
2. Lancez l'analyse et suivez la progression des agents.
3. Répondez aux questions de clarification si l'agent qualité en pose.
4. Récupérez les 3 livrables Kiro dans `output/` ou depuis l'interface.

---

## 📤 Livrables générés

| Fichier | Contenu |
|---|---|
| `requirements.md` | User stories et critères d'acceptation au format **QUAND… ALORS…** (EARS) |
| `design.md` | Architecture, composants, flux de données, choix techniques |
| `tasks.md` | Plan d'implémentation découpé en tâches concrètes et traçables vers les exigences |

---

## ⚠️ Limites du MVP

Ce projet est un **prototype construit en temps limité**, dans des conditions matérielles contraintes :

- **Modèle léger :** Mistral 7B est un petit modèle. Sa compréhension fine et sa précision restent limitées pour des documents complexes.
- **Ressources réduites :** environ 6 Go de RAM disponibles.
- **Pas de GPU :** l'inférence tourne sur le CPU, si bien qu'un traitement complet des 9 documents prend **plus de 45 minutes**.
- **Pas de persistance ni de parallélisme :** tout passe par l'état en mémoire, et les documents sont traités l'un après l'autre.

Ces limites tiennent à l'environnement, pas à l'architecture. Avec un GPU ou un modèle plus grand, le même code tournerait en quelques minutes et produirait de meilleurs résultats.

---

## 🌟 Valeur ajoutée

- ✅ **Le besoin est couvert :** on passe de 9 documents bruts à des specs Kiro directement exploitables par les développeurs.
- 🤝 **Approche multi-agents :** chaque agent est spécialisé dans une seule tâche, ce qui rend chaque étape simple, testable et remplaçable, et réduit les erreurs d'un petit modèle.
- 👤 **Humain dans la boucle :** les arbitrages critiques restent entre les mains des métiers.
- 🔒 **Confidentialité :** aucune donnée ne quitte l'infrastructure.
- 🧱 **Évolutivité :** l'architecture modulaire est prête à accueillir un modèle plus puissant ou de nouveaux agents.
- ⏱️ **Gain de temps :** des heures d'analyse manuelle sont automatisées, avec une détection systématique des contradictions et des manques.

---

## 🔭 Pistes d'amélioration

- Passage à un GPU ou à un modèle plus performant (Mistral Small, Mixtral, Llama 3…)
- Traitement parallèle des documents
- Historique et traçabilité des arbitrages humains
- Connexion directe aux outils sources (messagerie, ticketing, Drive)
- Évaluation automatique de la qualité des spécifications générées
- Export direct vers un dépôt Kiro

---

## 🙏 Remerciements

Merci à **Capgemini** pour ce challenge stimulant, et à l'**UTT** pour l'organisation des **Data Days**.

> *Orvanne, ses collaborateurs et ses données sont entièrement fictifs et fournis dans le cadre du challenge.*
