"""Agent 3 : contradictions, doublons, manques critiques + intégration du feedback humain."""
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
