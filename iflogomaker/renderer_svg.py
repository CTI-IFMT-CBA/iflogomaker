"""Renderizador SVG vetorial.

Duas estratégias de tipografia:

* "curvas" (padrão): converte cada glifo Open Sans em contorno vetorial.
  Garante fidelidade absoluta, dispensa a fonte instalada e é o formato
  preferido para impressão.
* "fonte": mantém o texto como <text> e embute o TTF em base64, deixando o
  arquivo editável em softwares vetoriais.
"""

from __future__ import annotations

import base64

from .colors import Cor, cor_do_papel
from .colors import paleta as obter_paleta
from .config import Fundo
from .fonts import Medidor, caminho_fonte, medidor_padrao
from .geometry import (
    Circulo,
    Desenho,
    Linha,
    Retangulo,
    Texto,
)

COR_GUIA = "#00AEEF"
COR_GUIA_FUNDO_ESCURO = "#7FD4F5"


def _n(valor: float) -> str:
    texto = f"{valor:.4f}".rstrip("0").rstrip(".")
    return texto if texto not in {"-0", ""} else "0"


def _escapar(texto: str) -> str:
    return (
        texto.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _cor_hex(cor: Cor) -> str:
    return cor.hex


class _ContextoSvg:
    def __init__(self, desenho: Desenho, medidor: Medidor) -> None:
        self.desenho = desenho
        self.medidor = medidor
        self.paleta = obter_paleta(desenho.espec.esquema)
        self.altura = desenho.altura
        self.partes: list[str] = []

    def cor(self, papel: str) -> str:
        return _cor_hex(cor_do_papel(self.paleta, papel, self.desenho.espec.fundo))

    def y(self, valor: float) -> float:
        return self.altura - valor

    # -- primitivas -----------------------------------------------------
    def fundo(self, elemento: Retangulo) -> None:
        self.partes.append(
            f'<rect x="0" y="0" width="{_n(self.desenho.largura)}" '
            f'height="{_n(self.desenho.altura)}" fill="{self.cor("fundo")}"/>'
        )

    def retangulo(self, elemento: Retangulo) -> None:
        if elemento.raio > 0:
            raio = f' rx="{_n(elemento.raio)}" ry="{_n(elemento.raio)}"'
        else:
            raio = ""
        self.partes.append(
            f'<rect x="{_n(elemento.x)}" y="{_n(self.y(elemento.y + elemento.altura))}" '
            f'width="{_n(elemento.largura)}" height="{_n(elemento.altura)}"{raio} '
            f'fill="{self.cor(elemento.papel)}"/>'
        )

    def circulo(self, elemento: Circulo) -> None:
        self.partes.append(
            f'<circle cx="{_n(elemento.cx)}" cy="{_n(self.y(elemento.cy))}" '
            f'r="{_n(elemento.r)}" fill="{self.cor(elemento.papel)}"/>'
        )

    def linha(self, elemento: Linha) -> None:
        self.partes.append(
            f'<line x1="{_n(elemento.x1)}" y1="{_n(self.y(elemento.y1))}" '
            f'x2="{_n(elemento.x2)}" y2="{_n(self.y(elemento.y2))}" '
            f'stroke="{self.cor(elemento.papel)}" stroke-width="{_n(elemento.espessura)}" '
            f'stroke-linecap="butt"/>'
        )

    def texto(self, elemento: Texto, como_curvas: bool) -> None:
        if como_curvas:
            self._texto_curvas(elemento)
        else:
            self._texto_fonte(elemento)

    def _texto_curvas(self, elemento: Texto) -> None:
        fonte = self.medidor.fonte(elemento.peso)
        corpo = self.medidor.corpo_para_caixa(elemento.altura_caixa, elemento.peso)
        escala = corpo / fonte.unidades_por_em
        avanco = self.medidor.largura(elemento.conteudo, elemento.peso, elemento.altura_caixa)
        base_x = elemento.x - avanco / 2.0 if elemento.ancoragem == "meio" else elemento.x
        cor = self.cor("texto")
        pen = 0.0
        partes: list[str] = []
        for glifo in fonte.posicionar(elemento.conteudo):
            caminho = fonte.caminho_glifo(glifo.nome)
            if caminho:
                gx = base_x + (pen + glifo.desloc_x) * escala
                gy = self.y(elemento.y + glifo.desloc_y * escala)
                partes.append(
                    f'<path d="{caminho}" transform="matrix({_n(escala)} 0 0 {_n(-escala)} '
                    f'{_n(gx)} {_n(gy)})"/>'
                )
            pen += glifo.avanca
        if partes:
            self.partes.append(f'<g fill="{cor}">' + "".join(partes) + "</g>")

    def _texto_fonte(self, elemento: Texto) -> None:
        corpo = self.medidor.corpo_para_caixa(elemento.altura_caixa, elemento.peso)
        peso = 700 if elemento.peso == "bold" else 400
        ancoragem = ' text-anchor="middle"' if elemento.ancoragem == "meio" else ""
        self.partes.append(
            f'<text x="{_n(elemento.x)}" y="{_n(self.y(elemento.y))}" '
            f'font-family="Open Sans IF" font-size="{_n(corpo)}mm" '
            f'font-weight="{peso}"{ancoragem} fill="{self.cor("texto")}">'
            f"{_escapar(elemento.conteudo)}</text>"
        )

    # -- guias ----------------------------------------------------------
    def guias(self) -> None:
        cor = (
            COR_GUIA_FUNDO_ESCURO
            if self.desenho.espec.fundo is Fundo.ESCURO
            else COR_GUIA
        )
        m = self.desenho.espec.metricas
        x = self.desenho.x
        simbolo = self.desenho.caixa_simbolo
        marca = self.desenho.caixa_marca
        estilo = f'stroke="{cor}" stroke-width="0.12" stroke-dasharray="0.8 0.6" fill="none"'
        # malha de módulos
        esquerda = simbolo.x0 + m.excesso_circulo * x
        for i in range(m.colunas + 1):
            px = esquerda + i * m.passo * x
            self.partes.append(
                f'<line x1="{_n(px)}" y1="{_n(self.y(simbolo.y0))}" '
                f'x2="{_n(px)}" y2="{_n(self.y(simbolo.y1))}" {estilo}/>'
            )
        for i in range(m.linhas + 1):
            py = simbolo.y0 + i * m.passo * x
            self.partes.append(
                f'<line x1="{_n(esquerda)}" y1="{_n(self.y(py))}" '
                f'x2="{_n(esquerda + m.largura_grade * x)}" y2="{_n(self.y(py))}" {estilo}/>'
            )
        # caixa da marca e limite da reserva
        self.partes.append(
            f'<rect x="{_n(marca.x0)}" y="{_n(self.y(marca.y1))}" '
            f'width="{_n(marca.largura)}" height="{_n(marca.altura)}" {estilo}/>'
        )
        if self.desenho.margens.esquerda > 0:
            self.partes.append(
                f'<rect x="0.06" y="0.06" width="{_n(self.desenho.largura - 0.12)}" '
                f'height="{_n(self.desenho.altura - 0.12)}" {estilo}/>'
            )
        # linhas de base do texto
        for elemento in self.desenho.elementos:
            if isinstance(elemento, Texto):
                self.partes.append(
                    f'<line x1="{_n(marca.x0)}" y1="{_n(self.y(elemento.y))}" '
                    f'x2="{_n(marca.x1)}" y2="{_n(self.y(elemento.y))}" '
                    f'stroke="{cor}" stroke-width="0.08" stroke-dasharray="1.2 0.8" opacity="0.7"/>'
                )


def _fonte_embutida() -> str:
    blocos: list[str] = []
    for peso in ("regular", "bold"):
        peso_css = 400 if peso == "regular" else 700
        dados = base64.b64encode(caminho_fonte(peso).read_bytes()).decode("ascii")
        blocos.append(
            "@font-face{font-family:'Open Sans IF';font-style:normal;"
            f"font-weight:{peso_css};src:url(data:font/ttf;base64,{dados}) format('truetype');}}"
        )
    return "<style>" + "".join(blocos) + "</style>"


def renderizar(
    desenho: Desenho,
    *,
    texto: str = "curvas",
    guias: bool = False,
    medidor: Medidor | None = None,
) -> str:
    """Gera o documento SVG da assinatura.

    Parâmetros
    ----------
    texto:
        "curvas" converte a tipografia em contornos; "fonte" mantém <text>
        e embute o TTF.
    guias:
        Inclui a grade de construção, as linhas de base e as áreas de
        proteção (apenas para pré-visualização).
    """
    if texto not in {"curvas", "fonte"}:
        raise ValueError("texto deve ser 'curvas' ou 'fonte'")
    medidor = medidor or medidor_padrao()
    ctx = _ContextoSvg(desenho, medidor)

    if desenho.espec.fundo is not Fundo.TRANSPARENTE:
        ctx.partes.append(
            f'<rect x="0" y="0" width="{_n(desenho.largura)}" height="{_n(desenho.altura)}" '
            f'fill="{ctx.cor("fundo")}"/>'
        )
    for elemento in desenho.elementos:
        if isinstance(elemento, Retangulo):
            if elemento.papel != "fundo":
                ctx.retangulo(elemento)
        elif isinstance(elemento, Circulo):
            ctx.circulo(elemento)
        elif isinstance(elemento, Linha):
            ctx.linha(elemento)
        elif isinstance(elemento, Texto):
            ctx.texto(elemento, texto == "curvas")
    if guias:
        ctx.guias()

    descricao = (
        f"Marca Instituto Federal - {desenho.espec.layout.value}, "
        f"{desenho.espec.variacao.value}, {desenho.espec.esquema.value}"
    )
    defs = _fonte_embutida() if texto == "fonte" else ""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{_n(desenho.largura)}mm" '
        f'height="{_n(desenho.altura)}mm" viewBox="0 0 {_n(desenho.largura)} {_n(desenho.altura)}" '
        'shape-rendering="geometricPrecision">\n'
        f"<title>Marca Instituto Federal</title>\n<desc>{_escapar(descricao)}</desc>\n"
        f"{defs}\n"
        + "\n".join(ctx.partes)
        + "\n</svg>\n"
    )
