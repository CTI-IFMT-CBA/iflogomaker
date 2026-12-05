"""Modelo de configuração da marca Instituto Federal.

Todas as dimensões geométricas são expressas em múltiplos do módulo base x
(o lado de um quadrado do símbolo). O construtor iflogomaker.geometry.construir
converte esses múltiplos em milímetros usando 'altura' (altura total do
símbolo) como âncora de escala.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum

# ---------------------------------------------------------------------------
# Enums de domínio
# ---------------------------------------------------------------------------


class Layout(str, Enum):
    """Orientação da assinatura."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"

    @classmethod
    def de(cls, valor: str | Layout) -> Layout:
        if isinstance(valor, Layout):
            return valor
        chave = str(valor).strip().lower()
        aliases = {
            "h": cls.HORIZONTAL,
            "horizontal": cls.HORIZONTAL,
            "v": cls.VERTICAL,
            "vertical": cls.VERTICAL,
        }
        try:
            return aliases[chave]
        except KeyError as exc:  # pragma: no cover - mensagem de erro
            raise ValueError(
                f"orientação inválida: {valor!r} (use 'horizontal' ou 'vertical')"
            ) from exc


class Variacao(str, Enum):
    """Variações oficialmente previstas pelo Manual de Aplicação (2015)."""

    INSTITUCIONAL = "institucional"
    NOME = "nome"
    NOME_ESTRUTURA = "nome-estrutura"
    COMPLETA = "completa"
    COMPLETA_NOME = "completa-nome"

    @classmethod
    def de(cls, valor: str | Variacao) -> Variacao:
        if isinstance(valor, Variacao):
            return valor
        chave = str(valor).strip().lower().replace("_", "-").replace(" ", "-")
        aliases = {
            "institucional": cls.INSTITUCIONAL,
            "pura": cls.INSTITUCIONAL,
            "marca": cls.INSTITUCIONAL,
            "nome": cls.NOME,
            "padrao": cls.NOME,
            "marca-nome": cls.NOME,
            "nome-estrutura": cls.NOME_ESTRUTURA,
            "marca-nome-estrutura": cls.NOME_ESTRUTURA,
            "campus": cls.NOME_ESTRUTURA,
            "completa": cls.COMPLETA,
            "institucional-completa": cls.COMPLETA,
            "completa-nome": cls.COMPLETA_NOME,
            "completa+nome": cls.COMPLETA_NOME,
            "marca-institucional-completa-nome": cls.COMPLETA_NOME,
        }
        try:
            return aliases[chave]
        except KeyError as exc:  # pragma: no cover - mensagem de erro
            validos = ", ".join(v.value for v in cls)
            raise ValueError(
                f"variação inválida: {valor!r} (use uma de: {validos})"
            ) from exc

    @property
    def exige_nome(self) -> bool:
        return self in {
            Variacao.NOME,
            Variacao.NOME_ESTRUTURA,
            Variacao.COMPLETA_NOME,
        }

    @property
    def exige_estrutura(self) -> bool:
        return self is Variacao.NOME_ESTRUTURA

    @property
    def permitida_no_vertical(self) -> bool:
        """O manual veda a versão vertical com DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA."""
        return self not in {Variacao.COMPLETA, Variacao.COMPLETA_NOME}


class Esquema(str, Enum):
    """Esquemas cromáticos oficiais (Manual, p. 14-15)."""

    COLORIDA = "colorida"
    COLORIDA_ESCURA = "colorida-escura"
    MONO_POSITIVA = "mono-positiva"
    MONO_NEGATIVA = "mono-negativa"
    CINZA = "cinza"

    @classmethod
    def de(cls, valor: str | Esquema) -> Esquema:
        if isinstance(valor, Esquema):
            return valor
        chave = str(valor).strip().lower().replace("_", "-").replace(" ", "-")
        aliases = {
            "colorida": cls.COLORIDA,
            "colorida-padrao": cls.COLORIDA,
            "positiva": cls.COLORIDA,
            "colorida-escura": cls.COLORIDA_ESCURA,
            "colorida-fundo-escuro": cls.COLORIDA_ESCURA,
            "negativa-colorida": cls.COLORIDA_ESCURA,
            "mono": cls.MONO_POSITIVA,
            "monocromatica": cls.MONO_POSITIVA,
            "mono-positiva": cls.MONO_POSITIVA,
            "monocromatica-positiva": cls.MONO_POSITIVA,
            "mono-negativa": cls.MONO_NEGATIVA,
            "monocromatica-negativa": cls.MONO_NEGATIVA,
            "cinza": cls.CINZA,
            "grayscale": cls.CINZA,
            "escala-de-cinza": cls.CINZA,
        }
        try:
            return aliases[chave]
        except KeyError as exc:  # pragma: no cover - mensagem de erro
            validos = ", ".join(v.value for v in cls)
            raise ValueError(
                f"esquema inválido: {valor!r} (use um de: {validos})"
            ) from exc


