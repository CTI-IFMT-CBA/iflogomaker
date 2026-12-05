"""Guardrails do Manual de Aplicação da Marca Instituto Federal.

A validação é separada da construção para que a CLI, a aplicação web e a API
possam reportar todos os problemas de uma vez, com códigos estáveis.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .config import (
    ALTURA_MINIMA_IMPRESSAO_MM,
    ALTURA_MINIMA_TELA_PX,
    Especificacao,
    Esquema,
    Fundo,
    Variacao,
)


@dataclass(frozen=True)
class Problema:
    """Um problema (erro) ou alerta (aviso) de conformidade."""

    codigo: str
    nivel: str  # "erro" | "aviso"
    mensagem: str

    @property
    def erro(self) -> bool:
        return self.nivel == "erro"

    def __str__(self) -> str:
        rotulo = "ERRO" if self.erro else "AVISO"
        return f"[{rotulo} {self.codigo}] {self.mensagem}"


class ErroValidacao(ValueError):
    """Levantado quando a assinatura viola uma regra não negociável."""

    def __init__(self, problemas: list[Problema]) -> None:
        self.problemas = [p for p in problemas if p.erro]
        super().__init__("; ".join(str(p) for p in self.problemas))


def _erro(codigo: str, mensagem: str) -> Problema:
    return Problema(codigo, "erro", mensagem)


def _aviso(codigo: str, mensagem: str) -> Problema:
    return Problema(codigo, "aviso", mensagem)


def verificar(
    espec: Especificacao,
    *,
    dpi: int = 300,
    alvo: str = "impressao",
) -> list[Problema]:
    """Retorna a lista completa de erros e avisos para a especificação."""
    problemas: list[Problema] = []

    # -- combinações vedadas -------------------------------------------
    if espec.layout.value == "vertical" and not espec.variacao.permitida_no_vertical:
        problemas.append(
            _erro(
                "E100",
                "A versão vertical com 'DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA' é "
                "expressamente vedada pelo manual (p. 11 e p. 17).",
            )
        )

    # -- campos obrigatórios -------------------------------------------
    if espec.variacao.exige_nome and not espec.nome_exibicao:
        problemas.append(
            _erro("E101", f"A variação '{espec.variacao.value}' exige o nome do instituto.")
        )
    if espec.variacao.exige_estrutura and not espec.estrutura_exibicao:
        problemas.append(
            _erro(
                "E102",
                f"A variação '{espec.variacao.value}' exige a estrutura "
                "(campus, polo, centro de referência etc.).",
            )
        )
    if not espec.nome_exibicao and espec.variacao.exige_nome is False:
        pass  # variações puramente institucionais não usam nome

    # -- redução máxima ------------------------------------------------
    altura_mm = espec.altura_mm
    if altura_mm < ALTURA_MINIMA_IMPRESSAO_MM - 1e-9:
        problemas.append(
            _erro(
                "E110",
                f"Altura total do símbolo ({altura_mm:.2f} mm) abaixo do mínimo "
                f"de {ALTURA_MINIMA_IMPRESSAO_MM:.0f} mm (1 cm) para impressão "
                "(manual, p. 13).",
            )
        )
    altura_px = altura_mm * dpi / 25.4
    if alvo == "tela" and altura_px < ALTURA_MINIMA_TELA_PX - 1e-9:
        problemas.append(
            _aviso(
                "W110",
                f"Altura total do símbolo em tela ({altura_px:.1f} px a {dpi} dpi) "
                f"abaixo do mínimo de {ALTURA_MINIMA_TELA_PX:.0f} px (manual, p. 13).",
            )
        )

    # -- integridade geométrica ---------------------------------------
    if abs(espec.rotacao) > 1e-9:
        problemas.append(
            _erro("E120", "Rotação da marca é vedada (manual, p. 17 - 'Não rotacionar').")
        )
    if (
        abs(espec.escala_x - 1.0) > 1e-9 or abs(espec.escala_y - 1.0) > 1e-9
    ) and abs(espec.escala_x - espec.escala_y) > 1e-9:
        problemas.append(
            _erro(
                "E121",
                "Distorção não proporcional é vedada; a proporção da marca é "
                "travada (manual, p. 17 - 'Não distorcer').",
            )
        )
    if espec.contorno:
        problemas.append(
            _erro("E122", "Contorno (outline) é vedado (manual, p. 17 - 'Não utilizar outline').")
        )
    if espec.sombra:
        problemas.append(
            _erro(
                "E123",
                "Sombras e efeitos são vedados (manual, p. 17 - 'Não estilizar marca').",
            )
        )
    if espec.fonte != "Open Sans":
        problemas.append(
            _erro(
                "E124",
                f"Somente Open Sans é permitida; recebido {espec.fonte!r} "
                "(manual, p. 16).",
            )
        )

    # -- fundos e contraste -------------------------------------------
    if espec.fundo is Fundo.BRANCO and not espec.reserva:
        problemas.append(
            _aviso(
                "W130",
                "Caixa branca de proteção exige a reserva de integridade de 1x; "
                "a reserva foi ativada automaticamente (manual, p. 19).",
            )
        )
    if espec.esquema is Esquema.MONO_NEGATIVA and espec.fundo is not Fundo.ESCURO:
        problemas.append(
            _aviso(
                "W140",
                "A versão monocromática negativa (branco) é invisível sobre "
                "fundo branco/transparente; use fundo escuro ou imagem colorida.",
            )
        )
    if espec.esquema is Esquema.COLORIDA_ESCURA and espec.fundo is Fundo.BRANCO:
        problemas.append(
            _aviso(
                "W141",
                "Tipografia branca sobre caixa branca: use fundo escuro ou o "
                "esquema colorido padrão.",
            )
        )
    if espec.esquema is Esquema.COLORIDA and espec.fundo is Fundo.ESCURO:
        problemas.append(
            _aviso(
                "W142",
                "Texto preto sobre fundo escuro tem baixo contraste; prefira o "
                "esquema 'colorida-escura' (tipografia branca).",
            )
        )

    # -- proporções de aplicação --------------------------------------
    if espec.cooperada and espec.reserva:
        problemas.append(
            _aviso(
                "W150",
                "Assinatura cooperada usa 3x de afastamento; a reserva de 1x já "
                "está contida nesse valor.",
            )
        )
    if (
        espec.layout.value == "horizontal"
        and espec.variacao is Variacao.NOME
        and espec.nome_exibicao
        and len(espec.nome_exibicao) > 60
    ):
        problemas.append(
            _aviso(
                "W160",
                "Nome do instituto muito longo; avalie a versão vertical ou "
                "a quebra em duas linhas.",
            )
        )

    return problemas


def normalizar(
    espec: Especificacao, ignorar: frozenset[str] | set[str] | tuple[str, ...] = ()
) -> Especificacao:
    """Aplica correções automáticas seguras e levanta erros impeditivos.

    * ativa a reserva de integridade quando há caixa branca de proteção;
    * valida erros estruturais (combinação vedada, campos ausentes, guardrails).

    'ignorar' permite suprimir erros específicos já tratados pelo chamador
    (a CLI usa isso apenas para a redução máxima, com aviso explícito).
    """
    problemas = verificar(espec)
    erros = [p for p in problemas if p.erro and p.codigo not in ignorar]
    if erros:
        raise ErroValidacao(erros)
    if espec.fundo is Fundo.BRANCO and not espec.reserva:
        return replace(espec, reserva=True)
    return espec


def apenas_erros(problemas: list[Problema]) -> list[Problema]:
    return [p for p in problemas if p.erro]


def resumo(espec: Especificacao) -> dict[str, object]:
    """Metadados úteis para CLI/app (dimensões e identidade da assinatura)."""
    m = espec.metricas
    return {
        "x_mm": round(espec.x, 4),
        "altura_simbolo_mm": round(espec.altura_mm, 4),
        "largura_simbolo_mm": round(m.largura_simbolo * espec.x, 4),
        "altura_grade_mm": round(m.altura_grade * espec.x, 4),
        "largura_grade_mm": round(m.largura_grade * espec.x, 4),
        "layout": espec.layout.value,
        "variacao": espec.variacao.value,
        "esquema": espec.esquema.value,
        "fundo": espec.fundo.value,
        "reserva": espec.reserva,
    }
