"""Agent 2 : croise les documents et construit le référentiel unifié d'exigences."""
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
