#!/usr/bin/env python3
"""Copia instituto-federal-logomaker.sty do repositório LaTeX para o pacote Python.

O repositório iflogomaker-latex é a fonte de verdade do pacote LaTeX. O pacote
Python embute uma cópia para conseguir montar o ZIP de download. Rode este
script (ou make sincronizar) sempre que alterar o .sty.
"""

from __future__ import annotations

import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEM = RAIZ / "iflogomaker-latex" / "instituto-federal-logomaker.sty"
DESTINO = RAIZ / "iflogomaker" / "data" / "latex" / "instituto-federal-logomaker.sty"


def main() -> int:
    if not ORIGEM.exists():
        raise SystemExit(f"arquivo não encontrado: {ORIGEM}")
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ORIGEM, DESTINO)
    print(f"copiado {ORIGEM} -> {DESTINO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
