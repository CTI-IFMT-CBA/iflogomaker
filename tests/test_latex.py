from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import compilar

from iflogomaker import renderer_latex
from iflogomaker.config import Especificacao
from iflogomaker.geometry import construir

RAIZ = Path(__file__).resolve().parents[1]


def _esperado(d) -> tuple[float, float]:
    return (d.largura * 72 / 25.4, d.altura * 72 / 25.4)


def _media_box(pdf: Path) -> tuple[float, float]:
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        pytest.skip("pdfinfo não encontrado no PATH")
    saida = subprocess.run([pdfinfo, str(pdf)], capture_output=True, text=True).stdout
    casamento = re.search(r"Page size:\s*([\d.]+)\s*x\s*([\d.]+)\s*pts", saida)
    if not casamento:
        pytest.skip(f"tamanho de página não encontrado:\n{saida}")
    return float(casamento.group(1)), float(casamento.group(2))


def test_sty_sincronizado():
    origem = RAIZ / "iflogomaker-latex" / "instituto-federal-logomaker.sty"
    if not origem.exists():
        pytest.skip("repositório iflogomaker-latex não está presente")
    copia = RAIZ / "iflogomaker" / "data" / "latex" / "instituto-federal-logomaker.sty"
    assert copia.exists()
    assert origem.read_bytes() == copia.read_bytes(), (
        "instituto-federal-logomaker.sty divergiu da cópia embutida no pacote Python; "
        "rode scripts/sincronizar_latex.py"
    )


def test_snippet_compila_e_tem_tamanho_exato(pdflatex, tmp_path):
    d = construir(
        Especificacao(
            instituto="Mato Grosso",
            sigla="IFMT",
            variacao="nome",
            altura=25.0,
            reserva=True,
        )
    )
    tex = tmp_path / "logo.tex"
    tex.write_text(renderer_latex.renderizar(d, documento=True), encoding="utf-8")
    resultado = compilar(pdflatex, tex, tmp_path)
    assert resultado.returncode == 0, resultado.stdout[-3000:]
    pdf = tmp_path / "logo.pdf"
    assert pdf.exists()
    largura, altura = _media_box(pdf)
    esperado = _esperado(d)
    assert largura == pytest.approx(esperado[0], abs=0.3)
    assert altura == pytest.approx(esperado[1], abs=0.3)


def test_snippet_para_colar_compila(pdflatex, tmp_path):
    d = construir(Especificacao(instituto="Mato Grosso", variacao="nome", altura=20.0))
    snippet = renderer_latex.renderizar(d, documento=False)
    tex = tmp_path / "cole.tex"
    tex.write_text(
        "\\documentclass{article}\n"
        "\\usepackage{tikz}\n"
        "\\begin{document}\n"
        f"{snippet}\n"
        "\\end{document}\n",
        encoding="utf-8",
    )
    resultado = compilar(pdflatex, tex, tmp_path)
    assert resultado.returncode == 0, resultado.stdout[-3000:]
    assert (tmp_path / "cole.pdf").exists()


def _documento_sty(linhas: str) -> str:
    return (
        "\\documentclass{article}\n"
        "\\usepackage{instituto-federal-logomaker}\n"
        "\\pagestyle{empty}\n"
        "\\begin{document}\n"
        f"{linhas}\n"
        "\\end{document}\n"
    )


@pytest.mark.parametrize(
    "motor",
    ["pdflatex", "xelatex", "lualatex"],
)
def test_sty_compila_nos_tres_motores(request, motor, sty, tmp_path):
    engine = request.getfixturevalue(motor)
    tex = tmp_path / "exemplo.tex"
    tex.write_text(
        _documento_sty(
            "\\iflogomaker[layout=horizontal, variacao=nome, instituto={Mato Grosso},"
            " reserva=true]{25mm}\n"
            "\\iflogomaker[layout=vertical, variacao=nome-estrutura, instituto={Mato Grosso},"
            " campus={Cuiabá}]{20mm}"
        ),
        encoding="utf-8",
    )
    resultado = compilar(engine, tex, tmp_path, texinputs=sty.parent)
    assert resultado.returncode == 0, resultado.stdout[-4000:]
    assert (tmp_path / "exemplo.pdf").exists()


def test_sty_bloqueia_vertical_completa(pdflatex, sty, tmp_path):
    tex = tmp_path / "erro.tex"
    tex.write_text(
        _documento_sty(
            "\\iflogomaker[layout=vertical, variacao=completa, instituto={X}]{25mm}"
        ),
        encoding="utf-8",
    )
    resultado = compilar(pdflatex, tex, tmp_path, texinputs=sty.parent)
    assert resultado.returncode != 0 or "vedada" in resultado.stdout


def test_sty_gera_pagina_do_tamanho_do_canvas(pdflatex, sty, tmp_path):
    tex = tmp_path / "tamanho.tex"
    tex.write_text(
        "\\documentclass[border=0pt]{standalone}\n"
        "\\usepackage{instituto-federal-logomaker}\n"
        "\\begin{document}\n"
        "\\iflogomaker[layout=horizontal, variacao=nome, instituto={Mato Grosso},"
        " reserva=true]{25mm}\n"
        "\\end{document}\n",
        encoding="utf-8",
    )
    resultado = compilar(pdflatex, tex, tmp_path, texinputs=sty.parent)
    assert resultado.returncode == 0, resultado.stdout[-3000:]
    largura, altura = _media_box(tmp_path / "tamanho.pdf")
    # mesma assinatura medida pelo núcleo Python
    d = construir(
        Especificacao(
            instituto="Mato Grosso", variacao="nome", altura=25.0, reserva=True
        )
    )
    esperado = _esperado(d)
    assert largura == pytest.approx(esperado[0], abs=0.6)
    assert altura == pytest.approx(esperado[1], abs=0.6)


def test_mediabox_disponivel():
    if shutil.which("pdfinfo") is None:
        pytest.skip("pdfinfo ausente")
