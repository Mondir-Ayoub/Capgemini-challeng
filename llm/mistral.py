"""LLM local Mistral 7B via Ollama, chargement des prompts et helpers robustes."""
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
