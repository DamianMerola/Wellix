"""Lectura desacoplada del texto de PDFs Sepsys."""
from __future__ import annotations

from io import BytesIO

from pypdf import PdfReader


def extraer_texto_pdf(contenido: bytes) -> str:
    if not contenido:
        raise ValueError("El contenido del PDF está vacío.")
    reader = PdfReader(BytesIO(contenido))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
