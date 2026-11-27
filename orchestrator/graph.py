"""Graphe : document -> business -> quality -> (pause humaine | architect -> kiro).
 
Utilise LangGraph si possible. Si une DLL est bloquée par Windows (Smart App Control),
bascule sur un orchestrateur séquentiel minimal avec exactement le même routage.
"""
from typing import Callable, Dict
 
from agents import business_analyst, document_analyst, kiro_generator, quality_analyst, solution_architect
from orchestrator.routing import CONTINUE, HUMAN_REVIEW, route_after_quality
from orchestrator.state import OrvanneState, initial_state
 
try:
    from langgraph.graph import END, StateGraph
    LANGGRAPH_AVAILABLE = True
except (ImportError, OSError) as exc:  # DLL bloquée (ormsgpack, xxhash, ...)
    print(f"[graph] LangGraph indisponible ({exc}) : orchestrateur séquentiel utilisé")
    END, StateGraph, LANGGRAPH_AVAILABLE = "__end__", None, False
 
NODES: Dict[str, Callable[[OrvanneState], dict]] = {
    "document_analyst": document_analyst,
    "business_analyst": business_analyst,
    "quality_analyst": quality_analyst,
    "solution_architect": solution_architect,
    "kiro_generator": kiro_generator,
}
EDGES = {
    "document_analyst": "business_analyst",
    "business_analyst": "quality_analyst",
    "solution_architect": "kiro_generator",
    "kiro_generator": END,
}
 
 
class SequentialGraph:
    """Repli sans LangGraph : même API invoke(state) -> state."""
 
    def __init__(self, entry: str):
        self.entry = entry
 
    def invoke(self, state: OrvanneState) -> OrvanneState:
        current, node = dict(state), self.entry
        while node != END:
            print(f"[graph] -> {node}")
            current.update(NODES[node](current))
            if node == "quality_analyst":
                node = END if route_after_quality(current) == HUMAN_REVIEW else CONTINUE
            else:
                node = EDGES[node]
        return current
 
 
def build_graph(entry: str = "document_analyst"):
    """Compile le graphe. entry="quality_analyst" sert à reprendre après l'arbitrage humain."""
    if not LANGGRAPH_AVAILABLE:
        return SequentialGraph(entry)
    g = StateGraph(OrvanneState)
    for name, fn in NODES.items():
        g.add_node(name, fn)
    g.set_entry_point(entry)
    for src, dst in EDGES.items():
        g.add_edge(src, dst)
    g.add_conditional_edges("quality_analyst", route_after_quality, {HUMAN_REVIEW: END, CONTINUE: "solution_architect"})
    return g.compile()
 
 
def run_pipeline(raw_files: Dict[str, str]) -> OrvanneState:
    """Lance l'analyse complète. S'arrête après quality_analyst si clarification nécessaire."""
    return build_graph().invoke(initial_state(raw_files))
 
 
def resume_with_feedback(state: OrvanneState, feedback: str) -> OrvanneState:
    """Reprend au quality_analyst avec l'arbitrage humain, puis génère les livrables."""
    new_state = dict(state)
    new_state["human_feedback"] = feedback
    return build_graph(entry="quality_analyst").invoke(new_state)
 