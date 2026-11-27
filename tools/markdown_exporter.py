"""Construction et export des 3 livrables Kiro (requirements, design, tasks)."""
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
