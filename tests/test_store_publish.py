import hashlib
import io
from datetime import datetime

from fixtures import AMELI, GENERATION
from remb import publish, web
from remb.parsers import parse_text
from remb.store import Store


def make_store():
    s = Store(":memory:")
    for text, name in ((AMELI, "a.pdf"), (GENERATION, "g.pdf")):
        r = parse_text(text)
        s.add_document(hashlib.sha256(text.encode()).hexdigest(), name, r.doc_type, r.period, r.lines)
    return s


def test_reimport_sans_doublon():
    s = make_store()
    r = parse_text(GENERATION)
    new, known = s.add_document("autre-hash", "g2.pdf", r.doc_type, r.period, r.lines)
    assert (new, known) == (0, len(r.lines))  # relevé cumulatif : rien de neuf


def test_totaux_mensuels_et_foyer():
    m = make_store().monthly()
    assert m["bob"]["secu"] == {"2026-03": 42.12}
    assert m["alice"]["secu"]["2026-03"] == round(6.40 + 7.16 + 8.40, 2)
    assert m["bob"]["generation"] == {"2025-12": 7.95, "2026-03": 6.38, "2026-06": 58.44}
    assert m["alice"]["reste"]["2026-03"] == 10.6
    assert m["foyer"]["secu"]["2026-03"] == round(42.12 + 6.40 + 7.16 + 8.40, 2)
    assert m["alice"]["generation"] == {"2026-03": 12.86}


def test_entites_annee_et_mois():
    ents = publish.entity_values(make_store().monthly(), datetime(2026, 3, 20))
    e = ents["remb_bob_secu_annee"]
    assert e["state"] == 42.12 and e["attrs"]["par_mois"] == {"2026-03": 42.12}
    assert ents["remb_bob_secu_mois"]["state"] == 42.12
    assert publish.entity_values(make_store().monthly(), datetime(2026, 4, 2))["remb_bob_secu_mois"]["state"] == 0.0
    payload = publish.discovery_payload("remb_bob_secu_annee", e)
    assert payload["unit_of_measurement"] == "EUR" and payload["device_class"] == "monetary"
    assert payload["name"] == "Bob remboursé Sécu (année)"


def test_serie_statistiques_cumulee():
    series = dict((m["statistic_id"], s) for m, s in publish.statistics_series(
        make_store().monthly(), datetime(2026, 6, 15, tzinfo=publish.TZ)))
    gen = series["remboursements:bob_generation"]
    # décembre 2025 -> juin 2026, un point par mois, somme cumulée
    assert len(gen) == 7
    assert gen[0]["sum"] == 7.95 and gen[-1]["sum"] == round(7.95 + 6.38 + 58.44, 2)
    assert all(p["start"].endswith("+00:00") for p in gen)


def test_upload_web(monkeypatch):
    s = Store(":memory:")
    calls = []
    monkeypatch.setattr("remb.ingest.parse_pdf", lambda path: parse_text(AMELI))
    client = web.create_app(s, lambda: calls.append(1)).test_client()
    data = {"files": [(io.BytesIO(b"%PDF-1 un"), "releve.pdf"), (io.BytesIO(b"x"), "notes.txt")]}
    res = client.post("/api/upload", data=data, content_type="multipart/form-data").get_json()
    assert res[0]["status"] == "importé" and res[0]["new"] > 0
    assert res[1]["status"].startswith("ignoré")
    again = client.post("/api/upload", data={"files": [(io.BytesIO(b"%PDF-1 un"), "releve.pdf")]},
                        content_type="multipart/form-data").get_json()
    assert again[0]["status"] == "déjà importé"
    assert len(calls) == 1
    summary = client.get("/api/summary").get_json()
    assert summary["persons"]["foyer"] == "Foyer" and summary["monthly"]["bob"]["secu"]["2026-03"] == 42.12
    assert list(summary["metrics"]) == ["secu", "generation", "reste"]
    assert client.get("/").status_code == 200


def test_reste_detail():
    from remb.publish import reste_detail_values
    lines = [{"date": "2026-10-02", "personne": "bob", "acte": "Soin", "reste": 10.6},
             {"date": "2026-06-05", "personne": "alice", "acte": "Autre", "reste": 11.6}]
    count, attrs = reste_detail_values(lines)
    assert count == 2 and attrs["total"] == 22.2 and attrs["lignes"][0]["acte"] == "Soin"
