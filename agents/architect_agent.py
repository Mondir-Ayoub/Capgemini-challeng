"""Agent 4 : architecture technique et fonctionnelle (design_doc)."""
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
