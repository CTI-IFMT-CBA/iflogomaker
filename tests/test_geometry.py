from __future__ import annotations

import pytest

from iflogomaker.config import Especificacao, Fundo
from iflogomaker.geometry import Circulo, Desenho, Linha, Retangulo, Texto, construir
from iflogomaker.validation import ErroValidacao

ALTURA = 25.0


def _desenho(**mudancas) -> Desenho:
    base = dict(
        instituto="Mato Grosso",
        sigla="IFMT",
        altura=ALTURA,
        layout="horizontal",
        variacao="nome",
    )
    base.update(mudancas)
    return construir(Especificacao(**base))


def test_nove_quadrados_e_um_circulo():
    d = _desenho()
    quadrados = d.elementos_de("quadrado")
    circulos = d.elementos_de("circulo")
    assert len(quadrados) == 9
    assert len(circulos) == 1
    for q in quadrados:
        assert isinstance(q, Retangulo)
        assert q.largura == pytest.approx(d.x)
        assert q.altura == pytest.approx(d.x)
        assert q.raio == pytest.approx(0.1 * d.x)


def test_posicoes_das_celulas():
    d = _desenho()
    x = d.x
    dx = d.caixa_simbolo.x0 + 0.05 * x  # canto da malha
    dy = d.caixa_simbolo.y0
    esquerda = sorted({round(q.x - dx, 6) for q in d.elementos_de("quadrado")})
    bases = sorted({round(q.y - dy, 6) for q in d.elementos_de("quadrado")})
    assert esquerda == pytest.approx([0.0, 1.2 * x, 2.4 * x], abs=1e-6)
    assert bases == pytest.approx([0.0, 1.2 * x, 2.4 * x, 3.6 * x], abs=1e-6)
    # (4,3) e (2,3) vazias
    ocupadas = {(round((q.y - dy) / (1.2 * x)), round((q.x - dx) / (1.2 * x))) for q in d.elementos_de("quadrado")}
    assert (0, 2) not in ocupadas
    assert (2, 2) not in ocupadas


def test_circulo_centralizado_na_celula_1_1():
    d = _desenho()
    x = d.x
    c = d.elementos_de("circulo")[0]
    assert isinstance(c, Circulo)
    assert c.r == pytest.approx(0.55 * x)
    assert c.cx == pytest.approx(d.caixa_simbolo.x0 + 0.05 * x + 0.5 * x)
    assert c.cy == pytest.approx(d.caixa_simbolo.y0 + 4.1 * x)


def test_caixa_do_simbolo():
    d = _desenho()
    assert d.caixa_simbolo.largura == pytest.approx(3.45 * d.x, abs=1e-6)
    assert d.caixa_simbolo.altura == pytest.approx(4.65 * d.x, abs=1e-6)


def test_linhas_de_base_horizontais():
    d = _desenho(variacao="nome-estrutura", estrutura="Cuiabá")
    textos = [e for e in d.elementos if isinstance(e, Texto)]
    assert [t.conteudo for t in textos] == [
        "INSTITUTO FEDERAL",
        "Mato Grosso",
        "Campus Cuiabá",
    ]
    x = d.x
    base0 = textos[-1].y
    assert textos[0].y - base0 == pytest.approx(2.4 * x)
    assert textos[1].y - base0 == pytest.approx(1.2 * x)
    # as três linhas começam no mesmo x
    assert len({round(t.x, 6) for t in textos}) == 1
    assert textos[0].altura_caixa == pytest.approx(1.0 * x)
    assert textos[1].altura_caixa == pytest.approx(0.75 * x)


def test_completa_usa_0_75x_nas_duas_linhas():
    d = _desenho(variacao="completa")
    textos = [e for e in d.elementos if isinstance(e, Texto)]
    assert len(textos) == 2
    assert textos[0].altura_caixa == pytest.approx(0.75 * d.x)
    assert textos[1].altura_caixa == pytest.approx(0.75 * d.x)
    assert textos[0].y - textos[1].y == pytest.approx(1.2 * d.x)


def test_vertical_centralizado_no_eixo():
    d = _desenho(layout="vertical", variacao="nome")
    textos = [e for e in d.elementos if isinstance(e, Texto)]
    assert [t.conteudo for t in textos] == ["INSTITUTO", "FEDERAL", "Mato Grosso"]
    eixos = {round(t.x, 6) for t in textos}
    assert len(eixos) == 1
    assert textos[0].x == pytest.approx(d.caixa_simbolo.x0 + 0.05 * d.x + 1.7 * d.x)
    # distância de 0,7x entre a base do símbolo e o topo de INSTITUTO
    x = d.x
    topo_texto = textos[0].y + _altura_ink(textos[0], d)
    base_simbolo = d.caixa_simbolo.y0
    assert base_simbolo - topo_texto == pytest.approx(0.7 * x, abs=0.02 * x)


def _altura_ink(texto: Texto, d: Desenho) -> float:
    from iflogomaker.fonts import medidor_padrao

    tinta = medidor_padrao().tinta(texto.conteudo, texto.peso, texto.altura_caixa)
    return tinta.y1


