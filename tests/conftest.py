from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def pdflatex() -> str:
    caminho = shutil.which("pdflatex")
    if not caminho:
        pytest.skip("pdflatex não encontrado no PATH")
    return caminho


@pytest.fixture(scope="session")
def xelatex() -> str:
    caminho = shutil.which("xelatex")
    if not caminho:
        pytest.skip("xelatex não encontrado no PATH")
    return caminho


@pytest.fixture(scope="session")
def lualatex() -> str:
    caminho = shutil.which("lualatex")
    if not caminho:
        pytest.skip("lualatex não encontrado no PATH")
    return caminho


@pytest.fixture(scope="session")
def sty() -> Path:
    candidatos = [
        RAIZ / "iflogomaker-latex" / "instituto-federal-logomaker.sty",
        RAIZ / "iflogomaker" / "data" / "latex" / "instituto-federal-logomaker.sty",
    ]
    for caminho in candidatos:
        if caminho.exists():
            return caminho
    pytest.skip("instituto-federal-logomaker.sty não encontrado")
    raise AssertionError("inalcançável")


def compilar(
    engine: str,
    tex: Path,
    cwd: Path,
    *,
    texinputs: Path | None = None,
    timeout: int = 120,
) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PATH"] = f"{Path(engine).parent}:{env.get('PATH', '')}"
    if texinputs is not None:
        env["TEXINPUTS"] = f"{texinputs}:"
    return subprocess.run(
        [engine, "-interaction=nonstopmode", "-halt-on-error", tex.name],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )
