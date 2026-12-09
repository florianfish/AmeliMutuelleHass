"""Relevé mensuel de remboursements de l'Assurance Maladie (ameli)."""
from __future__ import annotations

import re

from .common import WS, Line, ParseResult, fr_date, num, number_lines

AMT = r"(-?[\d ]*\d,\d{2})"
ACT = re.compile(
    rf"^(\d{{2}}/\d{{2}}/\d{{4}})\s+(.*?)\s+{AMT}\s+{AMT}\s+(\d+)\s*%\s+{AMT}$")
RETENUE = re.compile(
    rf"^(?:\d{{2}}/\d{{2}}/\d{{4}}\s+)?(?:participation forfaitaire|franchise)"
    rf"(?: à retenir)?(?: Sect\d)?\s*\(\s*(?:\d+ )?(\w+)\s*\)\s+{AMT}$")
# Franchises prélevées en différé sur un remboursement (bloc « A noter »)
DIFFEREE = re.compile(
    rf"^(?:\d{{2}}/\d{{2}}/\d{{4}}\s+)?(.*?) pour (\w+) né\(e\) le \d{{2}}/\d{{2}}/\d{{2,4}}"
    rf"\s+\(\d+\)\s+{AMT}$")
PAY_ASSURE = re.compile(r"^le (\d{2}/\d{2}/\d{4}) : ([\d ]+,\d{2}) euro")
PAY_TIERS = re.compile(
    r"^réglé le (\d{2}/\d{2}/\d{4}) au destinataire (.*?)\s*: ([\d ]+,\d{2}) euro")
PERSON = re.compile(r"^pour (\w+) né\(e\) le")
JOIN_TIERS = re.compile(
    r"(réglé le \d{2}/\d{2}/\d{4} au destinataire [^\n]*?)\s*\n\s*([A-Z ]+ : [\d ]+,\d{2} euro)")


def parse(text: str) -> ParseResult:
    res = ParseResult("ameli")
    text = JOIN_TIERS.sub(r"\1 \2", text)
    person = ""
    section = "soins"
    pending: list[Line] = []

    def flush(date: str, dest: str, kind: str, amount: float, label: str) -> None:
        total = round(sum(ln.amount for ln in pending), 2)
        if pending and abs(total - amount) > 0.01:
            res.warnings.append(
                f"Paiement {label} du {date} : {amount:.2f} € annoncé, {total:.2f} € lu")
        for ln in pending:
            ln.pay_date, ln.dest, ln.kind = fr_date(date), dest, kind
            res.lines.append(ln)
        pending.clear()

    m = re.search(r"pour la période du (\d{2}/\d{2}/\d{4}) au (\d{2}/\d{2}/\d{4})", text)
    if m:
        res.period = fr_date(m.group(1))[:7]

    for raw in text.split("\n"):
        s = WS.sub(" ", raw).strip()
        if not s:
            continue
        if s.startswith("vos remboursements de soins"):
            section = "soins"
        elif s.startswith("vos indemnités journalières"):
            section = "ij"
        elif s.startswith("pour information"):
            section = "info"
        elif (m := PERSON.match(s)):
            person = m.group(1).lower()
        elif section == "ij":
            continue
        elif (m := ACT.match(s)):
            pending.append(Line("ameli", person, fr_date(m.group(1)), m.group(2).strip(),
                                num(m.group(6)), cost=num(m.group(3)), rate=int(m.group(5))))
        elif (m := RETENUE.match(s)):
            # En « pour information », la retenue est déduite ailleurs : on ne la compte pas.
            if section == "soins":
                pending.append(Line("ameli", person, "", f"retenue {m.group(1)}", num(m.group(2))))
        elif (m := DIFFEREE.match(s)):
            pending.append(Line("ameli", m.group(2).lower(), "", f"retenue différée {m.group(1).strip()}",
                                num(m.group(3))))
        elif (m := PAY_ASSURE.match(s)):
            flush(m.group(1), "assuré", "virement", num(m.group(2)), "assuré")
        elif (m := PAY_TIERS.match(s)):
            flush(m.group(1), m.group(2).strip(), "tiers_payant", num(m.group(3)), m.group(2).strip())

    if pending:
        res.warnings.append(f"{len(pending)} ligne(s) sans paiement rattaché ignorées")
    number_lines(res.lines)
    return res
