from __future__ import annotations

from iflogomaker.presets import (
    buscar,
    campi,
    institutos,
    nome_para_marca,
    por_sigla,
    resolver,
    siglas,
    tipos_estrutura,
)


def test_38_institutos():
    assert len(institutos()) == 38
    assert len(set(siglas())) == 38


def test_siglas_conhecidas():
    for sigla in ("IFAC", "IF Baiano", "IFMT", "IFSertãoPE", "IFSULDEMINAS", "IFTO"):
        assert por_sigla(sigla) is not None


def test_resolver_acentos_e_caixa():
    assert resolver("sertao pernambucano").sigla == "IFSertãoPE"
    assert resolver("IF Baiano").sigla == "IF Baiano"
    assert resolver(
        "Instituto Federal de Educação, Ciência e Tecnologia de Mato Grosso"
    ).sigla == "IFMT"
    assert resolver("IFMT - Instituto Federal de Mato Grosso").sigla == "IFMT"


def test_nome_para_marca():
    assert nome_para_marca("IFMT") == "Mato Grosso"
    assert nome_para_marca("IFSP") == "São Paulo"


def test_campi_ifmt():
    lista = campi("IFMT")
    assert len(lista) >= 10
    assert any("Cuiabá" in c for c in lista)
    assert campi("IFAC") == ()


def test_tipos_de_estrutura():
    tipos = tipos_estrutura()
    assert "Campus" in tipos
    assert "Campus Avançado" in tipos
    assert "Polo de Inovação" in tipos


def test_busca_por_uf():
    baianos = buscar("BA")
    assert {i.sigla for i in baianos} == {"IFBA", "IF Baiano"}
