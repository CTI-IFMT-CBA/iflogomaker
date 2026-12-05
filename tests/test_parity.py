"""Verificações de fidelidade do raster em relação à geometria calculada."""

from __future__ import annotations

import io
import math

import pytest
from PIL import Image

from iflogomaker.config import Especificacao
from iflogomaker.geometry import construir
from iflogomaker.renderer_png import renderizar_png


def _mascaras(imagem: Image.Image):
    imagem = imagem.convert("RGBA")
    pixels = imagem.load()
    largura, altura = imagem.size
    verdes = []
    vermelhos = []
    for y in range(altura):
        for x in range(largura):
            r, g, b, a = pixels[x, y]
            if a < 180:
                continue
            if g > 100 and g - r > 40 and g - b > 40:
                verdes.append((x, y))
            elif r > 150 and g < 100 and b < 100:
                vermelhos.append((x, y))
    return verdes, vermelhos


@pytest.mark.parametrize("dpi", [150, 300])
def test_area_dos_modulos_e_do_circulo(dpi):
    d = construir(
        Especificacao(
            instituto="Mato Grosso", variacao="nome", altura=25.0, reserva=True
        )
    )
    imagem = Image.open(io.BytesIO(renderizar_png(d, dpi=dpi)))
    verdes, vermelhos = _mascaras(imagem)
    x_px = d.x * dpi / 25.4
    area_quadrados = 9 * x_px**2 - 4 * (1 - math.pi / 4) * (0.1 * x_px) ** 2
    area_circulo = math.pi * (0.55 * x_px) ** 2
    assert len(verdes) == pytest.approx(area_quadrados, rel=0.06)
    assert len(vermelhos) == pytest.approx(area_circulo, rel=0.08)


def test_margem_de_integridade_no_raster():
    d = construir(
        Especificacao(
            instituto="Mato Grosso", variacao="nome", altura=25.0, reserva=True
        )
    )
    imagem = Image.open(io.BytesIO(renderizar_png(d, dpi=300))).convert("RGBA")
    caixa = imagem.getchannel("A").getbbox()
    assert caixa is not None
    margem_px = d.x * 300 / 25.4
    assert caixa[0] == pytest.approx(margem_px, abs=3)
    assert caixa[1] == pytest.approx(margem_px, abs=3)
    # o canto superior esquerdo está fora da marca (reserva transparente)
    assert imagem.getpixel((1, 1))[3] == 0


def test_proporcao_do_simbolo_no_raster():
    d = construir(
        Especificacao(instituto="Mato Grosso", variacao="nome", altura=25.0)
    )
    imagem = Image.open(io.BytesIO(renderizar_png(d, dpi=300))).convert("RGBA")
    # localiza a extensão horizontal dos quadrados verdes
    pixels = imagem.load()
    xs = []
    ys = []
    for y in range(imagem.height):
        for x in range(imagem.width):
            r, g, b, a = pixels[x, y]
            if a > 40 and g > 100 and g - r > 40 and g - b > 40:
                xs.append(x)
                ys.append(y)
    largura = (max(xs) - min(xs)) / (d.x * 300 / 25.4)
    # 3,4x de malha + 0,1x de raio/antialias
    assert largura == pytest.approx(3.4, abs=0.12)
