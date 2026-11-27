"""Schémas Pydantic : valident et normalisent les sorties JSON du LLM."""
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
