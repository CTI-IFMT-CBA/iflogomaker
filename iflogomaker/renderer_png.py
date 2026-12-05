"""Renderização raster (PNG/JPG) com Pillow.

A tipografia é desenhada pelo FreeType com o motor Raqm (HarfBuzz) quando
disponível, o que reproduz o kerning usado na medição. Para obter bordas
suaves em tamanhos pequenos, o desenho é feito em supersampling e reduzido
com filtro Lanczos.
"""

from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .colors import Cor, cor_do_papel
from .colors import paleta as obter_paleta
from .config import Fundo
from .fonts import Medidor, caminho_fonte, medidor_padrao
from .geometry import Circulo, Desenho, Linha, Retangulo, Texto


def _rgba(cor: Cor, opacidade: int = 255) -> tuple[int, int, int, int]:
    return (cor.rgb[0], cor.rgb[1], cor.rgb[2], opacidade)


def _fator_supersampling(largura_px: int, altura_px: int) -> int:
    maior = max(largura_px, altura_px)
    if maior * 4 <= 6000:
        return 4
    if maior * 2 <= 6000:
        return 2
    return 1


class _FonteCache:
    def __init__(self) -> None:
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

    def obter(self, peso: str, tamanho_px: int) -> ImageFont.FreeTypeFont:
        tamanho = max(1, int(round(tamanho_px)))
        chave = (peso, tamanho)
        if chave not in self._cache:
            self._cache[chave] = ImageFont.truetype(str(caminho_fonte(peso)), tamanho)
        return self._cache[chave]


def renderizar(
    desenho: Desenho,
    *,
    dpi: int = 300,
    medidor: Medidor | None = None,
) -> Image.Image:
    """Desenha o logo e retorna uma imagem RGBA no tamanho físico desejado."""
    if dpi <= 0:
        raise ValueError("dpi deve ser positivo")
    medidor = medidor or medidor_padrao()
    paleta = obter_paleta(desenho.espec.esquema)
    pixels_por_mm = dpi / 25.4
    largura = max(1, round(desenho.largura * pixels_por_mm))
    altura = max(1, round(desenho.altura * pixels_por_mm))
    ss = _fator_supersampling(largura, altura)
    escala = pixels_por_mm * ss
    imagem = Image.new("RGBA", (largura * ss, altura * ss), (0, 0, 0, 0))
    draw = ImageDraw.Draw(imagem)
    fontes = _FonteCache()

    def y(valor: float) -> float:
        return (desenho.altura - valor) * escala

    for elemento in desenho.elementos:
        if isinstance(elemento, Retangulo):
            cor = _rgba(cor_do_papel(paleta, elemento.papel, desenho.espec.fundo))
            caixa = [
                elemento.x * escala,
                y(elemento.y + elemento.altura),
                (elemento.x + elemento.largura) * escala,
                y(elemento.y),
            ]
            if elemento.raio > 0:
                draw.rounded_rectangle(
                    caixa, radius=elemento.raio * escala, fill=cor
                )
            else:
                draw.rectangle(caixa, fill=cor)
        elif isinstance(elemento, Circulo):
            cor = _rgba(cor_do_papel(paleta, elemento.papel, desenho.espec.fundo))
            draw.ellipse(
                [
                    (elemento.cx - elemento.r) * escala,
                    y(elemento.cy + elemento.r),
                    (elemento.cx + elemento.r) * escala,
                    y(elemento.cy - elemento.r),
                ],
                fill=cor,
            )
        elif isinstance(elemento, Linha):
            cor = _rgba(cor_do_papel(paleta, elemento.papel, desenho.espec.fundo))
            draw.line(
                [
                    elemento.x1 * escala,
                    y(elemento.y1),
                    elemento.x2 * escala,
                    y(elemento.y2),
                ],
                fill=cor,
                width=max(1, round(elemento.espessura * escala)),
            )
        elif isinstance(elemento, Texto):
            corpo = medidor.corpo_para_caixa(elemento.altura_caixa, elemento.peso)
            fonte = fontes.obter(elemento.peso, corpo * escala)
            cor = _rgba(cor_do_papel(paleta, "texto", desenho.espec.fundo))
            base_x = elemento.x * escala
            if elemento.ancoragem == "meio":
                base_x -= fonte.getlength(elemento.conteudo) / 2.0
            draw.text(
                (base_x, y(elemento.y)),
                elemento.conteudo,
                font=fonte,
                fill=cor,
                anchor="ls",
            )

    if ss > 1:
        imagem = imagem.resize((largura, altura), Image.LANCZOS)
    return imagem


def renderizar_png(
    desenho: Desenho,
    *,
    dpi: int = 300,
    medidor: Medidor | None = None,
) -> bytes:
    """Serializa o logo como PNG (canal alfa quando o fundo é transparente)."""
    imagem = renderizar(desenho, dpi=dpi, medidor=medidor)
    if desenho.espec.fundo is Fundo.TRANSPARENTE:
        imagem = imagem.convert("RGBA")
    else:
        imagem = imagem.convert("RGB")
    buffer = io.BytesIO()
    imagem.save(buffer, format="PNG", dpi=(dpi, dpi), optimize=True)
    return buffer.getvalue()


def renderizar_jpg(
    desenho: Desenho,
    *,
    dpi: int = 300,
    qualidade: int = 95,
    medidor: Medidor | None = None,
) -> bytes:
    """Serializa como JPEG; fundo transparente é composto sobre branco."""
    imagem = renderizar(desenho, dpi=dpi, medidor=medidor)
    if imagem.mode == "RGBA":
        fundo = Image.new("RGBA", imagem.size, (255, 255, 255, 255))
        fundo.alpha_composite(imagem)
        imagem = fundo
    imagem = imagem.convert("RGB")
    buffer = io.BytesIO()
    imagem.save(
        buffer,
        format="JPEG",
        dpi=(dpi, dpi),
        quality=int(qualidade),
        optimize=True,
        progressive=True,
    )
    return buffer.getvalue()


def salvar_png(
    desenho: Desenho,
    destino: str | Path,
    *,
    dpi: int = 300,
    medidor: Medidor | None = None,
) -> Path:
    caminho = Path(destino)
    caminho.write_bytes(renderizar_png(desenho, dpi=dpi, medidor=medidor))
    return caminho


def salvar_jpg(
    desenho: Desenho,
    destino: str | Path,
    *,
    dpi: int = 300,
    qualidade: int = 95,
    medidor: Medidor | None = None,
) -> Path:
    caminho = Path(destino)
    caminho.write_bytes(
        renderizar_jpg(desenho, dpi=dpi, qualidade=qualidade, medidor=medidor)
    )
    return caminho
