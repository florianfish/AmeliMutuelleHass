"""Récapitulatif de remboursements frais de santé de la mutuelle Génération."""
from __future__ import annotations

import re

from .common import WS, Line, ParseResult, fr_date, number_lines

N = r"(\d+\.\d{2})"
ROW = re.compile(rf"^(\d{{2}}/\d{{2}}/\d{{4}}) (.+?) {N} (\d+) {N} {N} {N} {N}(?: TP PEC ROC)?$")
# Type de soin coupé sur deux lignes : "PROPHYLAXIE" / "date nombres..." / "DENTAIRE"
ROW_NO_LABEL = re.compile(rf"^(\d{{2}}/\d{{2}}/\d{{4}}) {N} (\d+) {N} {N} {N} {N}(?: TP PEC ROC)?(?: (.+))?$")
TEXT_ONLY = re.compile(r"^[A-ZÉ' ]+$")
SURCOMPL = re.compile(r"^dont ([\d.]+)€ au titre de la surcomplémentaire")
PERSON = re.compile(r"^Pour (\w+)$")
PAY_TIERS = re.compile(
    r"^La somme de ([\d.]+) euros a été directement versée au professionnel de santé : (.+)$")
PAY_VIR = re.compile(r"^Nous vous avons versé le (\d{2}/\d{2}/\d{4}) la somme de ([\d.]+)€")
GLUED = re.compile(r"(\s\d+\.\d{2})(\d{2})(\s\d+\.\d{2}\s)")  # "70.0060" -> "70.00 60"
SKIP = re.compile(
    r"^(PRESTATIONS|REMBOURSEMENTS|Sécurité Sociale|du soin|\* Autre|SAS AU|Code APE|- Relevant|"
    r"Date|VOS REF|MR |N° |Pour le compte|\d{5} |\d+ RUE|RÉCAPITULATIF|Période|Edité|Taux|Montant|Coût)")


def parse(text: str) -> ParseResult:
    res = ParseResult("generation")
    m = re.search(r"Période du (\d{2}/\d{2}/\d{4})", text)
    if m:
        res.period = fr_date(m.group(1))[:7]

    lines = [WS.sub(" ", ln.replace("\f", "")).strip() for ln in text.split("\n")]
    lines = [GLUED.sub(r"\1 \2\3", ln) for ln in lines if ln]
    lines = [ln for ln in lines if not SKIP.match(ln)]

    person = ""
    prefix = ""
    pending: list[Line] = []
    i = 0

    def settle(pay_date: str, dest: str, kind: str, amount: float) -> None:
        total = round(sum(ln.amount for ln in pending), 2)
        if abs(total - amount) > 0.01:
            res.warnings.append(
                f"Paiement {dest} {pay_date or ''} : {amount:.2f} € annoncé, {total:.2f} € lu")
        for ln in pending:
            ln.pay_date, ln.dest, ln.kind = pay_date, dest, kind
            res.lines.append(ln)
        pending.clear()

    while i < len(lines):
        s = lines[i]
        i += 1
        if (m := PERSON.match(s)):
            person, prefix = m.group(1).lower(), ""
            continue
        if TEXT_ONLY.match(s) and i < len(lines) and re.match(r"^\d{2}/\d{2}/\d{4} \d", lines[i]):
            prefix = s
            continue
        if re.match(r"^\d{2}/\d{2}/\d{4} ", s):
            ln = None
            if (m := ROW.match(s)):
                g = m.groups()
                ln = Line("generation", person, fr_date(g[0]), g[1].strip(), float(g[5]),
                          cost=float(g[2]), rate=int(g[3]), secu=float(g[4]), reste=float(g[7]))
            elif (m := ROW_NO_LABEL.match(s)):
                g = m.groups()
                label = f"{prefix} {g[7] or ''}".strip()
                ln = Line("generation", person, fr_date(g[0]), label, float(g[4]),
                          cost=float(g[1]), rate=int(g[2]), secu=float(g[3]), reste=float(g[6]))
            elif i < len(lines) and (m := ROW.match(f"{s} {lines[i]}")):
                g = m.groups()
                ln = Line("generation", person, fr_date(g[0]), g[1].strip(), float(g[5]),
                          cost=float(g[2]), rate=int(g[3]), secu=float(g[4]), reste=float(g[7]))
                i += 1
            prefix = ""
            if ln is None:
                res.warnings.append(f"Ligne non reconnue : {s[:60]}")
                continue
            if i < len(lines) and (m := SURCOMPL.match(lines[i])):
                ln.surcompl = float(m.group(1))
                i += 1
            pending.append(ln)
        elif (m := PAY_TIERS.match(s)):
            settle("", m.group(2).strip(), "tiers_payant", float(m.group(1)))
        elif (m := PAY_VIR.match(s)):
            settle(fr_date(m.group(1)), "assuré", "virement", float(m.group(2)))

    if pending:
        res.warnings.append(f"{len(pending)} ligne(s) sans paiement rattaché ignorées")
    number_lines(res.lines)
    return res
