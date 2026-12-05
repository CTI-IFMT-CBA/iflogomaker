"""Fachada de alto nível: validar, construir e exportar assinaturas."""

from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass, replace
from importlib import resources
from pathlib import Path

from . import renderer_latex, renderer_pdf, renderer_png, renderer_svg
from .config import Especificacao, Fundo
from .geometry import Desenho, construir
from .validation import ErroValidacao, Problema, verificar


@dataclass(frozen=True)
class Resultado:
    """Resultado de uma geração: desenho, avisos e arquivos escritos."""

    desenho: Desenho
    problemas: tuple[Problema, ...]
    arquivos: tuple[Path, ...] = ()


FORMATOS = ("svg", "png", "png-transparente", "png-branco", "jpg", "pdf", "tex", "zip")


def parse_altura(valor: str | float, unidade_padrao: str = "mm") -> tuple[float, str]:
    """Interpreta "25mm", "2,5cm", "1in", "120px" ou um número puro."""
    if isinstance(valor, (int, float)):
        return float(valor), unidade_padrao
    texto = str(valor).strip().lower().replace(",", ".")
    casamento = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)\s*(mm|cm|in|pt|px)?", texto)
    if not casamento:
        raise ValueError(
            f"altura inválida: {valor!r} (exemplos: 25mm, 2.5cm, 1in, 120px)"
        )
    numero = float(casamento.group(1))
    unidade = casamento.group(2) or unidade_padrao
    return numero, unidade


def validar(
    espec: Especificacao, *, dpi: int = 300, alvo: str = "impressao"
) -> list[Problema]:
    return verificar(espec, dpi=dpi, alvo=alvo)


def preparar(
    espec: Especificacao,
    *,
    dpi: int = 300,
    alvo: str = "impressao",
    forcar: bool = False,
) -> tuple[Desenho, list[Problema]]:
    """Valida e constrói, permitindo forçar apenas a redução máxima.

    Regras estruturais (versão vertical completa, campos ausentes, distorção)
    nunca são forçáveis.
    """
    problemas = verificar(espec, dpi=dpi, alvo=alvo)
    erros = [p for p in problemas if p.erro]
    forcaveis = {"E110"}
    if erros and not (forcar and all(p.codigo in forcaveis for p in erros)):
        raise ErroValidacao(erros)
    ignorar = forcaveis if forcar else ()
    return construir(espec, ignorar=ignorar), problemas


def variante_fundo(desenho: Desenho, fundo: Fundo) -> Desenho:
    """Reconstrói o desenho com outro fundo (mantendo a reserva correta)."""
    fundo = Fundo.de(fundo)
    espec = desenho.espec
    if fundo is Fundo.BRANCO:
        espec = replace(espec, fundo=fundo, reserva=True)
    else:
        espec = replace(espec, fundo=fundo)
    return construir(espec)


def renderizar(
    desenho: Desenho,
    formato: str,
    *,
    dpi: int = 300,
    cmyk: bool = False,
    texto_svg: str = "curvas",
    tex_completo: bool = False,
) -> bytes:
    """Serializa o desenho no formato pedido (exceto ZIP)."""
    formato = formato.lower()
    if formato == "svg":
        return renderer_svg.renderizar(desenho, texto=texto_svg).encode("utf-8")
    if formato in {"png", "png-transparente"}:
        alvo = desenho
        if formato == "png-transparente":
            alvo = variante_fundo(desenho, Fundo.TRANSPARENTE)
        return renderer_png.renderizar_png(alvo, dpi=dpi)
    if formato == "png-branco":
        return renderer_png.renderizar_png(variante_fundo(desenho, Fundo.BRANCO), dpi=dpi)
    if formato == "jpg":
        return renderer_png.renderizar_jpg(desenho, dpi=dpi)
    if formato == "pdf":
        return renderer_pdf.renderizar(desenho, cmyk=cmyk)
    if formato == "tex":
        return renderer_latex.renderizar(
            desenho, documento=tex_completo
        ).encode("utf-8")
    raise ValueError(f"formato inválido: {formato!r} (use um de {', '.join(FORMATOS)})")


def slug(texto: str, limite: int = 80) -> str:
    """Converte um texto em nome de arquivo seguro e legível."""
    normalizado = unicodedata.normalize("NFKD", texto)
    ascii_ = "".join(c for c in normalizado if not unicodedata.combining(c))
    ascii_ = re.sub(r"[^A-Za-z0-9]+", "-", ascii_).strip("-").lower()
    return ascii_[:limite].strip("-") or "marca"


