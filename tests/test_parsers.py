import pytest

from fixtures import AMELI, GENERATION
from remb.parsers import parse_text


def test_detection_et_erreur():
    assert parse_text(AMELI).doc_type == "ameli"
    assert parse_text(GENERATION).doc_type == "generation"
    with pytest.raises(ValueError):
        parse_text("texte sans rapport")


def test_ameli_montants_par_paiement():
    res = parse_text(AMELI)
    assert res.warnings == []
    by_pay = {}
    for ln in res.lines:
        by_pay.setdefault((ln.pay_date, ln.dest, ln.person), 0.0)
        by_pay[(ln.pay_date, ln.dest, ln.person)] += ln.amount
    assert round(by_pay[("2026-03-16", "assuré", "bob")], 2) == 42.12
    # 10,40 - 2,00 (PFH) - 2,00 (franchise prélevée en différé) = 6,40
    assert round(by_pay[("2026-03-05", "assuré", "alice")], 2) == 6.40
    # la franchise « pour information » n'est pas déduite deux fois
    assert round(by_pay[("2026-03-06", "PHARMACIE DU PORT", "alice")], 2) == 7.16
    # destinataire coupé sur deux lignes
    assert round(by_pay[("2026-03-10", "LBM LABO DES TESTS", "alice")], 2) == 8.40
    assert all(ln.month == ln.pay_date[:7] for ln in res.lines)


def test_generation_lignes_et_paiements():
    res = parse_text(GENERATION)
    assert res.warnings == []
    assert len(res.lines) == 7
    labels = {ln.label for ln in res.lines}
    assert "ACTE D'IMAGERIE DENTAIRE" in labels
    assert "CONSULTATION SPECIALISTE" in labels
    appar = next(ln for ln in res.lines if ln.label == "APPAREILLAGE")
    assert (appar.cost, appar.rate, appar.amount, appar.surcompl, appar.reste) == (70.0, 60, 58.44, 38.24, 2.9)
    assert appar.kind == "virement" and appar.pay_date == "2026-06-22"
    tp = [ln for ln in res.lines if ln.kind == "tiers_payant"]
    assert {ln.dest for ln in tp} == {"PHARMACIE DU PORT", "CLINIQUE EXEMPLE"}
    assert all(ln.pay_date == "" for ln in tp)
    # sans date de paiement, le mois est celui du soin
    assert next(ln for ln in tp if ln.dest == "CLINIQUE EXEMPLE").month == "2025-12"
    # deux lignes identiques le même jour restent distinctes
    imagerie = [ln for ln in res.lines if ln.label == "ACTE D'IMAGERIE DENTAIRE"]
    assert sorted(ln.occurrence for ln in imagerie) == [0, 1]
