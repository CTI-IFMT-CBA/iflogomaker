"""Ponto de entrada para o Streamlit Community Cloud.

Use este arquivo como "Main file path" no Streamlit Cloud (ou
iflogomaker/app.py). O pacote e importado a partir da raiz do repositorio.
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from iflogomaker.app import main  # noqa: E402

main()
