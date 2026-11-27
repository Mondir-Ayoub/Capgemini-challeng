"""État partagé du graphe LangGraph Orvanne SpecAI."""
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
