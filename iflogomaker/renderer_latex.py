"""Gerador de código TikZ/LaTeX.

O trecho gerado é autocontido: define as cores oficiais, aceita a fonte
Open Sans quando disponível e desenha a assinatura com coordenadas exatas
(em milímetros), idênticas às dos demais renderizadores. Pode ser exportado
como documento standalone ou como trecho para colar em um artigo.
"""

from __future__ import annotations

from .colors import cor_do_papel
from .colors import paleta as obter_paleta
from .fonts import Medidor, medidor_padrao
from .geometry import Circulo, Desenho, Linha, Retangulo, Texto

PT_POR_MM = 72.27 / 25.4

PREAMBULO_FONTE = r"""\usepackage{iftex}
\ifPDFTeX
  \IfFileExists{opensans.sty}{%
    \usepackage{opensans}%
    \newcommand{\iflogomakerFont}{\opensans}%
  }{%
    \newcommand{\iflogomakerFont}{\sffamily}%
    \PackageWarningNoLine{iflogomaker}{Pacote opensans ausente: usando fonte sans padrão}%
  }%
\else
  \usepackage{fontspec}%
  \IfFontExistsTF{Open Sans}{%
    \newfontfamily\iflogomakerFont{Open Sans}%
  }{%
    \newcommand{\iflogomakerFont}{\sffamily}%
    \PackageWarningNoLine{iflogomaker}{Fonte Open Sans ausente: usando fonte sans padrão}%
  }%
\fi"""

PREAMBULO_TIKZ = r"""\usepackage{tikz}
\usetikzlibrary{calc}"""


def _n(valor: float, casas: int = 3) -> str:
    texto = f"{valor:.{casas}f}".rstrip("0").rstrip(".")
    return texto if texto not in {"-0", ""} else "0"


def _escapar(texto: str) -> str:
    substituicoes = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    resultado = []
    for caractere in texto:
        resultado.append(substituicoes.get(caractere, caractere))
    return "".join(resultado)


def _definicoes_cores(desenho: Desenho) -> list[str]:
    paleta = obter_paleta(desenho.espec.esquema)
    cores = {
        "ifquadrado": cor_do_papel(paleta, "quadrado", desenho.espec.fundo),
        "ifcirculo": cor_do_papel(paleta, "circulo", desenho.espec.fundo),
        "iftexto": cor_do_papel(paleta, "texto", desenho.espec.fundo),
        "ifregra": cor_do_papel(paleta, "regra", desenho.espec.fundo),
        "iffundo": cor_do_papel(paleta, "fundo", desenho.espec.fundo),
    }
    linhas = []
    for nome, cor in cores.items():
        # O "%" no fim da linha evita que o \definecolor insira um espaço em
        # modo horizontal (o que alargaria o bounding box do documento).
        linhas.append(f"\\definecolor{{{nome}}}{{HTML}}{{{cor.hexa}}}%")
    return linhas


def _corpo_texto(desenho: Desenho, elemento: Texto, medidor: Medidor) -> float:
    return medidor.corpo_para_caixa(elemento.altura_caixa, elemento.peso)


def _tikzpicture(desenho: Desenho, medidor: Medidor) -> str:
    linhas: list[str] = []
    linhas.append("\\begin{tikzpicture}[x=1mm,y=1mm,line cap=butt]")
    largura = _n(desenho.largura)
    altura = _n(desenho.altura)
    linhas.append(
        f"  \\path[use as bounding box] (0,0) rectangle ({largura},{altura});"
    )
    for elemento in desenho.elementos:
        if isinstance(elemento, Retangulo):
            if elemento.papel == "fundo":
                linhas.append(
                    f"  \\fill[iffundo] (0,0) rectangle ({largura},{altura});"
                )
                continue
            raio = elemento.raio
            opcoes = f"if{elemento.papel}" if elemento.papel != "texto" else "ifquadrado"
            opcoes = {
                "quadrado": "ifquadrado",
                "circulo": "ifcirculo",
                "regra": "ifregra",
                "texto": "iftexto",
                "fundo": "iffundo",
            }[elemento.papel]
            if raio > 0:
                opcoes += f", rounded corners={_n(raio)}mm"
            linhas.append(
                f"  \\fill[{opcoes}] ({_n(elemento.x)},{_n(elemento.y)}) rectangle "
                f"({_n(elemento.x + elemento.largura)},{_n(elemento.y + elemento.altura)});"
            )
        elif isinstance(elemento, Circulo):
            linhas.append(
                f"  \\fill[ifcirculo] ({_n(elemento.cx)},{_n(elemento.cy)}) circle "
                f"({_n(elemento.r)});"
            )
        elif isinstance(elemento, Linha):
            linhas.append(
                f"  \\draw[ifregra, line width={_n(elemento.espessura)}mm] "
                f"({_n(elemento.x1)},{_n(elemento.y1)}) -- ({_n(elemento.x2)},{_n(elemento.y2)});"
            )
        elif isinstance(elemento, Texto):
            corpo_mm = _corpo_texto(desenho, elemento, medidor)
            corpo_pt = corpo_mm * PT_POR_MM
            ancoragem = "base" if elemento.ancoragem == "meio" else "base west"
            peso = "\\bfseries" if elemento.peso == "bold" else "\\mdseries"
            conteudo = _escapar(elemento.conteudo)
            linhas.append(
                f"  \\node[anchor={ancoragem}, inner sep=0pt, outer sep=0pt, "
                f"text=iftexto, font={{\\iflogomakerFont{peso}\\fontsize{{{_n(corpo_pt, 2)}pt}}"
                f"{{{_n(corpo_pt * 1.2, 2)}pt}}\\selectfont}}] at "
                f"({_n(elemento.x)},{_n(elemento.y)}) {{{conteudo}}};"
            )
    linhas.append("\\end{tikzpicture}")
    return "\n".join(linhas)


def renderizar(
    desenho: Desenho,
    *,
    documento: bool = False,
    medidor: Medidor | None = None,
    comentario: bool = True,
) -> str:
    """Gera o código TikZ. Com documento=True, retorna um .tex compilável."""
    medidor = medidor or medidor_padrao()
    corpo_cores = "\n".join(_definicoes_cores(desenho))
    figura = _tikzpicture(desenho, medidor)
    titulo = (
        f"% iflogomaker - Marca Instituto Federal | {desenho.espec.layout.value} / "
        f"{desenho.espec.variacao.value} / {desenho.espec.esquema.value}"
    )
    aviso = (
        "% Requer apenas tikz. Para fidelidade tipográfica use o pacote iflogomaker\n"
        "% (\\usepackage{instituto-federal-logomaker}) com a fonte Open Sans; sem ele a fonte cai\n"
        "% para a sans-serif do documento."
    )
    if not documento:
        partes = [
            titulo,
            aviso,
            "",
            "\\providecommand{\\iflogomakerFont}{\\sffamily}",
            "",
            corpo_cores,
            "",
            figura,
            "",
        ]
        return "\n".join(partes)

    cabecalho = f"""\\documentclass[border=0pt]{{standalone}}
\\usepackage[T1]{{fontenc}}
\\usepackage[utf8]{{inputenc}}
{PREAMBULO_TIKZ}
{PREAMBULO_FONTE}
"""
    corpo = f"""\\begin{{document}}
{corpo_cores}

{figura}
\\end{{document}}
"""
    return cabecalho + "\n" + corpo
