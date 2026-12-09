"""Vérifie les parseurs sur de vrais relevés (non versionnés) : python scripts/check_real_pdfs.py DOSSIER"""
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "remboursements", "src"))
from remb.parsers import parse_pdf  # noqa: E402

folder = sys.argv[1]
tot = collections.defaultdict(float)
for path in sorted(glob.glob(os.path.join(folder, "*.pdf"))):
    r = parse_pdf(path)
    print(f"{os.path.basename(path)[:45]:45} {r.doc_type:10} {len(r.lines):4} lignes  avert.: {len(r.warnings)}")
    for w in r.warnings:
        print("   !", w)
    for ln in r.lines:
        tot[(r.doc_type, ln.person, "amount")] += ln.amount
        tot[(r.doc_type, ln.person, "reste")] += ln.reste
for k, v in sorted(tot.items()):
    print(k, round(v, 2))
print("Ameli", round(sum(v for k, v in tot.items() if k[0] == "ameli" and k[2] == "amount"), 2),
      "Génération", round(sum(v for k, v in tot.items() if k[0] == "generation" and k[2] == "amount"), 2),
      "reste", round(sum(v for k, v in tot.items() if k[0] == "generation" and k[2] == "reste"), 2))
