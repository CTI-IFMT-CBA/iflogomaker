from __future__ import annotations

import pytest

from iflogomaker.config import (
    ALTURA_MINIMA_IMPRESSAO_MM,
    Especificacao,
    Esquema,
    Fundo,
    Layout,
    Metricas,
    Variacao,
)


def test_metricas_do_simbolo():
    m = Metricas()
    assert m.largura_grade == pytest.approx(3.40)
    assert m.altura_grade == pytest.approx(4.60)
    assert m.largura_simbolo == pytest.approx(3.45)
    assert m.altura_simbolo == pytest.approx(4.65)
    assert m.passo == pytest.approx(1.20)


def test_x_derivado_da_altura():
    espec = Especificacao(instituto="Mato Grosso", altura=25.0)
    assert espec.x == pytest.approx(25.0 / 4.65)
    assert espec.altura_mm == pytest.approx(25.0)


@pytest.mark.parametrize(
    "valor,unidade,mm",
    [
        ("25mm", "mm", 25.0),
        ("2,5cm", "cm", 25.0),
        ("1in", "in", 25.4),
        ("120px", "px", 120 * 25.4 / 96),
    ],
)
def test_unidades(valor, unidade, mm):
    espec = Especificacao(instituto="X", altura=float(valor[:-2].replace(",", ".")), unidade=valor[-2:])
    assert espec.unidade == unidade
    assert espec.altura_mm == pytest.approx(mm)


def test_aliases_de_dominio():
    assert Layout.de("H") is Layout.HORIZONTAL
    assert Variacao.de("pura") is Variacao.INSTITUCIONAL
    assert Variacao.de("campus") is Variacao.NOME_ESTRUTURA
    assert Esquema.de("mono") is Esquema.MONO_POSITIVA
    assert Esquema.de("grayscale") is Esquema.CINZA
    assert Fundo.de("dark") is Fundo.ESCURO


def test_alias_invalido():
    with pytest.raises(ValueError):
        Layout.de("diagonal")
    with pytest.raises(ValueError):
        Esquema.de("neon")


def test_estrutura_exibicao_nao_duplica_tipo():
    espec = Especificacao(estrutura="Campus Cuiabá", tipo_estrutura="Campus")
    assert espec.estrutura_exibicao == "Campus Cuiabá"
    assert espec.nome_estrutura_exibicao == "Cuiabá"
    outro = Especificacao(estrutura="Cuiabá", tipo_estrutura="Campus")
    assert outro.estrutura_exibicao == "Campus Cuiabá"


def test_variacoes_proibidas_no_vertical():
    assert Variacao.COMPLETA.permitida_no_vertical is False
    assert Variacao.COMPLETA_NOME.permitida_no_vertical is False
    assert Variacao.NOME.permitida_no_vertical is True


def test_altura_minima_oficial():
    assert ALTURA_MINIMA_IMPRESSAO_MM == 10.0


def test_especificacao_invalida():
    with pytest.raises(ValueError):
        Especificacao(instituto="X", altura=0)
    with pytest.raises(ValueError):
        Especificacao(instituto="X", unidade="polegadas")
    with pytest.raises(ValueError):
        Especificacao(instituto="X", lado_cooperada="norte")


def test_imutabilidade_e_com():
    espec = Especificacao(instituto="Mato Grosso")
    outra = espec.com(reserva=True)
    assert espec.reserva is False
    assert outra.reserva is True
    assert outra.instituto == "Mato Grosso"
