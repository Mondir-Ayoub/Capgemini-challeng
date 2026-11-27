"""Crée l'architecture modulaire Orvanne SpecAI. Lancer depuis le dossier orvanne-specai : python build_project.py"""
from pathlib import Path

OLD_FILES = ['state.py', 'llm.py', 'agents.py', 'graph.py', 'utils.py']
FILES = {}
FILES['agents/__init__.py'] = r'''"""Les 5 agents d'Orvanne SpecAI."""
from agents.architect_agent import solution_architect
from agents.business_agent import business_analyst
from agents.document_agent import document_analyst
from agents.kiro_agent import kiro_generator
from agents.quality_agent import quality_analyst

__all__ = ["document_analyst", "business_analyst", "quality_analyst", "solution_architect", "kiro_generator"]
'''
FILES['agents/architect_agent.py'] = r'''"""Agent 4 : architecture technique et fonctionnelle (design_doc)."""
from typing import Any, Dict

from llm.mistral import ask_llm_markdown, load_prompt
from models.schemas import compact
from orchestrator.state import OrvanneState


def solution_architect(state: OrvanneState) -> Dict[str, Any]:
    report = state.get("quality_report") or {}
    reqs = state.get("requirements") or []
    ctx = {
        "requirements": [{"id": r["id"], "titre": r["titre"], "regle": r["regle_metier"], "priorite": r["priorite"]}
                         for r in reqs],
        "contradictions": report.get("contradictions", []),
        "arbitrages": report.get("decisions", ""),
    }
    design = ask_llm_markdown(load_prompt("architect_prompt"), compact(ctx))
    if not design:
        lines = ["## Vue d'ensemble", "Conception générée sans LLM (Ollama indisponible).", "",
                 "## Composants et interfaces"]
        lines += [f"- **{r['id']} – {r['titre']}** : {r['description']}" for r in reqs]
        design = "\n".join(lines)
    return {"design_doc": design}
'''
FILES['agents/business_agent.py'] = r'''"""Agent 2 : croise les documents et construit le référentiel unifié d'exigences."""
from typing import Any, Dict, List

from llm.mistral import ask_llm_json, load_prompt
from models.schemas import Requirement, as_list, compact
from orchestrator.state import OrvanneState


def _fallback_requirements(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Référentiel minimal construit sans LLM si la réponse est vide."""
    reqs, n = [], 1
    for doc in docs:
        for b in doc.get("besoins", []):
            text = b.get("besoin", "")
            if not text:
                continue
            reqs.append({
                "id": f"REQ-{n:02d}", "titre": text[:60], "description": text,
                "regle_metier": b.get("contrainte", ""),
                "priorite": str(b.get("priorite", "Moyenne")).capitalize(),
                "sources": [doc["source"]],
                "user_story": f"En tant que {doc['departement']}, je veux {text}",
                "criteres": [f"QUAND le besoin « {text[:80]} » est exprimé ALORS le système DOIT y répondre"],
            })
            n += 1
    return reqs


def business_analyst(state: OrvanneState) -> Dict[str, Any]:
    docs = state.get("extracted_docs") or []
    summary = [
        {"source": d["source"], "departement": d["departement"], "objectifs": d["objectifs"], "besoins": d["besoins"]}
        for d in docs
    ]
    data = ask_llm_json(load_prompt("business_prompt"), compact(summary))
    raw_reqs = [r for r in as_list(data.get("requirements") or data.get("items")) if isinstance(r, dict)]
    if not raw_reqs:
        raw_reqs = _fallback_requirements(docs)
    reqs = []
    for i, r in enumerate(raw_reqs, start=1):
        r = {k: v for k, v in r.items() if v is not None}
        r.setdefault("id", f"REQ-{i:02d}")
        reqs.append(Requirement(**r).model_dump())
    return {"requirements": reqs}
'''
FILES['agents/document_agent.py'] = r'''"""Agent 1 : analyse chaque document séparément."""
from typing import Any, Dict

from llm.mistral import ask_llm_json, load_prompt
from models.schemas import DocumentAnalysis, clip
from orchestrator.state import OrvanneState

MAX_DOC_CHARS = 3000  # troncature par document (RAM limitée, contexte 4096)


def document_analyst(state: OrvanneState) -> Dict[str, Any]:
    prompt = load_prompt("document_prompt")
    extracted = []
    for name, content in (state.get("raw_files") or {}).items():
        print(f"[document_analyst] {name}")
        data = ask_llm_json(prompt, f"Document : {name}\n\n{clip(content, MAX_DOC_CHARS)}")
        analysis = DocumentAnalysis(
            source=name,
            departement=data.get("departement"),
            acteurs=data.get("acteurs"),
            objectifs=data.get("objectifs"),
            besoins=data.get("besoins"),
            error=data.get("error", ""),
        )
        extracted.append(analysis.model_dump())
    return {"extracted_docs": extracted}
'''
FILES['agents/kiro_agent.py'] = r'''"""Agent 5 : génère les 3 livrables Kiro et les exporte dans output/."""
from typing import Any, Dict

from llm.mistral import ask_llm_markdown, load_prompt
from models.schemas import clip, compact
from orchestrator.state import OrvanneState
from tools.markdown_exporter import (build_design_md, build_fallback_tasks_md,
                                     build_requirements_md, export_markdown)


def kiro_generator(state: OrvanneState) -> Dict[str, Any]:
    ctx = [{"id": r["id"], "titre": r["titre"], "priorite": r["priorite"]} for r in state.get("requirements") or []]
    tasks_md = ask_llm_markdown(
        load_prompt("kiro_prompt"),
        f"Exigences : {compact(ctx)}\n\nConception :\n{clip(state.get('design_doc') or '', 2500)}",
    ) or build_fallback_tasks_md(state)
    outputs = {
        "requirements": build_requirements_md(state),
        "design": build_design_md(state),
        "tasks": tasks_md,
    }
    export_markdown(outputs)
    return {"kiro_outputs": outputs}
'''
FILES['agents/quality_agent.py'] = r'''"""Agent 3 : contradictions, doublons, manques critiques + intégration du feedback humain."""
from typing import Any, Dict

from llm.mistral import ask_llm_json, load_prompt
from models.schemas import Requirement, as_list, compact, dict_items
from orchestrator.state import OrvanneState
from tools.requirement_checker import find_duplicates, find_gaps, merge_unique

MAX_RETRIES = 2  # nombre max de boucles de clarification humaine


def _integrate_feedback(state: OrvanneState, feedback: str) -> Dict[str, Any]:
    """Arbitrage humain reçu : on l'ajoute au référentiel et on débloque le graphe."""
    reqs = list(state.get("requirements") or [])
    if not any(r.get("id") == "REQ-ARB" for r in reqs):
        reqs.append(Requirement(
            id="REQ-ARB", titre="Arbitrages métier validés",
            description="Décisions prises par le métier pour lever les contradictions détectées.",
            regle_metier=feedback, priorite="Haute", sources=["Arbitrage humain"],
            user_story="En tant que comité de pilotage, je veux que mes arbitrages s'appliquent, afin de lever les ambiguïtés.",
            criteres=[f"QUAND une règle est concernée par l'arbitrage ALORS le système DOIT appliquer : {feedback}"],
        ).model_dump())
    report = dict(state.get("quality_report") or {})
    report.update({"clarification_needed": False, "decisions": feedback})
    report.setdefault("questions", [])
    report.setdefault("contradictions", [])
    return {"requirements": reqs, "quality_report": report, "retry_count": int(state.get("retry_count") or 0) + 1}


def quality_analyst(state: OrvanneState) -> Dict[str, Any]:
    feedback = (state.get("human_feedback") or "").strip()
    if feedback:
        return _integrate_feedback(state, feedback)

    retry = int(state.get("retry_count") or 0)
    reqs = state.get("requirements") or []
    reqs_ctx = [{"id": r["id"], "titre": r["titre"], "regle": r["regle_metier"], "sources": r["sources"]} for r in reqs]
    data = ask_llm_json(load_prompt("quality_prompt"), compact(reqs_ctx))

    contradictions = dict_items(data.get("contradictions"))
    doublons = merge_unique(dict_items(data.get("doublons")), find_duplicates(reqs), "description")
    manques = merge_unique(dict_items(data.get("manques")), find_gaps(reqs), "sujet")
    questions = [str(q) for q in as_list(data.get("questions")) if str(q).strip()]
    critical = any(str(x.get("criticite", "")).lower().startswith("crit") for x in contradictions + manques)

    report = {
        "clarification_needed": bool(critical and questions and retry < MAX_RETRIES),
        "questions": questions,
        "contradictions": contradictions,
        "doublons": doublons,
        "manques": manques,
        "decisions": "",
    }
    return {"quality_report": report, "retry_count": retry}
'''
FILES['app.py'] = r'''"""Interface Streamlit d'Orvanne SpecAI."""
import streamlit as st

from orchestrator.graph import resume_with_feedback, run_pipeline
from tools.file_reader import parse_uploaded_files

st.set_page_config(page_title="Orvanne SpecAI", page_icon="🧭", layout="wide")
st.title("🧭 Orvanne SpecAI")
st.caption("Expressions de besoin → spécifications Kiro (Mistral 7B local via Ollama + LangGraph)")

if "result" not in st.session_state:
    st.session_state.result = None

uploaded = st.file_uploader("Déposez les expressions de besoin (.txt, .md, .csv)",
                            type=["txt", "md", "csv"], accept_multiple_files=True)

if st.button("🚀 Lancer l'analyse", type="primary", disabled=not uploaded):
    raw_files = parse_uploaded_files(uploaded)
    with st.spinner(f"Analyse de {len(raw_files)} documents par les agents (CPU : quelques minutes)..."):
        st.session_state.result = run_pipeline(raw_files)

result = st.session_state.result
if result:
    report = result.get("quality_report") or {}

    with st.expander(f"📄 Analyses par document ({len(result.get('extracted_docs') or [])})"):
        st.json(result.get("extracted_docs") or [])
    with st.expander(f"📋 Référentiel d'exigences ({len(result.get('requirements') or [])})", expanded=True):
        st.dataframe([{k: r[k] for k in ("id", "titre", "priorite", "regle_metier")} | {"sources": ", ".join(r["sources"])}
                      for r in result.get("requirements") or []], use_container_width=True)
    with st.expander("🔍 Rapport qualité", expanded=report.get("clarification_needed", False)):
        st.json({k: report.get(k, []) for k in ("contradictions", "doublons", "manques")})

    if report.get("clarification_needed"):
        st.warning("⚠️ Contradictions critiques détectées : un arbitrage métier est nécessaire.")
        for q in report.get("questions", []):
            st.markdown(f"- {q}")
        feedback = st.text_area("Vos arbitrages", placeholder="Ex. : le seuil de 2 % sur 30 jours glissants est retenu...")
        if st.button("✅ Valider l'arbitrage et générer les specs", disabled=not feedback.strip()):
            with st.spinner("Intégration de l'arbitrage et génération des livrables Kiro..."):
                st.session_state.result = resume_with_feedback(result, feedback)
            st.rerun()
    else:
        outputs = result.get("kiro_outputs") or {}
        if outputs.get("requirements"):
            st.success("✅ Livrables Kiro générés dans output/")
            tabs = st.tabs(["requirements.md", "design.md", "tasks.md"])
            for tab, key in zip(tabs, ("requirements", "design", "tasks")):
                with tab:
                    st.download_button(f"⬇️ Télécharger {key}.md", outputs[key], file_name=f"{key}.md",
                                       mime="text/markdown", key=f"dl_{key}")
                    st.markdown(outputs[key])
'''
FILES['llm/__init__.py'] = r'''"""Package Orvanne SpecAI."""
'''
FILES['llm/mistral.py'] = r'''"""LLM local Mistral 7B via Ollama, chargement des prompts et helpers robustes."""
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama

MODEL_NAME = "mistral:7b-instruct"
NUM_CTX = 4096  # contexte réduit : machine CPU avec peu de RAM libre
PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"

# LLM pour les agents d'analyse : sortie JSON forcée par Ollama
llm_json = ChatOllama(model=MODEL_NAME, temperature=0.1, format="json", num_ctx=NUM_CTX)

# LLM pour la génération de documents Markdown
llm_text = ChatOllama(model=MODEL_NAME, temperature=0.1, num_ctx=NUM_CTX)

_FENCE_RE = re.compile(r"^```[a-zA-Z]*\s*|\s*```$")


@lru_cache(maxsize=None)
def load_prompt(name: str) -> str:
    """Lit prompts/<name>.txt (ex. load_prompt("document_prompt"))."""
    return (PROMPTS_DIR / f"{name}.txt").read_text(encoding="utf-8").strip()


def _strip_fences(text: str) -> str:
    """Retire les balises ```json ... ``` ou ```markdown ... ``` éventuelles."""
    text = (text or "").strip()
    if text.startswith("```"):
        text = _FENCE_RE.sub("", text).strip()
    return text


def _parse_json(text: str) -> Dict[str, Any]:
    """Parse un JSON, avec repli sur le premier bloc {...} trouvé."""
    cleaned = _strip_fences(text)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise
        data = json.loads(cleaned[start:end + 1])
    if isinstance(data, list):
        return {"items": data}
    if not isinstance(data, dict):
        return {"value": data}
    return data


def ask_llm_json(system_prompt: str, user_content: str) -> Dict[str, Any]:
    """Interroge le LLM en mode JSON et retourne toujours un dict.

    En cas d'erreur (Ollama injoignable, JSON malformé), retourne
    {"error": "...", "raw": "..."} au lieu de lever une exception.
    """
    raw = ""
    try:
        response = llm_json.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_content)]
        )
        raw = response.content if isinstance(response.content, str) else str(response.content)
        return _parse_json(raw)
    except json.JSONDecodeError as exc:
        print(f"[llm] JSON malformé : {exc}")
        return {"error": f"JSON malformé : {exc}", "raw": raw}
    except Exception as exc:  # noqa: BLE001 - on ne veut jamais casser le graphe
        print(f"[llm] Erreur LLM : {exc}")
        return {"error": f"Erreur LLM : {exc}", "raw": raw}


def ask_llm_markdown(system_prompt: str, user_content: str) -> str:
    """Interroge le LLM et retourne du Markdown nettoyé ("" en cas d'erreur)."""
    try:
        response = llm_text.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_content)]
        )
        content = response.content if isinstance(response.content, str) else str(response.content)
        return _strip_fences(content)
    except Exception as exc:  # noqa: BLE001
        print(f"[llm] Erreur LLM : {exc}")
        return ""
'''
FILES['models/__init__.py'] = r'''"""Package Orvanne SpecAI."""
'''
FILES['models/schemas.py'] = r'''"""Schémas Pydantic : valident et normalisent les sorties JSON du LLM."""
import json
from typing import Any, Dict, List

from pydantic import BaseModel, Field, field_validator

MAX_CTX_CHARS = 6000


def as_list(value: Any) -> List[Any]:
    if value is None or value == "":
        return []
    return value if isinstance(value, list) else [value]


def to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "\n[...tronqué...]"


def compact(obj: Any, limit: int = MAX_CTX_CHARS) -> str:
    """JSON compact et tronqué, pour économiser le contexte du LLM."""
    return clip(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), limit)


class Besoin(BaseModel):
    besoin: str = ""
    contrainte: str = ""
    echeance: str = ""
    priorite: str = "moyenne"

    @field_validator("besoin", "contrainte", "echeance", "priorite", mode="before")
    @classmethod
    def _text(cls, v: Any) -> str:
        return to_text(v)


class DocumentAnalysis(BaseModel):
    source: str
    departement: str = "Inconnu"
    acteurs: List[str] = Field(default_factory=list)
    objectifs: List[str] = Field(default_factory=list)
    besoins: List[Besoin] = Field(default_factory=list)
    error: str = ""

    @field_validator("departement", mode="before")
    @classmethod
    def _dep(cls, v: Any) -> str:
        return to_text(v) or "Inconnu"

    @field_validator("acteurs", "objectifs", mode="before")
    @classmethod
    def _str_list(cls, v: Any) -> List[str]:
        return [to_text(x) for x in as_list(v)]

    @field_validator("besoins", mode="before")
    @classmethod
    def _besoins(cls, v: Any) -> List[Any]:
        return [b if isinstance(b, dict) else {"besoin": to_text(b)} for b in as_list(v)]


class Requirement(BaseModel):
    id: str
    titre: str = "Sans titre"
    description: str = ""
    regle_metier: str = ""
    priorite: str = "Moyenne"
    sources: List[str] = Field(default_factory=list)
    user_story: str = ""
    criteres: List[str] = Field(default_factory=list)

    @field_validator("id", "titre", "description", "regle_metier", "priorite", "user_story", mode="before")
    @classmethod
    def _text(cls, v: Any) -> str:
        return to_text(v)

    @field_validator("sources", "criteres", mode="before")
    @classmethod
    def _str_list(cls, v: Any) -> List[str]:
        return [to_text(x) for x in as_list(v)]


def dict_items(value: Any) -> List[Dict[str, Any]]:
    """Garde uniquement les éléments dict d'une liste renvoyée par le LLM."""
    return [x for x in as_list(value) if isinstance(x, dict)]
'''
FILES['orchestrator/__init__.py'] = r'''"""Package Orvanne SpecAI."""
'''
FILES['orchestrator/graph.py'] = r'''"""Graphe LangGraph : document -> business -> quality -> (pause humaine | architect -> kiro)."""
from typing import Dict

from langgraph.graph import END, StateGraph

from agents import business_analyst, document_analyst, kiro_generator, quality_analyst, solution_architect
from orchestrator.routing import CONTINUE, HUMAN_REVIEW, route_after_quality
from orchestrator.state import OrvanneState, initial_state


def build_graph(entry: str = "document_analyst"):
    """Compile le graphe. entry="quality_analyst" sert à reprendre après l'arbitrage humain."""
    g = StateGraph(OrvanneState)
    g.add_node("document_analyst", document_analyst)
    g.add_node("business_analyst", business_analyst)
    g.add_node("quality_analyst", quality_analyst)
    g.add_node("solution_architect", solution_architect)
    g.add_node("kiro_generator", kiro_generator)

    g.set_entry_point(entry)
    g.add_edge("document_analyst", "business_analyst")
    g.add_edge("business_analyst", "quality_analyst")
    g.add_conditional_edges("quality_analyst", route_after_quality, {HUMAN_REVIEW: END, CONTINUE: "solution_architect"})
    g.add_edge("solution_architect", "kiro_generator")
    g.add_edge("kiro_generator", END)
    return g.compile()


def run_pipeline(raw_files: Dict[str, str]) -> OrvanneState:
    """Lance l'analyse complète. S'arrête après quality_analyst si clarification nécessaire."""
    return build_graph().invoke(initial_state(raw_files))


def resume_with_feedback(state: OrvanneState, feedback: str) -> OrvanneState:
    """Reprend au quality_analyst avec l'arbitrage humain, puis génère les livrables."""
    new_state = dict(state)
    new_state["human_feedback"] = feedback
    return build_graph(entry="quality_analyst").invoke(new_state)
'''
FILES['orchestrator/routing.py'] = r'''"""Routage conditionnel du graphe (Human-in-the-loop)."""
from orchestrator.state import OrvanneState

HUMAN_REVIEW = "human_review"
CONTINUE = "solution_architect"


def route_after_quality(state: OrvanneState) -> str:
    """Pause pour arbitrage humain si une contradiction critique est détectée."""
    report = state.get("quality_report") or {}
    return HUMAN_REVIEW if report.get("clarification_needed") else CONTINUE
'''
FILES['orchestrator/state.py'] = r'''"""État partagé du graphe LangGraph Orvanne SpecAI."""
from typing import Any, Dict, List, TypedDict


class QualityReport(TypedDict, total=False):
    clarification_needed: bool
    questions: List[str]
    contradictions: List[Dict[str, Any]]
    doublons: List[Dict[str, Any]]
    manques: List[Dict[str, Any]]
    decisions: str


class KiroOutputs(TypedDict, total=False):
    requirements: str
    design: str
    tasks: str


class OrvanneState(TypedDict, total=False):
    raw_files: Dict[str, str]              # {nom_fichier: contenu_texte}
    extracted_docs: List[Dict[str, Any]]   # une analyse par document
    requirements: List[Dict[str, Any]]     # référentiel unifié d'exigences
    quality_report: QualityReport
    human_feedback: str
    design_doc: str
    kiro_outputs: KiroOutputs
    retry_count: int


def initial_state(raw_files: Dict[str, str]) -> OrvanneState:
    """Construit un état initial propre à partir des fichiers lus."""
    return OrvanneState(
        raw_files=raw_files,
        extracted_docs=[],
        requirements=[],
        quality_report={"clarification_needed": False, "questions": [], "contradictions": []},
        human_feedback="",
        design_doc="",
        kiro_outputs={"requirements": "", "design": "", "tasks": ""},
        retry_count=0,
    )
'''
FILES['output/.gitkeep'] = r''''''
FILES['prompts/architect_prompt.txt'] = r'''Tu es Solution Architect. Rédige en français le document de conception Markdown (format Kiro design.md)
avec EXACTEMENT ces sections :
## Vue d'ensemble
## Architecture (inclure un diagramme mermaid flowchart)
## Composants et interfaces (rôle, entrées, sorties, exigences couvertes REQ-xx)
## Modèles de données
## Flux de données
## Stack technique
## Sécurité et conformité RGPD
## Gestion des erreurs
## Stratégie de test
Sois concret et relie chaque composant aux exigences. Pas d'introduction ni de conclusion hors sections.
'''
FILES['prompts/business_prompt.txt'] = r'''Tu es Business Analyst senior. À partir des analyses de documents de plusieurs départements,
construis un référentiel UNIFIÉ d'exigences : fusionne les besoins identiques, garde les sources.
Maximum 12 exigences. Réponds UNIQUEMENT en JSON :
{"requirements": [{"id": "REQ-01", "titre": "str", "description": "str", "regle_metier": "str",
 "priorite": "Haute|Moyenne|Basse", "sources": ["B01..."], "user_story": "En tant que ..., je veux ..., afin de ...",
 "criteres": ["QUAND ... ALORS le système DOIT ..."]}]}
'''
FILES['prompts/document_prompt.txt'] = r'''Tu es analyste métier chez Orvanne (e-commerce et logistique, entrepôts E1, E2, E3, marketplace).
Analyse UNE expression de besoin et réponds UNIQUEMENT en JSON avec ce schéma exact :
{"departement": "str", "acteurs": ["str"], "objectifs": ["str"],
 "besoins": [{"besoin": "str", "contrainte": "str", "echeance": "str", "priorite": "haute|moyenne|basse"}]}
Reste factuel, n'invente rien, reprends les chiffres, seuils et délais exacts du texte.
'''
FILES['prompts/kiro_prompt.txt'] = r'''Tu es Tech Lead. Produis un plan d'implémentation Markdown au format Kiro tasks.md, en français.
Format STRICT, rien d'autre :
# Plan d'implémentation
- [ ] 1. Titre de la tâche
  - sous-étape concrète
  - _Exigences : REQ-01, REQ-02_
- [ ] 2. ...
8 à 12 tâches, ordonnées (socle, données, fonctionnalités, sécurité, tests). Chaque tâche cite ses exigences.
'''
FILES['prompts/quality_prompt.txt'] = r'''Tu es Quality Analyst. Vérifie le référentiel d'exigences :
1) contradictions entre départements (seuils, délais, règles incompatibles),
2) doublons, 3) manques critiques (sécurité, RGPD, durée de conservation, droits d'accès, traçabilité).
Réponds UNIQUEMENT en JSON :
{"contradictions": [{"exigences": ["REQ-01","REQ-04"], "departements": ["str"], "description": "str", "criticite": "critique|majeure|mineure"}],
 "doublons": [{"exigences": ["REQ-02","REQ-07"], "description": "str"}],
 "manques": [{"sujet": "str", "description": "str", "criticite": "critique|majeure|mineure"}],
 "questions": ["question précise à poser au métier pour trancher"]}
'''
FILES['requirements.txt'] = r'''streamlit
langgraph
langchain
langchain-core
langchain-ollama
pydantic
pandas
'''
FILES['tools/__init__.py'] = r'''"""Package Orvanne SpecAI."""
'''
FILES['tools/csv_parser.py'] = r'''"""Conversion d'un CSV en texte lisible par le LLM."""
import io

import pandas as pd


def detect_separator(text: str) -> str:
    header = text.splitlines()[0] if text.strip() else ""
    return ";" if header.count(";") >= header.count(",") else ","


def csv_to_text(text: str) -> str:
    """Une ligne par enregistrement : « colonne: valeur | colonne: valeur »."""
    df = pd.read_csv(io.StringIO(text), sep=detect_separator(text), dtype=str, keep_default_na=False)
    lines = [f"Tableau de {len(df)} lignes. Colonnes : {', '.join(df.columns)}"]
    for _, row in df.iterrows():
        fields = [f"{col}: {str(val).strip()}" for col, val in row.items() if str(val).strip()]
        lines.append("- " + " | ".join(fields))
    return "\n".join(lines)
'''
FILES['tools/file_reader.py'] = r'''"""Lecture des fichiers (Streamlit ou disque) : .txt, .md, .csv."""
from pathlib import Path
from typing import Dict, Iterable

from tools.csv_parser import csv_to_text

SUPPORTED_EXTENSIONS = (".txt", ".md", ".csv")


def decode_bytes(data: bytes) -> str:
    """Décode en UTF-8 (BOM toléré), avec repli en latin-1."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def file_to_text(name: str, data: bytes) -> str:
    text = decode_bytes(data)
    if name.lower().endswith(".csv") and text.strip():
        try:
            text = csv_to_text(text)
        except Exception as exc:  # noqa: BLE001 - on garde le texte brut
            print(f"[file_reader] CSV illisible ({name}) : {exc}")
    return text.strip()


def parse_uploaded_files(uploaded_files: Iterable) -> Dict[str, str]:
    """Retourne {nom_fichier: contenu_texte} pour les fichiers Streamlit reçus."""
    result: Dict[str, str] = {}
    for uploaded in uploaded_files or []:
        if uploaded.name.lower().endswith(SUPPORTED_EXTENSIONS):
            result[uploaded.name] = file_to_text(uploaded.name, uploaded.getvalue())
    return result


def read_folder(folder: str) -> Dict[str, str]:
    """Variante disque : lit tous les fichiers supportés d'un dossier (hors README)."""
    result: Dict[str, str] = {}
    for path in sorted(Path(folder).iterdir()):
        if path.suffix.lower() in SUPPORTED_EXTENSIONS and path.stem.upper() != "README":
            result[path.name] = file_to_text(path.name, path.read_bytes())
    return result
'''
FILES['tools/markdown_exporter.py'] = r'''"""Construction et export des 3 livrables Kiro (requirements, design, tasks)."""
from pathlib import Path
from typing import Any, Dict

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def build_requirements_md(state: Dict[str, Any]) -> str:
    reqs = state.get("requirements") or []
    report = state.get("quality_report") or {}
    out = ["# Document d'exigences", "", "## Introduction", "",
           "Spécification consolidée à partir des expressions de besoin d'Orvanne "
           f"({len(state.get('raw_files') or {})} documents sources).", ""]
    if report.get("decisions"):
        out += ["**Arbitrages métier intégrés :** " + report["decisions"], ""]
    out += ["## Exigences", ""]
    for i, r in enumerate(reqs, start=1):
        out += [f"### Exigence {i} : {r['titre']} ({r['id']})", "",
                f"**Priorité :** {r['priorite']} · **Sources :** {', '.join(r['sources']) or 'n/a'}", "",
                f"**User Story :** {r['user_story'] or r['description']}", "",
                f"**Règle métier :** {r['regle_metier'] or 'n/a'}", "",
                "#### Critères d'acceptation", ""]
        criteres = r["criteres"] or [f"QUAND {r['description']} ALORS le système DOIT le permettre"]
        out += [f"{j}. {c}" for j, c in enumerate(criteres, start=1)]
        out.append("")
    return "\n".join(out)


def build_design_md(state: Dict[str, Any]) -> str:
    report = state.get("quality_report") or {}
    out = ["# Document de conception", "", state.get("design_doc") or "", ""]
    contradictions = report.get("contradictions") or []
    manques = report.get("manques") or []
    if contradictions or manques:
        out += ["## Points de vigilance qualité", ""]
        out += [f"- **Contradiction** ({', '.join(map(str, c.get('exigences', [])))}) : {c.get('description', '')}"
                for c in contradictions]
        out += [f"- **Manque** ({m.get('sujet', '')}) : {m.get('description', '')}" for m in manques]
        out.append("")
    return "\n".join(out)


def build_fallback_tasks_md(state: Dict[str, Any]) -> str:
    out = ["# Plan d'implémentation", "", "- [ ] 1. Mettre en place le socle technique", "  - _Exigences : toutes_"]
    for i, r in enumerate(state.get("requirements") or [], start=2):
        out += [f"- [ ] {i}. Implémenter {r['titre']}", f"  - {r['description']}", f"  - _Exigences : {r['id']}_"]
    return "\n".join(out)


def export_markdown(outputs: Dict[str, str]) -> Dict[str, str]:
    """Écrit output/requirements.md, design.md, tasks.md et renvoie leurs chemins."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key, content in outputs.items():
        path = OUTPUT_DIR / f"{key}.md"
        path.write_text(content, encoding="utf-8")
        paths[key] = str(path)
    return paths
'''
FILES['tools/requirement_checker.py'] = r'''"""Contrôles déterministes qui complètent l'analyse qualité du LLM."""
import re
import unicodedata
from typing import Any, Dict, List

RGPD_KEYWORDS = ("rgpd", "donnees personnelles", "consentement", "conservation", "anonymis", "pseudonymis")
SECURITY_KEYWORDS = ("securite", "authentification", "droits d'acces", "habilitation", "chiffr", "tracabilite", "journal")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", text).strip()


def find_duplicates(requirements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Exigences dont le titre normalisé est identique."""
    seen: Dict[str, str] = {}
    duplicates = []
    for r in requirements:
        key = _norm(r.get("titre", ""))
        if not key:
            continue
        if key in seen:
            duplicates.append({"exigences": [seen[key], r["id"]], "description": f"Titre identique : {r['titre']}"})
        else:
            seen[key] = r["id"]
    return duplicates


def find_gaps(requirements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Signale l'absence d'exigence RGPD ou sécurité dans tout le référentiel."""
    corpus = _norm(" ".join(f"{r.get('titre', '')} {r.get('description', '')} {r.get('regle_metier', '')}"
                            for r in requirements))
    gaps = []
    if not any(k in corpus for k in RGPD_KEYWORDS):
        gaps.append({"sujet": "RGPD", "criticite": "majeure",
                     "description": "Aucune exigence sur les données personnelles (base légale, conservation, droits)."})
    if not any(k in corpus for k in SECURITY_KEYWORDS):
        gaps.append({"sujet": "Sécurité", "criticite": "majeure",
                     "description": "Aucune exigence sur les droits d'accès, l'authentification ou la traçabilité."})
    return gaps


def merge_unique(llm_items: List[Dict[str, Any]], rule_items: List[Dict[str, Any]], key: str) -> List[Dict[str, Any]]:
    """Fusionne les résultats LLM et déterministes sans doublon sur `key`."""
    known = {_norm(str(x.get(key, ""))) for x in llm_items}
    return llm_items + [x for x in rule_items if _norm(str(x.get(key, ""))) not in known]
'''

for old in OLD_FILES:
    if Path(old).is_file():
        Path(old).unlink()
        print('supprimé :', old)
for rel, content in FILES.items():
    path = Path(rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    print('écrit    :', rel)
print('OK :', len(FILES), 'fichiers. Lancez : streamlit run app.py')