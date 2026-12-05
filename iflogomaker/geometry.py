"""Núcleo geométrico da marca Instituto Federal.

Constrói uma descrição vetorial independente de renderizador (um pequeno
"display list" em milímetros, com y para cima). Todos os renderizadores
(SVG, PNG, PDF, TikZ) consomem essa mesma descrição, garantindo que a
geometria seja idêntica em todas as saídas.

Convenções
----------
* Unidade interna: milímetro.
* Origem local: canto inferior esquerdo da malha de quadrados do símbolo.
* x: lado do módulo (ver Metricas e Especificacao.x).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .config import Especificacao, Variacao
from .fonts import Medidor, medidor_padrao

Papel = Literal["quadrado", "circulo", "texto", "regra", "fundo"]
Ancoragem = Literal["inicio", "meio"]


# ---------------------------------------------------------------------------
# Primitivas
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Retangulo:
    x: float
    y: float
    largura: float
    altura: float
    raio: float
    papel: Papel


@dataclass(frozen=True)
class Circulo:
    cx: float
    cy: float
    r: float
    papel: Papel


@dataclass(frozen=True)
class Texto:
    x: float
    y: float  # linha de base
    conteudo: str
    peso: str  # "regular" | "bold"
    altura_caixa: float  # mm
    ancoragem: Ancoragem
    papel: Papel = "texto"


@dataclass(frozen=True)
class Linha:
    x1: float
    y1: float
    x2: float
    y2: float
    espessura: float
    papel: Papel


Elemento = Retangulo | Circulo | Texto | Linha


# ---------------------------------------------------------------------------
# Caixas e margens
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Caixa:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def largura(self) -> float:
        return self.x1 - self.x0

    @property
    def altura(self) -> float:
        return self.y1 - self.y0

    @property
    def centro_x(self) -> float:
        return (self.x0 + self.x1) / 2.0

    def transladada(self, dx: float, dy: float) -> Caixa:
        return Caixa(self.x0 + dx, self.y0 + dy, self.x1 + dx, self.y1 + dy)

    def uniao(self, outra: Caixa) -> Caixa:
        return Caixa(
            min(self.x0, outra.x0),
            min(self.y0, outra.y0),
            max(self.x1, outra.x1),
            max(self.y1, outra.y1),
        )


@dataclass(frozen=True)
class Margens:
    esquerda: float = 0.0
    direita: float = 0.0
    topo: float = 0.0
    base: float = 0.0

    @property
    def horizontal(self) -> float:
        return self.esquerda + self.direita

    @property
    def vertical(self) -> float:
        return self.topo + self.base


@dataclass(frozen=True)
class Desenho:
    """Resultado da construção: elementos e metadados para os renderizadores."""

    largura: float
    altura: float
    elementos: tuple[Elemento, ...]
    caixa_marca: Caixa
    caixa_simbolo: Caixa
    margens: Margens
    x: float
    espec: Especificacao

    def elementos_de(self, papel: Papel) -> tuple[Elemento, ...]:
        return tuple(e for e in self.elementos if e.papel == papel)

    @property
    def proporcao(self) -> float:
        """Relação largura/altura do canvas (usada nos testes de integridade)."""
        return self.largura / self.altura


# ---------------------------------------------------------------------------
# Linhas de texto
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LinhaTexto:
    conteudo: str
    peso: str
    altura_caixa: float  # em múltiplos de x
    grupo: str  # "marca" | "nome" | "estrutura" | "completa"


def _quebrar(
    texto: str,
    *,
    largura_max: float,
    peso: str,
    altura_caixa: float,
    medidor: Medidor,
) -> list[str]:
    """Quebra o texto em linhas que caibam em largura_max (unidade do texto)."""
    if not texto:
        return []
    linhas: list[str] = []
    for paragrafo in texto.replace("|", "\n").split("\n"):
        paragrafo = " ".join(paragrafo.split())
        if not paragrafo:
            continue
        palavras = paragrafo.split(" ")
        atual: list[str] = []
        for palavra in palavras:
            tentativa = " ".join(atual + [palavra])
            if (
                atual
                and medidor.largura(tentativa, peso, altura_caixa) > largura_max
            ):
                linhas.append(" ".join(atual))
                atual = [palavra]
            else:
                atual.append(palavra)
        if atual:
            linhas.append(" ".join(atual))
    return linhas


def _linhas_do_nome(
    espec: Especificacao, medidor: Medidor
) -> list[LinhaTexto]:
    """Linhas do nome do instituto, respeitando quebras explícitas e opcionais."""
    m = espec.metricas
    cap = m.altura_caixa_regular
    nome = espec.nome_exibicao
    if not nome:
        return []
    if espec.quebrar_nome and espec.layout.value == "vertical":
        partes = _quebrar(
            nome,
            largura_max=m.largura_max_nome * espec.x,
            peso="regular",
            altura_caixa=cap * espec.x,
            medidor=medidor,
        )
    else:
        partes = [p for p in nome.replace("|", "\n").split("\n") if p.strip()]
    return [
        LinhaTexto(" ".join(p.split()), "regular", cap, "nome") for p in partes
    ]


def linhas_de_texto(espec: Especificacao, medidor: Medidor) -> list[LinhaTexto]:
    """Define as linhas tipográficas de cada variação oficial."""
    m = espec.metricas
    v = espec.variacao
    linhas: list[LinhaTexto] = []

    if espec.layout.value == "horizontal":
        capa_marca = m.altura_caixa_marca
        capa_regular = m.altura_caixa_regular
        if v is Variacao.INSTITUCIONAL:
            linhas.append(LinhaTexto("INSTITUTO FEDERAL", "bold", capa_marca, "marca"))
        elif v is Variacao.NOME:
            linhas.append(LinhaTexto("INSTITUTO FEDERAL", "bold", capa_marca, "marca"))
            linhas.extend(_linhas_do_nome(espec, medidor))
        elif v is Variacao.NOME_ESTRUTURA:
            linhas.append(LinhaTexto("INSTITUTO FEDERAL", "bold", capa_marca, "marca"))
            linhas.extend(_linhas_do_nome(espec, medidor))
            estrutura = espec.estrutura_exibicao
            if estrutura:
                linhas.append(
                    LinhaTexto(estrutura, "regular", capa_regular, "estrutura")
                )
        elif v is Variacao.COMPLETA:
            capa = m.altura_caixa_completa
            linhas.append(LinhaTexto("INSTITUTO FEDERAL", "bold", capa, "completa"))
            linhas.append(
                LinhaTexto("DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA", "regular", capa, "completa")
            )
        elif v is Variacao.COMPLETA_NOME:
            capa = m.altura_caixa_completa
            linhas.append(LinhaTexto("INSTITUTO FEDERAL", "bold", capa, "completa"))
            linhas.append(
                LinhaTexto("DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA", "regular", capa, "completa")
            )
            linhas.extend(_linhas_do_nome(espec, medidor))
        return linhas

    # -- vertical -------------------------------------------------------
    capa_vertical = m.altura_caixa_vertical
    capa_regular = m.altura_caixa_regular
    linhas.append(LinhaTexto("INSTITUTO", "bold", capa_vertical, "marca"))
    linhas.append(LinhaTexto("FEDERAL", "bold", capa_vertical, "marca"))
    linhas.extend(_linhas_do_nome(espec, medidor))
    if v is Variacao.NOME_ESTRUTURA:
        linhas.extend(_linhas_da_estrutura(espec, medidor))
    return linhas


def _linhas_da_estrutura(espec: Especificacao, medidor: Medidor) -> list[LinhaTexto]:
    """Quebra o bloco da estrutura (vertical) em linhas legíveis.

    O tipo da unidade é atômico ("Campus Avançado" nunca é partido) e ocupa a
    primeira linha junto com as primeiras palavras do nome que couberem. Os
    separadores " - ", " – " e " — " funcionam como quebras preferenciais, e
    "|" ou nova linha forçam uma quebra explícita.
    """
    m = espec.metricas
    cap = m.altura_caixa_regular
    largura_max = m.largura_max_estrutura * espec.x
    tipo = espec.tipo_estrutura_exibicao
    nome = espec.nome_estrutura_exibicao

    segmentos: list[str] = []
    for bloco in re.split(r"[|\n]", nome):
        bloco = " ".join(bloco.split())
        if not bloco:
            continue
        for segmento in re.split(r"\s+[-\u2013\u2014]\s+", bloco):
            if segmento.strip():
                segmentos.append(segmento.strip())

    linhas: list[str] = []
    primeiro = bool(tipo)
    for segmento in segmentos:
        palavras = segmento.split()
        if primeiro:
            atual = tipo
            indice = 0
            while indice < len(palavras):
                tentativa = f"{atual} {palavras[indice]}"
                if medidor.largura(tentativa, "regular", cap * espec.x) <= largura_max:
                    atual = tentativa
                    indice += 1
                else:
                    break
            linhas.append(atual)
            restante = " ".join(palavras[indice:])
            if restante:
                linhas.extend(
                    _quebrar(
                        restante,
                        largura_max=largura_max,
                        peso="regular",
                        altura_caixa=cap * espec.x,
                        medidor=medidor,
                    )
                )
            primeiro = False
        else:
            linhas.extend(
                _quebrar(
                    segmento,
                    largura_max=largura_max,
                    peso="regular",
                    altura_caixa=cap * espec.x,
                    medidor=medidor,
                )
            )
    if primeiro and tipo:
        linhas.append(tipo)
    return [LinhaTexto(texto, "regular", cap, "estrutura") for texto in linhas]


# ---------------------------------------------------------------------------
# Construção
# ---------------------------------------------------------------------------


#: Células ocupadas pela malha (linha, coluna); a célula (1,1) é o círculo.
CELULAS = (
    (1, 2),
    (1, 3),
    (2, 1),
    (2, 2),
    (3, 1),
    (3, 2),
    (3, 3),
    (4, 1),
    (4, 2),
)


def caixa_texto(texto: Texto, medidor: Medidor) -> Caixa:
    """Caixa de tinta (mm) de um elemento de texto."""
    tinta = medidor.tinta(texto.conteudo, texto.peso, texto.altura_caixa)
    avanco = medidor.largura(texto.conteudo, texto.peso, texto.altura_caixa)
    base_x = texto.x - avanco / 2.0 if texto.ancoragem == "meio" else texto.x
    return Caixa(
        base_x + tinta.x0,
        texto.y + tinta.y0,
        base_x + tinta.x1,
        texto.y + tinta.y1,
    )


def construir(
    espec: Especificacao,
    medidor: Medidor | None = None,
    ignorar: frozenset[str] | set[str] | tuple[str, ...] = (),
) -> Desenho:
    """Constrói a descrição vetorial completa da assinatura.

    Levanta ValidationError quando a combinação viola o manual.
    """
    from . import validation

    espec = validation.normalizar(espec, ignorar)
    medidor = medidor or medidor_padrao()
    m = espec.metricas
    x = espec.x
    elementos: list[Elemento] = []

    # -- símbolo --------------------------------------------------------
    for (linha, coluna) in CELULAS:
        esquerda = (coluna - 1) * m.passo * x
        base = (m.linhas - linha) * m.passo * x
        elementos.append(
            Retangulo(esquerda, base, m.lado_modulo * x, m.lado_modulo * x, m.raio * x, "quadrado")
        )
    centro_x = (m.lado_modulo / 2.0) * x
    centro_y = (m.altura_grade - m.lado_modulo / 2.0) * x
    elementos.append(
        Circulo(centro_x, centro_y, (m.diametro_circulo / 2.0) * x, "circulo")
    )

    # -- tipografia -----------------------------------------------------
    linhas = linhas_de_texto(espec, medidor)
    textos: list[Texto] = []
    if espec.layout.value == "horizontal":
        x_texto = (m.largura_grade + m.gap_horizontal) * x
        n = len(linhas)
        for i, linha in enumerate(linhas):
            base = (n - 1 - i) * m.entrelinha * x
            textos.append(
                Texto(
                    x_texto,
                    base,
                    linha.conteudo,
                    linha.peso,
                    linha.altura_caixa * x,
                    "inicio",
                )
            )
    else:
        eixo = (m.largura_grade / 2.0) * x
        base = -(m.gap_vertical + linhas[0].altura_caixa) * x
        bases = [base]
        for i in range(1, len(linhas)):
            anterior = linhas[i - 1]
            atual = linhas[i]
            if atual.grupo == "estrutura" and anterior.grupo != "estrutura":
                passo = (anterior.altura_caixa + m.gap_estrutura) * x
            else:
                passo = m.entrelinha * x
            base -= passo
            bases.append(base)
        for linha, base in zip(linhas, bases, strict=True):
            textos.append(
                Texto(
                    eixo,
                    base,
                    linha.conteudo,
                    linha.peso,
                    linha.altura_caixa * x,
                    "meio",
                )
            )
    elementos.extend(textos)

    # -- régua separadora da estrutura (versão vertical) ----------------
    if espec.layout.value == "vertical" and espec.separador_estrutura:
        inicio = next(
            (i for i, item in enumerate(linhas) if item.grupo == "estrutura"), None
        )
        if inicio is not None and inicio > 0:
            base_nome = bases[inicio - 1]
            largura_texto = max(
                medidor.largura(t.conteudo, t.peso, t.altura_caixa) for t in textos
            )
            largura_regra = largura_texto + 2 * m.folga_regra * x
            y_regra = base_nome - (m.gap_estrutura * x) / 2.0
            eixo = (m.largura_grade / 2.0) * x
            elementos.append(
                Linha(
                    eixo - largura_regra / 2.0,
                    y_regra,
                    eixo + largura_regra / 2.0,
                    y_regra,
                    m.espessura_regra * x,
                    "regra",
                )
            )

    # -- caixa da marca -------------------------------------------------
    caixa = Caixa(
        -m.excesso_circulo * x,
        0.0,
        m.largura_grade * x,
        m.altura_simbolo * x,
    )
    for texto in textos:
        caixa = caixa.uniao(caixa_texto(texto, medidor))

    # -- margens --------------------------------------------------------
    margem = m.reserva * x if espec.reserva else 0.0
    esquerda = direita = topo = base_m = margem
    if espec.cooperada:
        folga = m.cooperada * x
        lado = espec.lado_cooperada
        if lado == "direita":
            direita = max(direita, folga)
        elif lado == "esquerda":
            esquerda = max(esquerda, folga)
        elif lado == "cima":
            topo = max(topo, folga)
        elif lado == "baixo":
            base_m = max(base_m, folga)
    margens = Margens(esquerda, direita, topo, base_m)

    dx = esquerda - caixa.x0
    dy = base_m - caixa.y0
    elementos = [
        _transladar(e, dx, dy) for e in elementos
    ]

    largura = caixa.largura + esquerda + direita
    altura = caixa.altura + base_m + topo

    # -- fundo ----------------------------------------------------------
    from .config import Fundo

    if espec.fundo is not Fundo.TRANSPARENTE:
        elementos.insert(
            0,
            Retangulo(0.0, 0.0, largura, altura, 0.0, "fundo"),
        )

    caixa_simbolo = Caixa(
        -m.excesso_circulo * x + dx,
        dy,
        m.largura_grade * x + dx,
        m.altura_simbolo * x + dy,
    )

    return Desenho(
        largura=_arredondar(largura),
        altura=_arredondar(altura),
        elementos=tuple(_arredondar_elemento(e) for e in elementos),
        caixa_marca=caixa.transladada(dx, dy),
        caixa_simbolo=caixa_simbolo,
        margens=margens,
        x=_arredondar(x),
        espec=espec,
    )


def _transladar(elemento: Elemento, dx: float, dy: float) -> Elemento:
    if isinstance(elemento, Retangulo):
        return Retangulo(
            elemento.x + dx,
            elemento.y + dy,
            elemento.largura,
            elemento.altura,
            elemento.raio,
            elemento.papel,
        )
    if isinstance(elemento, Circulo):
        return Circulo(elemento.cx + dx, elemento.cy + dy, elemento.r, elemento.papel)
    if isinstance(elemento, Texto):
        return Texto(
            elemento.x + dx,
            elemento.y + dy,
            elemento.conteudo,
            elemento.peso,
            elemento.altura_caixa,
            elemento.ancoragem,
            elemento.papel,
        )
    return Linha(
        elemento.x1 + dx,
        elemento.y1 + dy,
        elemento.x2 + dx,
        elemento.y2 + dy,
        elemento.espessura,
        elemento.papel,
    )


def _arredondar(valor: float) -> float:
    return round(valor, 6)


def _arredondar_elemento(elemento: Elemento) -> Elemento:
    if isinstance(elemento, Retangulo):
        return Retangulo(
            round(elemento.x, 6),
            round(elemento.y, 6),
            round(elemento.largura, 6),
            round(elemento.altura, 6),
            round(elemento.raio, 6),
            elemento.papel,
        )
    if isinstance(elemento, Circulo):
        return Circulo(
            round(elemento.cx, 6), round(elemento.cy, 6), round(elemento.r, 6), elemento.papel
        )
    if isinstance(elemento, Texto):
        return Texto(
            round(elemento.x, 6),
            round(elemento.y, 6),
            elemento.conteudo,
            elemento.peso,
            round(elemento.altura_caixa, 6),
            elemento.ancoragem,
            elemento.papel,
        )
    return Linha(
        round(elemento.x1, 6),
        round(elemento.y1, 6),
        round(elemento.x2, 6),
        round(elemento.y2, 6),
        round(elemento.espessura, 6),
        elemento.papel,
    )



