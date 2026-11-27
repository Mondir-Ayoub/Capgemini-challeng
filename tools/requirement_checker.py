"""Contrôles déterministes qui complètent l'analyse qualité du LLM."""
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
