from __future__ import annotations

import pytest

from iflogomaker.config import Especificacao
from iflogomaker.validation import ErroValidacao, normalizar, resumo, verificar


def _problemas(**mudancas):
    base = dict(instituto="Mato Grosso", altura=25.0, variacao="nome")
    base.update(mudancas)
    return verificar(Especificacao(**base))


def test_configuracao_valida():
    assert [p for p in _problemas() if p.erro] == []


def test_vertical_completa_e_erro():
    problemas = _problemas(layout="vertical", variacao="completa")
    assert any(p.codigo == "E100" and p.erro for p in problemas)
    with pytest.raises(ErroValidacao):
        normalizar(Especificacao(instituto="X", layout="vertical", variacao="completa"))


def test_vertical_completa_nome_e_erro():
    problemas = _problemas(layout="vertical", variacao="completa-nome")
    assert any(p.codigo == "E100" for p in problemas)


def test_reducao_minima_impressao():
    problemas = _problemas(altura=9.9)
    assert any(p.codigo == "E110" and p.erro for p in problemas)
    assert not any(p.codigo == "E110" for p in _problemas(altura=10.0))


def test_reducao_minima_tela():
    avisos = verificar(Especificacao(instituto="X", altura=10.0), dpi=72, alvo="tela")
    assert any(p.codigo == "W110" for p in avisos)


def test_guardrails_geometricos():
    assert any(p.codigo == "E120" for p in _problemas(rotacao=5))
    assert any(p.codigo == "E121" for p in _problemas(escala_x=1.2, escala_y=1.0))
    assert not any(p.codigo == "E121" for p in _problemas(escala_x=2.0, escala_y=2.0))
    assert any(p.codigo == "E122" for p in _problemas(contorno=True))
    assert any(p.codigo == "E123" for p in _problemas(sombra=True))
    assert any(p.codigo == "E124" for p in _problemas(fonte="Arial"))


def test_caixa_branca_ativa_reserva():
    espec = normalizar(Especificacao(instituto="X", fundo="branco"))
    assert espec.reserva is True
    problemas = _problemas(fundo="branco", reserva=False)
    assert any(p.codigo == "W130" and not p.erro for p in problemas)


def test_contraste_negativa():
    problemas = _problemas(esquema="mono-negativa")
    assert any(p.codigo == "W140" for p in problemas)


def test_colorida_escura_sobre_branco():
    problemas = _problemas(esquema="colorida-escura", fundo="branco")
    assert any(p.codigo == "W141" for p in problemas)


def test_colorida_sobre_escuro():
    problemas = _problemas(esquema="colorida", fundo="escuro")
    assert any(p.codigo == "W142" for p in problemas)


def test_cooperada_aviso():
    problemas = _problemas(cooperada=True, reserva=True)
    assert any(p.codigo == "W150" for p in problemas)


def test_variacoes_sem_nome():
    problemas = verificar(
        Especificacao(instituto="X", variacao="nome-estrutura", estrutura=None)
    )
    assert any(p.codigo == "E102" for p in problemas)


def test_resumo_tem_dimensoes():
    r = resumo(Especificacao(instituto="X"))
    assert set(r) >= {"x_mm", "altura_simbolo_mm", "largura_simbolo_mm", "layout"}
    assert r["altura_simbolo_mm"] == pytest.approx(25.0)
    assert r["x_mm"] == pytest.approx(25.0 / 4.65, abs=1e-4)