def test_regua_da_estrutura_vertical():
    d = _desenho(layout="vertical", variacao="nome-estrutura", estrutura="Cuiabá")
    reguas = d.elementos_de("regra")
    assert len(reguas) == 1
    regua = reguas[0]
    assert isinstance(regua, Linha)
    assert regua.y1 == pytest.approx(regua.y2)
    assert regua.espessura == pytest.approx(0.05 * d.x)
    assert regua.x2 - regua.x1 > 0
    # a régua fica entre o nome e a estrutura
    nomes = [e for e in d.elementos if isinstance(e, Texto) and e.conteudo == "Mato Grosso"][0]
    estrutura = [e for e in d.elementos if isinstance(e, Texto) and e.conteudo == "Campus Cuiabá"][0]
    assert estrutura.y < regua.y1 < nomes.y


def test_estrutura_vertical_quebra_natural():
    d = _desenho(
        layout="vertical",
        variacao="nome-estrutura",
        estrutura="Cuiabá - Cel. Octayde Jorge da Silva",
    )
    textos = [e.conteudo for e in d.elementos if isinstance(e, Texto)]
    assert textos == [
        "INSTITUTO",
        "FEDERAL",
        "Mato Grosso",
        "Campus Cuiabá",
        "Cel. Octayde",
        "Jorge da Silva",
    ]


def test_estrutura_vertical_tipo_atomico():
    d = _desenho(
        layout="vertical",
        variacao="nome-estrutura",
        estrutura="Diamantino",
        tipo_estrutura="Campus Avançado",
    )
    textos = [e.conteudo for e in d.elementos if isinstance(e, Texto)]
    assert textos[-2:] == ["Campus Avançado", "Diamantino"]


def test_estrutura_vertical_separa_por_hifen():
    d = _desenho(
        layout="vertical",
        variacao="nome-estrutura",
        estrutura="Baixada do Sol",
    )
    textos = [e.conteudo for e in d.elementos if isinstance(e, Texto)]
    assert textos[-2:] == ["Campus", "Baixada do Sol"]


def test_sem_regua_quando_desativada():
    d = _desenho(
        layout="vertical",
        variacao="nome-estrutura",
        estrutura="Cuiabá",
        separador_estrutura=False,
    )
    assert len(d.elementos_de("regra")) == 0


def test_reserva_de_integridade():
    sem = _desenho(reserva=False)
    com = _desenho(reserva=True)
    x = com.x
    assert com.margens.esquerda == pytest.approx(x)
    assert com.margens.direita == pytest.approx(x)
    assert com.margens.topo == pytest.approx(x)
    assert com.margens.base == pytest.approx(x)
    assert com.largura == pytest.approx(sem.largura + 2 * x)
    assert com.altura == pytest.approx(sem.altura + 2 * x)


def test_assinatura_cooperada_3x():
    d = _desenho(cooperada=True, lado_cooperada="direita")
    assert d.margens.direita == pytest.approx(3 * d.x)
    assert d.margens.esquerda == pytest.approx(0.0)


def test_fundo_branco_ativa_reserva():
    d = _desenho(fundo=Fundo.BRANCO, reserva=False)
    assert d.espec.reserva is True
    assert d.margens.esquerda == pytest.approx(d.x)
    fundos = d.elementos_de("fundo")
    assert len(fundos) == 1
    assert fundos[0].largura == pytest.approx(d.largura)
    assert fundos[0].altura == pytest.approx(d.altura)


def test_fundo_transparente_nao_desenha_fundo():
    d = _desenho(fundo=Fundo.TRANSPARENTE)
    assert len(d.elementos_de("fundo")) == 0


def test_vertical_completa_proibida():
    with pytest.raises(ErroValidacao):
        _desenho(layout="vertical", variacao="completa")


def test_nome_obrigatorio():
    with pytest.raises(ErroValidacao):
        _desenho(variacao="nome", instituto=None)


def test_estrutura_obrigatoria():
    with pytest.raises(ErroValidacao):
        _desenho(variacao="nome-estrutura", estrutura=None)


def test_orcamento_de_texto_muito_longo():
    d = _desenho(variacao="nome", instituto="Instituto Federal de Mato Grosso do Sul")
    assert d.largura > d.altura


def test_quebra_explicita_do_nome():
    d = _desenho(layout="vertical", variacao="nome", instituto="Mato|Grosso")
    nomes = [e for e in d.elementos if isinstance(e, Texto) and e.peso == "regular"]
    assert [n.conteudo for n in nomes] == ["Mato", "Grosso"]


def test_proporcao_travada_pela_api():
    # a API não expõe escala_x/escala_y; alterá-los é bloqueado pela validação
    with pytest.raises(ErroValidacao):
        _desenho(escala_x=1.5, escala_y=1.0)
    with pytest.raises(ErroValidacao):
        _desenho(rotacao=10)
    with pytest.raises(ErroValidacao):
        _desenho(contorno=True)