def nome_base(desenho: Desenho) -> str:
    """Nome de arquivo padrão, sem extensão, derivado da assinatura."""
    e = desenho.espec
    partes = [e.layout.value, e.variacao.value]
    partes.append(e.sigla or e.instituto or "if")
    if e.instituto and e.sigla:
        partes.append(e.instituto)
    if e.estrutura and e.variacao.value == "nome-estrutura":
        partes.append(f"{e.tipo_estrutura} {e.estrutura}")
    partes.append(e.esquema.value)
    return slug(" ".join(partes), limite=120)


def extensao(formato: str) -> str:
    if formato in {"png", "png-transparente", "png-branco"}:
        return "png"
    if formato == "tex":
        return "tex"
    return formato


def exportar(
    desenho: Desenho,
    formato: str,
    diretorio: str | Path,
    *,
    dpi: int = 300,
    cmyk: bool = False,
    texto_svg: str = "curvas",
    tex_completo: bool = False,
    nome: str | None = None,
) -> Path:
    """Grava um arquivo no diretório indicado e retorna o caminho."""
    formato = formato.lower()
    if formato == "zip":
        destino = Path(diretorio)
        destino.mkdir(parents=True, exist_ok=True)
        caminho = destino / f"{nome or nome_base(desenho)}-latex.zip"
        caminho.write_bytes(pacote_zip(desenho, dpi=dpi))
        return caminho
    if formato not in FORMATOS:
        raise ValueError(
            f"formato inválido: {formato!r} (use um de {', '.join(FORMATOS)})"
        )
    pasta = Path(diretorio)
    pasta.mkdir(parents=True, exist_ok=True)
    base = nome or nome_base(desenho)
    caminho = pasta / f"{base}.{extensao(formato)}"
    if formato == "png-branco":
        caminho = pasta / f"{base}-fundo-branco.png"
    elif formato == "png-transparente":
        caminho = pasta / f"{base}-transparente.png"
    caminho.write_bytes(
        renderizar(
            desenho,
            formato,
            dpi=dpi,
            cmyk=cmyk,
            texto_svg=texto_svg,
            tex_completo=tex_completo,
        )
    )
    return caminho


def exportar_varios(
    desenho: Desenho,
    formatos: list[str],
    diretorio: str | Path,
    *,
    dpi: int = 300,
    cmyk: bool = False,
    texto_svg: str = "curvas",
    tex_completo: bool = False,
    nome: str | None = None,
) -> list[Path]:
    return [
        exportar(
            desenho,
            formato,
            diretorio,
            dpi=dpi,
            cmyk=cmyk,
            texto_svg=texto_svg,
            tex_completo=tex_completo,
            nome=nome,
        )
        for formato in formatos
    ]


def _ler_recurso(*partes: str) -> bytes:
    alvo = resources.files("iflogomaker")
    for parte in partes:
        alvo = alvo / parte
    return alvo.read_bytes()


README_PACOTE = r"""Pacote iflogomaker (LaTeX)
=====================

\usepackage{instituto-federal-logomaker}

\iflogomaker[layout=horizontal, variacao=nome, instituto={Mato Grosso}]{25mm}

Consulte o README do repositório para todas as opções. A fonte Open Sans
é usada quando instalada (pacote 'opensans' no pdfLaTeX ou fonte do sistema
no XeLaTeX/LuaLaTeX); caso contrário, a sans-serif padrão é usada.
"""


def pacote_zip(desenho: Desenho, *, dpi: int = 300) -> bytes:
    """Gera um ZIP com o pacote LaTeX e um exemplo pronto para compilar."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("instituto-federal-logomaker/instituto-federal-logomaker.sty", _ler_recurso("data", "latex", "instituto-federal-logomaker.sty"))
        z.writestr("iflogomaker/README.md", README_PACOTE)
        z.writestr(
            "iflogomaker/exemplo.tex",
            renderer_latex.renderizar(desenho, documento=True),
        )
        z.writestr(
            "iflogomaker/LICENSE",
            "LPPL 1.3c - LaTeX Project Public License\n"
            "https://www.latex-project.org/lppl/lppl-1-3c/\n",
        )
    return buffer.getvalue()
