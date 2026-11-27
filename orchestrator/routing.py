"""Routage conditionnel du graphe (Human-in-the-loop)."""
from orchestrator.state import OrvanneState

HUMAN_REVIEW = "human_review"
CONTINUE = "solution_architect"


def route_after_quality(state: OrvanneState) -> str:
    """Pause pour arbitrage humain si une contradiction critique est détectée."""
    report = state.get("quality_report") or {}
    return HUMAN_REVIEW if report.get("clarification_needed") else CONTINUE
