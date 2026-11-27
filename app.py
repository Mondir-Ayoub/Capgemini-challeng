


"""Interface Streamlit d'Orvanne SpecAI."""
import streamlit as st

from orchestrator.graph import resume_with_feedback, run_pipeline
from tools.file_reader import parse_uploaded_files

st.set_page_config(page_title="Orvanne SpecAI", page_icon="🧭", layout="wide")
st.title("🧭 Orvanne SpecAI")
st.caption("Expressions de besoin → spécifications Kiro (Mistral 7B local via Ollama + LangGraph)")

if "result" not in st.session_state:
    st.session_state.result = None

uploaded = st.file_uploader("Déposez les expressions de besoin (.txt, .md, .csv)",
                            type=["txt", "md", "csv"], accept_multiple_files=True)

if st.button("🚀 Lancer l'analyse", type="primary", disabled=not uploaded):
    raw_files = parse_uploaded_files(uploaded)
    with st.spinner(f"Analyse de {len(raw_files)} documents par les agents (CPU : quelques minutes)..."):
        st.session_state.result = run_pipeline(raw_files)

result = st.session_state.result
if result:
    report = result.get("quality_report") or {}

    with st.expander(f"📄 Analyses par document ({len(result.get('extracted_docs') or [])})"):
        st.json(result.get("extracted_docs") or [])
    with st.expander(f"📋 Référentiel d'exigences ({len(result.get('requirements') or [])})", expanded=True):
        st.dataframe([{k: r[k] for k in ("id", "titre", "priorite", "regle_metier")} | {"sources": ", ".join(r["sources"])}
                      for r in result.get("requirements") or []], use_container_width=True)
    with st.expander("🔍 Rapport qualité", expanded=report.get("clarification_needed", False)):
        st.json({k: report.get(k, []) for k in ("contradictions", "doublons", "manques")})

    if report.get("clarification_needed"):
        st.warning("⚠️ Contradictions critiques détectées : un arbitrage métier est nécessaire.")
        for q in report.get("questions", []):
            st.markdown(f"- {q}")
        feedback = st.text_area("Vos arbitrages", placeholder="Ex. : le seuil de 2 % sur 30 jours glissants est retenu...")
        if st.button("✅ Valider l'arbitrage et générer les specs", disabled=not feedback.strip()):
            with st.spinner("Intégration de l'arbitrage et génération des livrables Kiro..."):
                st.session_state.result = resume_with_feedback(result, feedback)
            st.rerun()
    else:
        outputs = result.get("kiro_outputs") or {}
        if outputs.get("requirements"):
            st.success("✅ Livrables Kiro générés dans output/")
            tabs = st.tabs(["requirements.md", "design.md", "tasks.md"])
            for tab, key in zip(tabs, ("requirements", "design", "tasks")):
                with tab:
                    st.download_button(f"⬇️ Télécharger {key}.md", outputs[key], file_name=f"{key}.md",
                                       mime="text/markdown", key=f"dl_{key}")
                    st.markdown(outputs[key])