class Fundo(str, Enum):
    """Fundo de exportação/previsualização."""

    TRANSPARENTE = "transparente"
    BRANCO = "branco"
    ESCURO = "escuro"

    @classmethod
    def de(cls, valor: str | Fundo) -> Fundo:
        if isinstance(valor, Fundo):
            return valor
        chave = str(valor).strip().lower()
        aliases = {
            "transparente": cls.TRANSPARENTE,
            "transparent": cls.TRANSPARENTE,
            "nenhum": cls.TRANSPARENTE,
            "branco": cls.BRANCO,
            "white": cls.BRANCO,
            "caixa-branca": cls.BRANCO,
            "escuro": cls.ESCURO,
            "dark": cls.ESCURO,
        }
        try:
            return aliases[chave]
        except KeyError as exc:  # pragma: no cover - mensagem de erro
            raise ValueError(
                f"fundo inválido: {valor!r} (use 'transparente', 'branco' ou 'escuro')"
            ) from exc


# ---------------------------------------------------------------------------
# Métricas (em múltiplos de x)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Metricas:
    """Todas as medidas da marca, em múltiplos do módulo x.

    Os valores padrão reproduzem o desenho do Manual de Aplicação da Marca
    Instituto Federal (3. ed., 2015). Consulte docs/geometria.md para a
    justificativa e para a medição das páginas 5 a 12 do manual.
    """

    # Malha do símbolo -------------------------------------------------
    lado_modulo: float = 1.0
    gutter: float = 0.20
    raio: float = 0.10
    diametro_circulo: float = 1.10
    colunas: int = 3
    linhas: int = 4

    # Assinatura horizontal -------------------------------------------
    gap_horizontal: float = 0.50

    # Assinatura vertical ---------------------------------------------
    gap_vertical: float = 0.70  # manual p. 8: "70% x" acima de INSTITUTO
    gap_estrutura: float = 0.80  # manual p. 8: "80% x" antes do bloco da estrutura
    espessura_regra: float = 0.05
    folga_regra: float = 0.50  # a régua ultrapassa o texto em 0,5x de cada lado

    # Tipografia -------------------------------------------------------
    entrelinha: float = 1.20  # passo entre linhas = x + gutter (uma linha de módulos)
    altura_caixa_regular: float = 0.75
    altura_caixa_marca: float = 1.00  # "INSTITUTO FEDERAL" nas versões com nome
    altura_caixa_completa: float = 0.75  # versão institucional completa
    altura_caixa_vertical: float = 1.00  # manual p. 8/11: caixa de 1,0x
    largura_max_nome: float = 6.00  # usado apenas com quebra automática
    # Na vertical, o bloco da estrutura é quebrado automaticamente; 8,0x
    # produz "Campus Cuiabá" / "Cel. Octayde" / "Jorge da Silva" e, para
    # "Campus Baixada do Sol", mantém o padrão do manual ("Campus" /
    # "Baixada do Sol"). Ajuste se necessário.
    largura_max_estrutura: float = 8.00

    # Áreas de proteção ------------------------------------------------
    reserva: float = 1.0
    cooperada: float = 3.0

    # Derivados --------------------------------------------------------
    @property
    def largura_grade(self) -> float:
        """Largura da malha de quadrados: 3x + 2 gutter."""
        return self.colunas * self.lado_modulo + (self.colunas - 1) * self.gutter

    @property
    def altura_grade(self) -> float:
        """Altura da malha de quadrados: 4x + 3 gutter."""
        return self.linhas * self.lado_modulo + (self.linhas - 1) * self.gutter

    @property
    def excesso_circulo(self) -> float:
        """Quanto o círculo transborda a malha (metade da diferença de diâmetro)."""
        return (self.diametro_circulo - self.lado_modulo) / 2.0

    @property
    def largura_simbolo(self) -> float:
        # o círculo transborda apenas à esquerda (centrado na célula 1,1)
        return self.largura_grade + self.excesso_circulo

    @property
    def altura_simbolo(self) -> float:
        """Altura total do símbolo, já incluindo o transbordo superior do círculo."""
        return self.altura_grade + self.excesso_circulo

    @property
    def passo(self) -> float:
        """Distância entre eixos de colunas/linhas consecutivas."""
        return self.lado_modulo + self.gutter


