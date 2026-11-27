"""Les 5 agents d'Orvanne SpecAI."""
from agents.architect_agent import solution_architect
from agents.business_agent import business_analyst
from agents.document_agent import document_analyst
from agents.kiro_agent import kiro_generator
from agents.quality_agent import quality_analyst

__all__ = ["document_analyst", "business_analyst", "quality_analyst", "solution_architect", "kiro_generator"]
