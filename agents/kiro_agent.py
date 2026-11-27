"""Agent 5 : génère les 3 livrables Kiro et les exporte dans output/."""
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
