"""Lecture des fichiers (Streamlit ou disque) : .txt, .md, .csv."""
from pathlib import Path
from typing import Dict, Iterable

from tools.csv_parser import csv_to_text

SUPPORTED_EXTENSIONS = (".txt", ".md", ".csv")


def decode_bytes(data: bytes) -> str:
    """Décode en UTF-8 (BOM toléré), avec repli en latin-1."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def file_to_text(name: str, data: bytes) -> str:
    text = decode_bytes(data)
    if name.lower().endswith(".csv") and text.strip():
        try:
            text = csv_to_text(text)
        except Exception as exc:  # noqa: BLE001 - on garde le texte brut
            print(f"[file_reader] CSV illisible ({name}) : {exc}")
    return text.strip()


def parse_uploaded_files(uploaded_files: Iterable) -> Dict[str, str]:
    """Retourne {nom_fichier: contenu_texte} pour les fichiers Streamlit reçus."""
    result: Dict[str, str] = {}
    for uploaded in uploaded_files or []:
        if uploaded.name.lower().endswith(SUPPORTED_EXTENSIONS):
            result[uploaded.name] = file_to_text(uploaded.name, uploaded.getvalue())
    return result


def read_folder(folder: str) -> Dict[str, str]:
    """Variante disque : lit tous les fichiers supportés d'un dossier (hors README)."""
    result: Dict[str, str] = {}
    for path in sorted(Path(folder).iterdir()):
        if path.suffix.lower() in SUPPORTED_EXTENSIONS and path.stem.upper() != "README":
            result[path.name] = file_to_text(path.name, path.read_bytes())
    return result
