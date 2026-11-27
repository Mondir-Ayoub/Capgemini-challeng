"""Agent 1 : analyse chaque document séparément."""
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
