"""Stockage SQLite des lignes de remboursement (idempotent : un même acte n'est jamais compté deux fois)."""
from __future__ import annotations

import hashlib
import sqlite3
import threading
from collections import defaultdict
from datetime import datetime, timezone

from .parsers.common import Line

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  sha256 TEXT PRIMARY KEY, filename TEXT, doc_type TEXT, period TEXT,
  n_lines INTEGER, n_new INTEGER, added_at TEXT);
CREATE TABLE IF NOT EXISTS lines (
  key TEXT PRIMARY KEY, source TEXT, person TEXT, date_soin TEXT, label TEXT,
  amount REAL, cost REAL, rate INTEGER, secu REAL, reste REAL, surcompl REAL,
  pay_date TEXT, dest TEXT, kind TEXT, month TEXT, doc_sha TEXT);
CREATE INDEX IF NOT EXISTS idx_lines_month ON lines(month);
"""

METRICS = ("secu", "generation", "reste")


def line_key(ln: Line) -> str:
    raw = "|".join(str(x) for x in (
        ln.source, ln.person, ln.date_soin, ln.label, f"{ln.amount:.2f}", f"{ln.cost:.2f}",
        ln.rate, f"{ln.secu:.2f}", f"{ln.reste:.2f}", ln.pay_date, ln.dest, ln.occurrence))
    return hashlib.sha1(raw.encode()).hexdigest()


class Store:
    def __init__(self, path: str):
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(SCHEMA)

    def has_document(self, sha: str) -> bool:
        with self._lock:
            return self._db.execute("SELECT 1 FROM documents WHERE sha256=?", (sha,)).fetchone() is not None

    def add_document(self, sha: str, filename: str, doc_type: str, period: str, lines: list[Line]) -> tuple[int, int]:
        """Enregistre le document et ses lignes ; renvoie (nouvelles, déjà connues)."""
        new = 0
        with self._lock, self._db:
            for ln in lines:
                cur = self._db.execute(
                    "INSERT OR IGNORE INTO lines VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (line_key(ln), ln.source, ln.person, ln.date_soin, ln.label, ln.amount, ln.cost,
                     ln.rate, ln.secu, ln.reste, ln.surcompl, ln.pay_date, ln.dest, ln.kind,
                     ln.month, sha))
                new += cur.rowcount
            self._db.execute(
                "INSERT INTO documents VALUES (?,?,?,?,?,?,?)",
                (sha, filename, doc_type, period, len(lines), new,
                 datetime.now(timezone.utc).isoformat(timespec="seconds")))
        return new, len(lines) - new

    def monthly(self) -> dict[str, dict[str, dict[str, float]]]:
        """{personne: {métrique: {'AAAA-MM': montant}}} ; le foyer est ajouté sous 'foyer'."""
        out: dict[str, dict[str, dict[str, float]]] = defaultdict(
            lambda: {m: defaultdict(float) for m in METRICS})
        with self._lock:
            rows = self._db.execute(
                "SELECT person, source, month, SUM(amount), SUM(reste) FROM lines "
                "WHERE month != '' GROUP BY person, source, month").fetchall()
        for person, source, month, amount, reste in rows:
            if not person:
                continue
            if source == "ameli":
                out[person]["secu"][month] += amount
            else:
                out[person]["generation"][month] += amount
                out[person]["reste"][month] += reste
        for person in list(out):
            for metric in METRICS:
                for month, v in out[person][metric].items():
                    out["foyer"][metric][month] += v
        return {p: {m: {k: round(v, 2) for k, v in d.items()} for m, d in ms.items()}
                for p, ms in out.items()}

    def reste_lines(self, limit: int = 100) -> list[dict]:
        """Actes Génération avec un reste à charge, du plus récent au plus ancien."""
        with self._lock:
            rows = self._db.execute(
                "SELECT date_soin, person, label, reste, cost, month FROM lines "
                "WHERE source != 'ameli' AND reste > 0 "
                "ORDER BY COALESCE(NULLIF(date_soin, ''), month) DESC, rowid DESC LIMIT ?",
                (limit,)).fetchall()
        keys = ("date", "personne", "acte", "reste", "depense", "mois")
        return [dict(zip(keys, r)) for r in rows]

    def last_payment(self) -> str:
        with self._lock:
            row = self._db.execute("SELECT MAX(pay_date) FROM lines WHERE pay_date != ''").fetchone()
        return row[0] or ""

    def documents(self) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT filename, doc_type, period, n_lines, n_new, added_at FROM documents "
                "ORDER BY added_at DESC").fetchall()
        keys = ("filename", "type", "period", "lines", "new", "added_at")
        return [dict(zip(keys, r)) for r in rows]
