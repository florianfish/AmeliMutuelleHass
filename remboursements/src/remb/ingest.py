"""Import d'un PDF : détection du type, lecture, enregistrement sans doublon."""
from __future__ import annotations

import hashlib
import os
import shutil

from .parsers import parse_pdf
from .store import Store


def ingest_file(store: Store, path: str, filename: str | None = None) -> dict:
    name = filename or os.path.basename(path)
    with open(path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    if store.has_document(sha):
        return {"file": name, "status": "déjà importé", "new": 0, "known": 0, "warnings": []}
    try:
        res = parse_pdf(path)
    except Exception as exc:  # fichier illisible ou non reconnu
        return {"file": name, "status": f"erreur : {exc}", "new": 0, "known": 0, "warnings": []}
    new, known = store.add_document(sha, name, res.doc_type, res.period, res.lines)
    return {"file": name, "status": "importé", "type": res.doc_type, "new": new,
            "known": known, "warnings": res.warnings}


def archive(path: str) -> None:
    """Range le PDF traité dans un sous-dossier « traites » à côté de lui."""
    folder = os.path.join(os.path.dirname(path), "traites")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, os.path.basename(path))
    n = 1
    while os.path.exists(dest):
        root, ext = os.path.splitext(os.path.basename(path))
        dest = os.path.join(folder, f"{root}-{n}{ext}")
        n += 1
    shutil.move(path, dest)
