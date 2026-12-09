"""Page de dépôt de PDF (Ingress) et petite API."""
from __future__ import annotations

import os
import tempfile

from flask import Flask, jsonify, render_template, request

from .ingest import ingest_file
from .publish import METRIC_NAMES, person_label
from .store import Store


def create_app(store: Store, on_change) -> Flask:
    app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), "templates"))
    app.json.sort_keys = False  # garde l'ordre Sécu, Génération, reste à charge
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/upload")
    def upload():
        results = []
        for f in request.files.getlist("files"):
            if not f.filename.lower().endswith(".pdf"):
                results.append({"file": f.filename, "status": "ignoré : ce n'est pas un PDF",
                                "new": 0, "known": 0, "warnings": []})
                continue
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "releve.pdf")
                f.save(path)
                results.append(ingest_file(store, path, filename=os.path.basename(f.filename)))
        if any(r["status"] == "importé" for r in results):
            on_change()
        return jsonify(results)

    @app.get("/api/summary")
    def summary():
        data = store.monthly()
        return jsonify({
            "persons": {p: person_label(p) for p in sorted(data, key=lambda x: (x == "foyer", x))},
            "metrics": METRIC_NAMES,
            "monthly": data,
            "documents": store.documents(),
            "last_payment": store.last_payment(),
        })

    @app.post("/api/republish")
    def republish():
        on_change()
        return jsonify({"status": "ok"})

    return app
