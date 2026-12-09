"""Types et utilitaires communs aux parseurs de relevés."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Line:
    """Une ligne de remboursement (un acte, ou une retenue de franchise)."""

    source: str            # "ameli" | "generation"
    person: str            # prénom en minuscules
    date_soin: str         # ISO, "" pour une retenue sans date
    label: str
    amount: float          # Ameli : montant versé ; Génération : part Génération
    cost: float = 0.0
    rate: int = 0
    secu: float = 0.0      # Génération : part Sécu indiquée sur le relevé
    reste: float = 0.0     # Génération : reste à charge
    surcompl: float = 0.0  # Génération : dont surcomplémentaire
    pay_date: str = ""     # ISO, vide pour un tiers payant Génération
    dest: str = ""
    kind: str = ""         # "virement" | "tiers_payant"
    occurrence: int = 0    # rang parmi les lignes identiques d'un même document

    @property
    def month(self) -> str:
        """Mois de rattachement : date de paiement, sinon date du soin."""
        return (self.pay_date or self.date_soin)[:7]


@dataclass
class ParseResult:
    doc_type: str                      # "ameli" | "generation"
    lines: list[Line] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    period: str = ""


def fr_date(s: str) -> str:
    """'07/11/2026' -> '2026-11-07'."""
    return datetime.strptime(s, "%d/%m/%Y").strftime("%Y-%m-%d")


def num(s: str) -> float:
    return float(s.replace(" ", "").replace(",", "."))


def pdf_text(path: str) -> str:
    """Texte d'un PDF avec la mise en page conservée (poppler-utils)."""
    out = subprocess.run(
        ["pdftotext", "-layout", path, "-"],
        check=True, capture_output=True, text=True, timeout=60,
    )
    return out.stdout


def number_lines(lines: list[Line]) -> None:
    """Numérote les lignes strictement identiques, pour garder les doublons légitimes."""
    seen: dict[tuple, int] = {}
    for ln in lines:
        key = (ln.source, ln.person, ln.date_soin, ln.label, ln.amount, ln.cost,
               ln.rate, ln.secu, ln.reste, ln.pay_date, ln.dest)
        ln.occurrence = seen.get(key, 0)
        seen[key] = ln.occurrence + 1


def detect_type(text: str) -> str | None:
    if "Voici le détail des versements" in text or "assuré social" in text:
        return "ameli"
    if "RÉCAPITULATIF DE VOS REMBOURSEMENTS" in text or "au titre de la surcompl" in text:
        return "generation"
    return None


WS = re.compile(r"\s+")
