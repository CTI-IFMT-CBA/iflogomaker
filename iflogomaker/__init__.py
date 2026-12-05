"""Gerador paramétrico da marca Instituto Federal (Rede Federal)."""

from __future__ import annotations

__version__ = "1.0.0"
__author__ = "Robert de Amorim Pontes"

from .config import Especificacao, Esquema, Fundo, Layout, Metricas, Variacao  # noqa: E402
from .geometry import Desenho, construir  # noqa: E402

__all__ = [
    "__version__",
    "Especificacao",
    "Layout",
    "Variacao",
    "Esquema",
    "Fundo",
    "Metricas",
    "Desenho",
    "construir",
]
