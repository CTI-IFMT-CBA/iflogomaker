from __future__ import annotations

import zipfile

import pytest

from iflogomaker.api import (
    FORMATOS,
    exportar,
    exportar_varios,
    nome_base,
    pacote_zip,
    parse_altura,
    preparar,
    renderizar,
    slug,
    variante_fundo,
)
from iflogomaker.config import Especificacao, Fundo
from iflogomaker.validation import ErroValidacao


def _desenho(**mudancas):
    base = dict(instituto="Mato Grosso", sigla="IFMT", altura=25.0)
    base.update(mudancas)
    return preparar(Especificacao(**base))[0]


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("25mm", (25.0, "mm")),
        ("2,5cm", (2.5, "cm")),
        ("1in", (1.0, "in")),
        ("120px", (120.0, "px")),
        ("30", (30.0, "mm")),
    ],
)
def test_parse_altura(texto, esperado):
    assert parse_altura(texto) == esperado


def test_parse_altura_invalida():
    with pytest.raises(ValueError):
        parse_altura("vinte milimetros")


def test_slug_acentos():
    assert slug("Cuiabá - Cel. Octayde") == "cuiaba-cel-octayde"
    assert slug("***") == "marca"


def test_nome_base_inclui_sigla():
    d = _desenho(variacao="nome-estrutura", estrutura="Cuiabá")
    nome = nome_base(d)
    assert nome.startswith("horizontal-nome-estrutura-ifmt")
    assert "cuiaba" in nome


def test_renderizar_formato_invalido():
    with pytest.raises(ValueError):
        renderizar(_desenho(), "webp")


def test_exportar_todos_os_formatos(tmp_path):
    d = _desenho()
    for formato in FORMATOS:
        if formato == "zip":
            continue
        caminho = exportar(d, formato, tmp_path, dpi=150)
        assert caminho.exists() and caminho.stat().st_size > 100


def test_exportar_png_branco_e_transparente(tmp_path):
    d = _desenho()
    branco = exportar(d, "png-branco", tmp_path, dpi=150)
    transparente = exportar(d, "png-transparente", tmp_path, dpi=150)
    assert branco.name.endswith("-fundo-branco.png")
    assert transparente.name.endswith("-transparente.png")
    assert branco.read_bytes() != transparente.read_bytes()


def test_variante_fundo_respeita_reserva():
    d = _desenho()
    branco = variante_fundo(d, Fundo.BRANCO)
    assert branco.espec.reserva is True
    assert branco.espec.fundo is Fundo.BRANCO


def test_exportar_varios(tmp_path):
    caminhos = exportar_varios(_desenho(), ["svg", "pdf"], tmp_path)
    assert len(caminhos) == 2
    assert {c.suffix for c in caminhos} == {".svg", ".pdf"}


def test_pacote_zip_conteudo():
    d = _desenho()
    dados = pacote_zip(d)
    with zipfile.ZipFile(__import__("io").BytesIO(dados)) as z:
        nomes = set(z.namelist())
        assert "instituto-federal-logomaker/instituto-federal-logomaker.sty" in nomes
        assert "iflogomaker/exemplo.tex" in nomes
        assert "iflogomaker/README.md" in nomes
        assert z.read("instituto-federal-logomaker/instituto-federal-logomaker.sty").startswith(b"%% instituto-federal-logomaker.sty")


def test_preparar_forca_apenas_tamanho():
    espec = Especificacao(instituto="X", altura=5.0)
    d, problemas = preparar(espec, forcar=True)
    assert d is not None
    assert any(p.codigo == "E110" for p in problemas)
    with pytest.raises(ErroValidacao):
        preparar(Especificacao(instituto="X", layout="vertical", variacao="completa"), forcar=True)
