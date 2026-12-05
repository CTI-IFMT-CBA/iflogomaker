from __future__ import annotations

import io
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

from iflogomaker.config import Especificacao, Fundo
from iflogomaker.geometry import construir
from iflogomaker.renderer_pdf import renderizar as renderizar_pdf
from iflogomaker.renderer_png import renderizar_jpg, renderizar_png
from iflogomaker.renderer_svg import renderizar as renderizar_svg

SVG = "{http://www.w3.org/2000/svg}"


def _desenho(**mudancas):
    base = dict(instituto="Mato Grosso", sigla="IFMT", altura=25.0)
    base.update(mudancas)
    return construir(Especificacao(**base))


def test_svg_estrutura():
    d = _desenho()
    svg = renderizar_svg(d, texto="curvas")
    raiz = ET.fromstring(svg)
    assert raiz.tag == SVG + "svg"
    assert raiz.get("width").endswith("mm")
    assert raiz.get("viewBox") == f"0 0 {d.largura:.4f} {d.altura:.4f}".replace(".0000", "")
    assert len(raiz.findall(f".//{SVG}rect")) == 9
    assert len(raiz.findall(f".//{SVG}circle")) == 1
    assert len(raiz.findall(f".//{SVG}path")) > 20
    assert raiz.findall(f".//{SVG}text") == []


def test_svg_texto_como_fonte():
    d = _desenho()
    svg = renderizar_svg(d, texto="fonte")
    raiz = ET.fromstring(svg)
    assert len(raiz.findall(f".//{SVG}text")) == 2
    assert "@font-face" in svg
    assert "Open Sans IF" in svg


def test_svg_guias():
    d = _desenho(reserva=True)
    svg = renderizar_svg(d, guias=True)
    assert "#00AEEF" in svg
    raiz = ET.fromstring(svg)
    assert len(raiz.findall(f".//{SVG}line")) > 5


def test_svg_fundo_branco():
    d = _desenho(fundo=Fundo.BRANCO)
    svg = renderizar_svg(d)
    assert 'fill="#FFFFFF"' in svg
    raiz = ET.fromstring(svg)
    assert len(raiz.findall(f".//{SVG}rect")) == 10


def test_svg_modo_invalido():
    with pytest.raises(ValueError):
        renderizar_svg(_desenho(), texto="imagem")


def test_png_tamanho_e_dpi():
    d = _desenho()
    dados = renderizar_png(d, dpi=300)
    imagem = Image.open(io.BytesIO(dados))
    esperado = (round(d.largura * 300 / 25.4), round(d.altura * 300 / 25.4))
    assert imagem.size == esperado
    assert imagem.info["dpi"][0] == pytest.approx(300, abs=1)


def test_png_transparente():
    d = _desenho()
    assert d.espec.fundo is Fundo.TRANSPARENTE
    imagem = Image.open(io.BytesIO(renderizar_png(d, dpi=150))).convert("RGBA")
    assert imagem.getpixel((0, 0))[3] == 0
    assert imagem.getbbox() is not None


def test_png_fundo_branco():
    d = _desenho(fundo=Fundo.BRANCO)
    imagem = Image.open(io.BytesIO(renderizar_png(d, dpi=150))).convert("RGB")
    assert imagem.getpixel((2, 2)) == (255, 255, 255)


def test_jpeg():
    dados = renderizar_jpg(_desenho(), dpi=120)
    assert dados[:2] == b"\xff\xd8"
    imagem = Image.open(io.BytesIO(dados))
    assert imagem.mode == "RGB"
    r, g, b = imagem.getpixel((0, 0))
    assert r > 240 and g > 240 and b > 240


def test_pdf_media_box():
    d = _desenho(reserva=True)
    dados = renderizar_pdf(d)
    assert dados.startswith(b"%PDF")
    assert b"/MediaBox" in dados
    esperado_w = d.largura * 72 / 25.4
    esperado_h = d.altura * 72 / 25.4
    texto = dados.decode("latin-1")
    inicio = texto.index("/MediaBox") + len("/MediaBox")
    trecho = texto[inicio : inicio + 80]
    valores = trecho.replace("[", " ").replace("]", " ").split()
    assert float(valores[2]) == pytest.approx(esperado_w, abs=0.05)
    assert float(valores[3]) == pytest.approx(esperado_h, abs=0.05)
