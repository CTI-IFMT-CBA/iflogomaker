from __future__ import annotations

from pathlib import Path

import pytest

streamlit = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = Path(__file__).resolve().parents[1] / "iflogomaker" / "app.py"


def _app() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=90)
    at.run()
    return at


def test_app_executa_sem_excecao():
    at = _app()
    assert not at.exception
    assert [t.value for t in at.title] == ["Gerador da Marca Instituto Federal"]


def test_app_tem_os_sete_downloads():
    at = _app()
    rotulos = [d.label for d in at.get("download_button")]
    assert len(rotulos) == 7
    assert any("SVG" in r for r in rotulos)
    assert any("PDF" in r for r in rotulos)
    assert any("PNG transparente" in r for r in rotulos)
    assert any("PNG fundo branco" in r for r in rotulos)
    assert any("JPG" in r for r in rotulos)
    assert any("TikZ" in r for r in rotulos)
    assert any("zip" in r.lower() for r in rotulos)


def test_app_preview_e_html():
    at = _app()
    html = "\n".join(m.value for m in at.markdown)
    assert "<svg" in html
    assert "INSTITUTO FEDERAL" in html or "<path" in html


def test_app_tem_rodape_com_contato_e_licenca():
    at = _app()
    texto = "\n".join(m.value for m in at.markdown) + "\n".join(
        c.value for c in at.caption
    )
    assert "ORCID" in texto
    assert "robert.pontes@ifmt.edu.br" in texto
    assert "Não é um produto oficial" in texto
    assert "zenodo.24867270" in texto
    assert "MIT" in texto and "LPPL" in texto


def test_app_muda_para_vertical():
    at = _app()
    at.radio(key="layout").set_value("vertical").run()
    assert not at.exception
    opcoes = at.selectbox(key="variacao_rotulo").options
    assert len(opcoes) == 3
    assert not any("completa" in o.lower() for o in opcoes)


def test_app_bloqueia_vertical_completa():
    at = _app()
    at.radio(key="layout").set_value("vertical").run()
    # "Completa" não está disponível para vertical; a lista já impede a violação
    assert all("completa" not in o.lower() for o in at.selectbox(key="variacao_rotulo").options)


def test_app_reducao_minima_mostra_erro():
    at = _app()
    at.slider[0].set_value(8.0).run()
    assert any("mínimo" in e.value or "minimo" in e.value or "E110" in e.value for e in at.error)


def test_app_esquema_negativo():
    at = _app()
    at.selectbox(key="esquema_rotulo").set_value("Monocromatica negativa").run()
    assert not at.exception
