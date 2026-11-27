"""Conversion d'un CSV en texte lisible par le LLM."""
import io

import pandas as pd


def detect_separator(text: str) -> str:
    header = text.splitlines()[0] if text.strip() else ""
    return ";" if header.count(";") >= header.count(",") else ","


def csv_to_text(text: str) -> str:
    """Une ligne par enregistrement : « colonne: valeur | colonne: valeur »."""
    df = pd.read_csv(io.StringIO(text), sep=detect_separator(text), dtype=str, keep_default_na=False)
    lines = [f"Tableau de {len(df)} lignes. Colonnes : {', '.join(df.columns)}"]
    for _, row in df.iterrows():
        fields = [f"{col}: {str(val).strip()}" for col, val in row.items() if str(val).strip()]
        lines.append("- " + " | ".join(fields))
    return "\n".join(lines)
