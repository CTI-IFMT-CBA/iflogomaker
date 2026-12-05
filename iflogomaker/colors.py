"""Paleta oficial da marca Instituto Federal (Manual, p. 14-15).

As cores são declaradas em quatro espaços (HEX, RGB, CMYK e Pantone). Para
renderização digital usa-se o HEX oficial; para PDF de impressão usa-se CMYK.
Observe que o manual declara RGB(50, 160, 65) para o verde e HEX #2F9E41:
os dois valores não são exatamente equivalentes (o HEX equivale a
RGB(47, 158, 65)). Este módulo preserva ambos, com o HEX como referência de
renderização, e expõe o valor declarado em .rgb_declarado.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import Esquema, Fundo


@dataclass(frozen=True)
class Cor:
    """Uma cor oficial da marca."""

    nome: str
    hex: str
    rgb: tuple[int, int, int]
    cmyk: tuple[float, float, float, float]
    pantone: str | None = None
    rgb_declarado: tuple[int, int, int] | None = None

    def __post_init__(self) -> None:
        valor = self.hex.lstrip("#")
        if len(valor) != 6:
            raise ValueError(f"HEX inválido: {self.hex!r}")
        int(valor, 16)

    @property
    def hexa(self) -> str:
        """HEX sem o cerquilha."""
        return self.hex.lstrip("#").upper()

    @property
    def rgb01(self) -> tuple[float, float, float]:
        return tuple(c / 255.0 for c in self.rgb)  # type: ignore[return-value]

    @property
    def cmyk_pct(self) -> tuple[float, float, float, float]:
        return tuple(round(c * 100, 2) for c in self.cmyk)  # type: ignore[return-value]

    def como_tupla(self) -> tuple[int, int, int]:
        return self.rgb


VERDE = Cor(
    nome="Verde IF",
    hex="#2F9E41",
    rgb=(47, 158, 65),
    cmyk=(0.75, 0.0, 1.00, 0.15),
    pantone="Pantone 362 C",
    rgb_declarado=(50, 160, 65),
)

VERMELHO = Cor(
    nome="Vermelho IF",
    hex="#CD191E",
    rgb=(205, 25, 30),
    cmyk=(0.0, 1.00, 1.00, 0.15),
    pantone="Pantone 187 C",
    rgb_declarado=(200, 25, 30),
)

PRETO = Cor(
    nome="Preto",
    hex="#000000",
    rgb=(0, 0, 0),
    cmyk=(0.0, 0.0, 0.0, 1.00),
    pantone="Pantone Process Black C",
    rgb_declarado=(0, 0, 0),
)

BRANCO = Cor(
    nome="Branco",
    hex="#FFFFFF",
    rgb=(255, 255, 255),
    cmyk=(0.0, 0.0, 0.0, 0.0),
    pantone=None,
    rgb_declarado=(255, 255, 255),
)

CINZA50 = Cor(
    nome="Cinza 50%",
    hex="#808080",
    rgb=(128, 128, 128),
    cmyk=(0.0, 0.0, 0.0, 0.50),
    pantone="Pantone Cool Gray 6 C",
    rgb_declarado=(128, 128, 128),
)

#: Fundo escuro de pré-visualização (não é uma cor da marca).
FUNDO_ESCURO = Cor(
    nome="Fundo escuro",
    hex="#1C1C1C",
    rgb=(28, 28, 28),
    cmyk=(0.0, 0.0, 0.0, 0.89),
    pantone=None,
    rgb_declarado=(28, 28, 28),
)


@dataclass(frozen=True)
class Paleta:
    """Mapeamento papel -> cor para um esquema cromático."""

    quadrados: Cor
    circulo: Cor
    texto: Cor
    regra: Cor
    fundo: Cor | None = None

    @property
    def cores(self) -> tuple[Cor, ...]:
        vistas: list[Cor] = []
        for cor in (self.quadrados, self.circulo, self.texto, self.regra):
            if cor not in vistas:
                vistas.append(cor)
        return tuple(vistas)


PALETAS: dict[Esquema, Paleta] = {
    Esquema.COLORIDA: Paleta(
        quadrados=VERDE,
        circulo=VERMELHO,
        texto=PRETO,
        regra=VERDE,
    ),
    Esquema.COLORIDA_ESCURA: Paleta(
        quadrados=VERDE,
        circulo=VERMELHO,
        texto=BRANCO,
        regra=VERDE,
    ),
    Esquema.MONO_POSITIVA: Paleta(
        quadrados=PRETO,
        circulo=PRETO,
        texto=PRETO,
        regra=PRETO,
    ),
    Esquema.MONO_NEGATIVA: Paleta(
        quadrados=BRANCO,
        circulo=BRANCO,
        texto=BRANCO,
        regra=BRANCO,
    ),
    Esquema.CINZA: Paleta(
        quadrados=PRETO,
        circulo=CINZA50,
        texto=PRETO,
        regra=PRETO,
    ),
}


def paleta(esquema: Esquema) -> Paleta:
    """Retorna a paleta do esquema, validando o valor recebido."""
    return PALETAS[Esquema.de(esquema)]


#: Cores oficiais em ordem de documentação.
OFICIAIS: tuple[Cor, ...] = (VERDE, VERMELHO, PRETO)


def cor_do_papel(paleta_: Paleta, papel: str, fundo_: Fundo | str) -> Cor:
    """Resolve a cor de um elemento do desenho a partir da paleta."""
    fundo = Fundo.de(fundo_)
    if papel == "quadrado":
        return paleta_.quadrados
    if papel == "circulo":
        return paleta_.circulo
    if papel == "regra":
        return paleta_.regra
    if papel == "texto":
        return paleta_.texto
    if papel == "fundo":
        return BRANCO if fundo is Fundo.BRANCO else FUNDO_ESCURO
    raise ValueError(f"papel desconhecido: {papel!r}")
