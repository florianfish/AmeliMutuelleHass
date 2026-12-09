from __future__ import annotations

from .common import ParseResult, detect_type, pdf_text
from . import ameli, generation


def parse_pdf(path: str) -> ParseResult:
    text = pdf_text(path)
    return parse_text(text)


def parse_text(text: str) -> ParseResult:
    kind = detect_type(text)
    if kind == "ameli":
        return ameli.parse(text)
    if kind == "generation":
        return generation.parse(text)
    raise ValueError("Relevé non reconnu (ni Ameli ni Génération)")
