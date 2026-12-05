"""Renderização PDF vetorial com ReportLab.

O PDF é gerado no tamanho físico exato da assinatura (milímetros convertidos
para pontos PostScript). O modo CMYK usa os valores oficiais do manual,
adequados a impressão offset; o modo RGB é destinado a telas e provas.
"""

from __future__ import annotations

import io
from pathlib import Path

from reportlab.lib.colors import CMYKColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PdfTTFont
from reportlab.pdfgen import canvas

from .colors import Cor, cor_do_papel
from .colors import paleta as obter_paleta
from .fonts import Medidor, caminho_fonte, medidor_padrao
from .geometry import Circulo, Desenho, Linha, Retangulo, Texto

MM_PARA_PT = 72.0 / 25.4

_NOMES_PDF = {"regular": "OpenSansIF-Regular", "bold": "OpenSansIF-Bold"}


def _registrar_fontes() -> None:
    registradas = set(pdfmetrics.getRegisteredFontNames())
    for peso, nome in _NOMES_PDF.items():
        if nome not in registradas:
            pdfmetrics.registerFont(PdfTTFont(nome, str(caminho_fonte(peso))))


def _cor_reportlab(cor: Cor, cmyk: bool) -> Color:
    if cmyk:
        return CMYKColor(*cor.cmyk)
    return Color(*cor.rgb01)


class _ContextoPdf:
    def __init__(self, desenho: Desenho, c: canvas.Canvas, cmyk: bool, medidor: Medidor) -> None:
        self.desenho = desenho
        self.c = c
        self.cmyk = cmyk
        self.medidor = medidor
        self.paleta = obter_paleta(desenho.espec.esquema)

    def pintar(self, papel: str) -> None:
        self.c.setFillColor(
            _cor_reportlab(
                cor_do_papel(self.paleta, papel, self.desenho.espec.fundo), self.cmyk
            )
        )

    def cor_traco(self, papel: str) -> None:
        self.c.setStrokeColor(
            _cor_reportlab(
                cor_do_papel(self.paleta, papel, self.desenho.espec.fundo), self.cmyk
            )
        )

    def elementos(self) -> None:
        for elemento in self.desenho.elementos:
            if isinstance(elemento, Retangulo):
                self.pintar(elemento.papel)
                x = elemento.x * MM_PARA_PT
                y = elemento.y * MM_PARA_PT
                w = elemento.largura * MM_PARA_PT
                h = elemento.altura * MM_PARA_PT
                if elemento.raio > 0:
                    self.c.roundRect(
                        x, y, w, h, elemento.raio * MM_PARA_PT, stroke=0, fill=1
                    )
                else:
                    self.c.rect(x, y, w, h, stroke=0, fill=1)
            elif isinstance(elemento, Circulo):
                self.pintar(elemento.papel)
                self.c.circle(
                    elemento.cx * MM_PARA_PT,
                    elemento.cy * MM_PARA_PT,
                    elemento.r * MM_PARA_PT,
                    stroke=0,
                    fill=1,
                )
            elif isinstance(elemento, Linha):
                self.cor_traco(elemento.papel)
                self.c.setLineWidth(elemento.espessura * MM_PARA_PT)
                self.c.line(
                    elemento.x1 * MM_PARA_PT,
                    elemento.y1 * MM_PARA_PT,
                    elemento.x2 * MM_PARA_PT,
                    elemento.y2 * MM_PARA_PT,
                )
            elif isinstance(elemento, Texto):
                self.texto(elemento)

    def texto(self, elemento: Texto) -> None:
        fonte = self.medidor.fonte(elemento.peso)
        corpo_mm = self.medidor.corpo_para_caixa(elemento.altura_caixa, elemento.peso)
        escala = corpo_mm / fonte.unidades_por_em
        avanco = self.medidor.largura(elemento.conteudo, elemento.peso, elemento.altura_caixa)
        base_x = elemento.x - avanco / 2.0 if elemento.ancoragem == "meio" else elemento.x
        self.pintar("texto")
        self.c.setFont(_NOMES_PDF[elemento.peso], corpo_mm * MM_PARA_PT)
        glifos = fonte.posicionar(elemento.conteudo)
        pen = 0.0
        for indice, glifo in enumerate(glifos):
            fim = (
                glifos[indice + 1].indice_char
                if indice + 1 < len(glifos)
                else len(elemento.conteudo)
            )
            trecho = elemento.conteudo[glifo.indice_char : fim]
            if trecho.strip():
                x = base_x + (pen + glifo.desloc_x) * escala
                y = elemento.y + glifo.desloc_y * escala
                self.c.drawString(x * MM_PARA_PT, y * MM_PARA_PT, trecho)
            pen += glifo.avanca


def renderizar(
    desenho: Desenho,
    *,
    cmyk: bool = False,
    medidor: Medidor | None = None,
) -> bytes:
    """Gera o PDF vetorial da assinatura."""
    _registrar_fontes()
    medidor = medidor or medidor_padrao()
    largura_pt = desenho.largura * MM_PARA_PT
    altura_pt = desenho.altura * MM_PARA_PT
    buffer = io.BytesIO()
    c = canvas.Canvas(
        buffer,
        pagesize=(largura_pt, altura_pt),
        pageCompression=1,
        invariant=0,
    )
    c.setTitle("Marca Instituto Federal")
    c.setSubject(
        f"Instituto Federal - {desenho.espec.layout.value}, "
        f"{desenho.espec.variacao.value}, {desenho.espec.esquema.value}"
    )
    c.setCreator("iflogomaker")
    c.setAuthor("iflogomaker")
    _ContextoPdf(desenho, c, cmyk, medidor).elementos()
    c.showPage()
    c.save()
    return buffer.getvalue()


def salvar(
    desenho: Desenho,
    destino: str | Path,
    *,
    cmyk: bool = False,
    medidor: Medidor | None = None,
) -> Path:
    caminho = Path(destino)
    caminho.write_bytes(renderizar(desenho, cmyk=cmyk, medidor=medidor))
    return caminho
