from __future__ import annotations

import pytest

from iflogomaker.fonts import caminho_fonte, fontes_disponiveis, medidor_padrao


def test_fontes_embutidas():
    caminhos = fontes_disponiveis()
    assert set(caminhos) == {"regular", "bold"}
    assert caminho_fonte("bold").name == "OpenSans-Bold.ttf"
    assert caminho_fonte("regular").exists()


def test_metricas_open_sans():
    medidor = medidor_padrao()
    regular = medidor.fonte("regular")
    bold = medidor.fonte("bold")
    assert regular.altura_caixa == pytest.approx(0.713867, abs=1e-5)
    assert bold.altura_caixa == pytest.approx(regular.altura_caixa, abs=1e-9)
    assert bold.largura_em("INSTITUTO FEDERAL") == pytest.approx(9.899, abs=0.01)
    assert regular.largura_em("DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA") == pytest.approx(
        18.41, abs=0.02
    )


def test_largura_para_altura_de_caixa():
    medidor = medidor_padrao()
    largura = medidor.largura("INSTITUTO FEDERAL", "bold", 5.3763)
    assert largura == pytest.approx(74.6, abs=0.3)
    tinta = medidor.tinta("INSTITUTO FEDERAL", "bold", 5.3763)
    assert tinta.x0 < tinta.x1
    assert 4.8 < tinta.y1 < 5.6


def test_shaping_com_kerning():
    medidor = medidor_padrao()
    fonte = medidor.fonte("regular")
    glifos = fonte.posicionar("Acre")
    assert len(glifos) >= 4
    assert glifos[0].nome.startswith("A")
    assert all(g.avanca > 0 for g in glifos)


def test_medidor_peso_invalido():
    with pytest.raises(ValueError):
        medidor_padrao().fonte("italic")