# ---------------------------------------------------------------------------
# Especificação de uma assinatura
# ---------------------------------------------------------------------------

LADOS_COOPERADA = ("direita", "esquerda", "cima", "baixo")
UNIDADES = ("mm", "cm", "in", "pt", "px")


@dataclass(frozen=True)
class Especificacao:
    """Descreve qual assinatura gerar e como ela deve ser renderizada.

    A geometria em si não é armazenada aqui: ela é derivada de Metricas.
    """

    instituto: str | None = None
    sigla: str | None = None
    estrutura: str | None = None
    tipo_estrutura: str = "Campus"

    layout: Layout = Layout.HORIZONTAL
    variacao: Variacao = Variacao.NOME
    esquema: Esquema = Esquema.COLORIDA
    fundo: Fundo = Fundo.TRANSPARENTE

    altura: float = 25.0  # altura total do símbolo, em milímetros
    unidade: str = "mm"

    reserva: bool = False
    cooperada: bool = False
    lado_cooperada: str = "direita"

    quebrar_nome: bool = False
    separador_estrutura: bool = True

    # Guardrails: qualquer tentativa de violar o manual deve ser explícita.
    rotacao: float = 0.0
    escala_x: float = 1.0
    escala_y: float = 1.0
    contorno: bool = False
    sombra: bool = False
    fonte: str = "Open Sans"

    metricas: Metricas = field(default_factory=Metricas)

    def __post_init__(self) -> None:
        object.__setattr__(self, "layout", Layout.de(self.layout))
        object.__setattr__(self, "variacao", Variacao.de(self.variacao))
        object.__setattr__(self, "esquema", Esquema.de(self.esquema))
        object.__setattr__(self, "fundo", Fundo.de(self.fundo))
        if self.lado_cooperada not in LADOS_COOPERADA:
            raise ValueError(
                f"lado_cooperada inválido: {self.lado_cooperada!r} "
                f"(use um de {', '.join(LADOS_COOPERADA)})"
            )
        if self.altura <= 0:
            raise ValueError("altura deve ser positiva")
        if self.unidade not in UNIDADES:
            raise ValueError(f"unidade inválida: {self.unidade!r}")

    # -- derivados ------------------------------------------------------
    @property
    def x(self) -> float:
        """Tamanho do módulo, em milímetros."""
        return self.altura_mm / self.metricas.altura_simbolo

    @property
    def altura_mm(self) -> float:
        """Altura do símbolo convertida para milímetros."""
        fatores = {"mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72.27}
        if self.unidade == "px":
            # Pixels não têm tamanho físico; adota-se 96 dpi (CSS) como referência.
            return self.altura * 25.4 / 96.0
        return self.altura * fatores[self.unidade]

    @property
    def nome_exibicao(self) -> str:
        """Nome do instituto já normalizado para exibição."""
        return " ".join((self.instituto or "").split())

    @property
    def estrutura_exibicao(self) -> str:
        """Texto completo da estrutura: "Campus Cuiabá - ..."."""
        nome = " ".join((self.estrutura or "").split())
        tipo = " ".join((self.tipo_estrutura or "").split())
        if not nome:
            return ""
        if tipo and nome.lower().startswith(tipo.lower()):
            return nome
        return f"{tipo} {nome}".strip()

    @property
    def nome_estrutura_exibicao(self) -> str:
        """Somente o nome da estrutura, sem o tipo (usado na versão vertical)."""
        nome = " ".join((self.estrutura or "").split())
        tipo = " ".join((self.tipo_estrutura or "").split())
        if tipo and nome.lower().startswith(tipo.lower()):
            nome = nome[len(tipo) :].strip(" -–—")
        return nome

    @property
    def tipo_estrutura_exibicao(self) -> str:
        return " ".join((self.tipo_estrutura or "").split())

    def com(self, **mudancas: object) -> Especificacao:
        """Retorna uma cópia com campos alterados (API funcional)."""
        return replace(self, **mudancas)


#: Altura mínima de impressão do símbolo (Manual, p. 13).
ALTURA_MINIMA_IMPRESSAO_MM = 10.0
#: Altura mínima em tela (Manual, p. 13).
ALTURA_MINIMA_TELA_PX = 30.0
