"""Interface de linha de comando (Typer).

Exemplos
--------
    iflogomaker gerar -i IFMT -c "Cuiaba - Cel. Octayde Jorge da Silva" \
        --variacao nome-estrutura -f svg,png,pdf -o saida

    iflogomaker lote exemplos/lote.csv -o saida -f svg,png --dpi 300

    iflogomaker listar --campi IFMT
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import typer

from . import __version__
from .api import (
    FORMATOS,
    ErroValidacao,
    exportar_varios,
    nome_base,
    parse_altura,
    preparar,
    validar,
)
from .colors import BRANCO, CINZA50, PRETO, VERDE, VERMELHO
from .config import Especificacao
from .fonts import diretorio_fontes
from .presets import (
    campi,
    institutos,
    por_sigla,
    resolver,
    tipos_estrutura,
)
from .validation import Problema

app = typer.Typer(
    name="iflogomaker",
    help="Gerador parametrico da marca Instituto Federal (Manual 2015).",
    add_completion=True,
    no_args_is_help=True,
    rich_markup_mode=None,
)


def _versao_callback(valor: bool) -> None:
    if valor:
        typer.echo(f"iflogomaker {__version__}")
        raise typer.Exit()


@app.callback()
def principal(
    versao: bool = typer.Option(
        False,
        "--versao",
        "--version",
        callback=_versao_callback,
        is_eager=True,
        help="Mostra a versao e sai.",
    ),
) -> None:
    """Gerador parametrico da marca Instituto Federal."""


def _bool(valor: object, padrao: bool = False) -> bool:
    if valor is None:
        return padrao
    if isinstance(valor, bool):
        return valor
    texto = str(valor).strip().lower()
    if texto in {"1", "true", "sim", "s", "yes", "y"}:
        return True
    if texto in {"0", "false", "nao", "não", "n", "no"}:
        return False
    return padrao


def _formatos(texto: str | list[str]) -> list[str]:
    itens = texto if isinstance(texto, list) else texto.replace(";", ",").split(",")
    resultado: list[str] = []
    for item in itens:
        item = item.strip().lower()
        if not item:
            continue
        if item not in FORMATOS:
            raise typer.BadParameter(
                f"formato desconhecido: {item!r} (use {', '.join(FORMATOS)})"
            )
        if item not in resultado:
            resultado.append(item)
    return resultado or ["svg"]


def _espec(
    *,
    instituto: str | None,
    nome: str | None,
    campus: str | None,
    tipo_estrutura: str,
    layout: str,
    variacao: str,
    esquema: str,
    altura: str,
    reserva: bool,
    fundo: str,
    cooperada: bool,
    lado_cooperada: str,
    quebrar_nome: bool,
    separador: bool,
) -> Especificacao:
    if not instituto and not nome:
        raise typer.BadParameter(
            "informe --instituto (sigla ou nome) ou --nome para a linha do instituto."
        )
    registro = resolver(instituto) if instituto else None
    nome_final = nome or (registro.nome if registro else instituto)
    numero, unidade = parse_altura(altura)
    return Especificacao(
        instituto=nome_final,
        sigla=registro.sigla if registro else None,
        estrutura=campus or None,
        tipo_estrutura=tipo_estrutura,
        layout=layout,
        variacao=variacao,
        esquema=esquema,
        fundo=fundo,
        altura=numero,
        unidade=unidade,
        reserva=reserva,
        cooperada=cooperada,
        lado_cooperada=lado_cooperada,
        quebrar_nome=quebrar_nome,
        separador_estrutura=separador,
    )


def _mostrar_problemas(problemas: list[Problema]) -> None:
    for problema in problemas:
        cor = typer.colors.RED if problema.erro else typer.colors.YELLOW
        typer.secho(str(problema), fg=cor, err=problema.erro)


def _resumo(espec: Especificacao, desenho) -> str:
    m = desenho.espec.metricas
    return (
        f"x = {desenho.x:.3f} mm | simbolo = {m.largura_simbolo * desenho.x:.1f}"
        f" x {m.altura_simbolo * desenho.x:.1f} mm |"
        f" arquivo = {desenho.largura:.1f} x {desenho.altura:.1f} mm"
    )


@app.command("gerar")
def gerar(
    instituto: str | None = typer.Option(
        None, "--instituto", "-i", help="Sigla, nome curto ou denominacao completa."
    ),
    nome: str | None = typer.Option(
        None, "--nome", help="Sobrescreve o nome exibido (ex.: 'Mato Grosso')."
    ),
    campus: str | None = typer.Option(
        None, "--campus", "-c", help="Nome da estrutura (ex.: 'Cuiaba - Cel. Octayde...')."
    ),
    tipo_estrutura: str = typer.Option(
        "Campus", "--tipo-estrutura", help="Campus, Campus Avancado, Polo de Inovacao..."
    ),
    layout: str = typer.Option(
        "horizontal", "--layout", "-l", help="horizontal | vertical"
    ),
    variacao: str = typer.Option(
        "nome",
        "--variacao",
        "-v",
        help="institucional | nome | nome-estrutura | completa | completa-nome",
    ),
    esquema: str = typer.Option(
        "colorida",
        "--esquema",
        "-e",
        help="colorida | colorida-escura | mono-positiva | mono-negativa | cinza",
    ),
    altura: str = typer.Option(
        "25mm", "--altura", "-a", help="Altura total do simbolo (ex.: 25mm, 2.5cm, 120px)."
    ),
    reserva: bool = typer.Option(
        False,
        "--margem-seguranca/--sem-margem",
        help="Reserva de integridade de 1x ao redor da marca.",
    ),
    fundo: str = typer.Option(
        "transparente", "--fundo", help="transparente | branco | escuro"
    ),
    formato: str = typer.Option(
        "svg", "--formato", "-f", help="svg,png,png-transparente,png-branco,jpg,pdf,tex,zip"
    ),
    dpi: int = typer.Option(300, "--dpi", help="Resolucao para PNG/JPG."),
    saida: Path = typer.Option(Path("saida"), "--saida", "-o", help="Diretorio de saida."),
    cmyk: bool = typer.Option(False, "--cmyk", help="PDF em CMYK (impressao)."),
    texto_svg: str = typer.Option(
        "curvas", "--texto-svg", help="curvas (contornos) | fonte (TTF embutido)."
    ),
    tex_completo: bool = typer.Option(
        False,
        "--tex-completo",
        help="Exporta o .tex como documento completo (padrao: trecho TikZ).",
    ),
    cooperada: bool = typer.Option(
        False, "--cooperada", help="Reserva 3x para assinatura cooperada."
    ),
    lado_cooperada: str = typer.Option(
        "direita", "--lado-cooperada", help="direita | esquerda | cima | baixo"
    ),
    quebrar_nome: bool = typer.Option(
        False, "--quebrar-nome", help="Quebra automatica do nome na versao vertical."
    ),
    sem_separador: bool = typer.Option(
        False, "--sem-separador", help="Omite a regua antes do bloco da estrutura."
    ),
    forcar: bool = typer.Option(
        False, "--forcar", help="Permite gerar abaixo da reducao minima (com aviso)."
    ),
    json_saida: bool = typer.Option(False, "--json", help="Saida em JSON."),
) -> None:
    """Gera uma unica assinatura."""
    try:
        espec = _espec(
            instituto=instituto,
            nome=nome,
            campus=campus,
            tipo_estrutura=tipo_estrutura,
            layout=layout,
            variacao=variacao,
            esquema=esquema,
            altura=altura,
            reserva=reserva,
            fundo=fundo,
            cooperada=cooperada,
            lado_cooperada=lado_cooperada,
            quebrar_nome=quebrar_nome,
            separador=not sem_separador,
        )
        desenho, problemas = preparar(espec, dpi=dpi, forcar=forcar)
    except ErroValidacao as exc:
        _mostrar_problemas(exc.problemas)
        typer.secho("Geracao bloqueada pelas regras do manual.", fg=typer.colors.RED, err=True)
        raise typer.Exit(2) from exc
    except (ValueError, typer.BadParameter) as exc:
        typer.secho(f"erro: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(2) from exc

    _mostrar_problemas(problemas)
    arquivos = exportar_varios(
        desenho,
        _formatos(formato),
        saida,
        dpi=dpi,
        cmyk=cmyk,
        texto_svg=texto_svg,
        tex_completo=tex_completo,
    )
    if json_saida:
        typer.echo(
            json.dumps(
                {
                    "nome_base": nome_base(desenho),
                    "x_mm": round(desenho.x, 4),
                    "canvas_mm": [round(desenho.largura, 3), round(desenho.altura, 3)],
                    "arquivos": [str(a) for a in arquivos],
                    "avisos": [str(p) for p in problemas if not p.erro],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    typer.secho(_resumo(espec, desenho), fg=typer.colors.CYAN)
    for arquivo in arquivos:
        typer.secho(f"  -> {arquivo}", fg=typer.colors.GREEN)


@app.command("lote")
def lote(
    entrada: Path = typer.Argument(..., help="Arquivo .csv ou .json com a lista."),
    saida: Path = typer.Option(Path("saida"), "--saida", "-o"),
    formato: str = typer.Option("svg", "--formato", "-f"),
    dpi: int = typer.Option(300, "--dpi"),
    forcar: bool = typer.Option(False, "--forcar"),
    cmyk: bool = typer.Option(False, "--cmyk"),
    texto_svg: str = typer.Option("curvas", "--texto-svg"),
    tex_completo: bool = typer.Option(False, "--tex-completo"),
) -> None:
    """Gera varias assinaturas em lote (CSV ou JSON)."""
    if not entrada.exists():
        typer.secho(f"arquivo nao encontrado: {entrada}", fg=typer.colors.RED, err=True)
        raise typer.Exit(2)
    if entrada.suffix.lower() == ".json":
        bruto = json.loads(entrada.read_text(encoding="utf-8"))
        if isinstance(bruto, dict):
            bruto = bruto.get("itens", bruto.get("items", []))
        registros = list(bruto)
    else:
        with entrada.open(newline="", encoding="utf-8-sig") as arquivo:
            registros = list(csv.DictReader(arquivo))
    if not registros:
        typer.secho("nenhum registro encontrado.", fg=typer.colors.YELLOW, err=True)
        raise typer.Exit(1)

    formatos = _formatos(formato)
    total = len(registros)
    falhas = 0
    gerados = 0
    for indice, registro in enumerate(registros, start=1):
        registro = {str(k).strip(): v for k, v in registro.items() if k}
        instituto = registro.get("instituto") or registro.get("sigla")
        try:
            espec = Especificacao(
                instituto=(
                    (resolver(instituto).nome if resolver(instituto) else instituto)
                    if instituto
                    else registro.get("nome")
                ),
                sigla=(resolver(instituto).sigla if instituto and resolver(instituto) else None),
                estrutura=registro.get("campus") or registro.get("estrutura"),
                tipo_estrutura=registro.get("tipo_estrutura") or "Campus",
                layout=registro.get("layout") or "horizontal",
                variacao=registro.get("variacao") or "nome",
                esquema=registro.get("esquema") or "colorida",
                fundo=registro.get("fundo") or "transparente",
                altura=float(parse_altura(registro.get("altura") or "25mm")[0]),
                unidade=parse_altura(registro.get("altura") or "25mm")[1],
                reserva=_bool(registro.get("reserva") or registro.get("margem")),
                cooperada=_bool(registro.get("cooperada")),
                quebrar_nome=_bool(registro.get("quebrar_nome")),
            )
            item_dpi = int(registro.get("dpi") or dpi)
            desenho, problemas = preparar(
                espec, dpi=item_dpi, forcar=forcar or _bool(registro.get("forcar"))
            )
        except (ErroValidacao, ValueError, typer.BadParameter) as exc:
            falhas += 1
            typer.secho(f"[{indice}/{total}] ERRO: {exc}", fg=typer.colors.RED, err=True)
            continue
        prefixo = registro.get("arquivo") or registro.get("nome_arquivo")
        arquivos = exportar_varios(
            desenho,
            formatos,
            saida,
            dpi=item_dpi,
            cmyk=cmyk,
            texto_svg=texto_svg,
            tex_completo=tex_completo,
            nome=prefixo,
        )
        gerados += 1
        typer.secho(
            f"[{indice}/{total}] {nome_base(desenho)}: "
            + ", ".join(a.name for a in arquivos),
            fg=typer.colors.GREEN,
        )
        _mostrar_problemas(problemas)
    typer.secho(
        f"concluido: {gerados} gerados, {falhas} falhas, {total} registros.",
        fg=typer.colors.CYAN,
    )
    if falhas:
        raise typer.Exit(2)


@app.command("listar")
def listar(
    uf: str | None = typer.Option(None, "--uf", help="Filtra por unidade federativa."),
    busca: str | None = typer.Option(None, "--busca", help="Busca por sigla/nome."),
    campus_de: str | None = typer.Option(
        None, "--campi", help="Lista os campi de exemplo de uma sigla."
    ),
    tipos: bool = typer.Option(False, "--tipos", help="Lista os tipos de estrutura."),
    json_saida: bool = typer.Option(False, "--json"),
) -> None:
    """Lista institutos, campi ou tipos de estrutura."""
    if campus_de:
        registro = por_sigla(campus_de)
        if not registro:
            typer.secho(f"sigla desconhecida: {campus_de}", fg=typer.colors.RED, err=True)
            raise typer.Exit(2)
        itens = list(campi(registro.sigla))
        for item in itens:
            typer.echo(item)
        if not itens:
            typer.secho("(sem campi de exemplo para esta sigla)", fg=typer.colors.YELLOW)
        return
    if tipos:
        for tipo in tipos_estrutura():
            typer.echo(tipo)
        return
    itens = list(institutos())
    if uf:
        itens = [i for i in itens if i.uf.upper() == uf.upper()]
    if busca:
        termo = busca.lower()
        itens = [
            i
            for i in itens
            if termo in i.sigla.lower()
            or termo in i.nome.lower()
            or termo in i.nome_completo.lower()
        ]
    if json_saida:
        typer.echo(
            json.dumps(
                [
                    {
                        "sigla": i.sigla,
                        "nome": i.nome,
                        "nome_completo": i.nome_completo,
                        "uf": i.uf,
                    }
                    for i in itens
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    for i in itens:
        typer.echo(f"{i.sigla:<14} {i.nome:<26} {i.uf}  ({i.nome_completo})")
    typer.secho(f"{len(itens)} institutos.", fg=typer.colors.CYAN, err=True)


@app.command("validar")
def validar_cmd(
    instituto: str | None = typer.Option(None, "--instituto", "-i"),
    nome: str | None = typer.Option(None, "--nome"),
    campus: str | None = typer.Option(None, "--campus", "-c"),
    tipo_estrutura: str = typer.Option("Campus", "--tipo-estrutura"),
    layout: str = typer.Option("horizontal", "--layout", "-l"),
    variacao: str = typer.Option("nome", "--variacao", "-v"),
    esquema: str = typer.Option("colorida", "--esquema", "-e"),
    altura: str = typer.Option("25mm", "--altura", "-a"),
    dpi: int = typer.Option(300, "--dpi"),
    json_saida: bool = typer.Option(False, "--json"),
) -> None:
    """Valida uma assinatura sem gerar arquivos."""
    try:
        espec = _espec(
            instituto=instituto,
            nome=nome,
            campus=campus,
            tipo_estrutura=tipo_estrutura,
            layout=layout,
            variacao=variacao,
            esquema=esquema,
            altura=altura,
            reserva=False,
            fundo="transparente",
            cooperada=False,
            lado_cooperada="direita",
            quebrar_nome=False,
            separador=True,
        )
    except (ValueError, typer.BadParameter) as exc:
        typer.secho(f"erro: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(2) from exc
    problemas = validar(espec, dpi=dpi)
    if json_saida:
        typer.echo(
            json.dumps(
                [
                    {"codigo": p.codigo, "nivel": p.nivel, "mensagem": p.mensagem}
                    for p in problemas
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        if not problemas:
            typer.secho("OK: assinatura em conformidade com o manual.", fg=typer.colors.GREEN)
        _mostrar_problemas(problemas)
        typer.echo(
            f"altura do simbolo: {espec.altura_mm:.2f} mm | x = {espec.x:.3f} mm"
        )
    if any(p.erro for p in problemas):
        raise typer.Exit(2)


@app.command("info")
def info() -> None:
    """Mostra versao, fontes, cores e dados embarcados."""
    typer.secho(f"iflogomaker {__version__}", fg=typer.colors.CYAN, bold=True)
    typer.echo(f"fontes: {diretorio_fontes()}")
    typer.echo(
        f"institutos: {len(institutos())} | tipos de estrutura: {len(tipos_estrutura())}"
    )
    for cor in (VERDE, VERMELHO, PRETO, BRANCO, CINZA50):
        pantone = f" | {cor.pantone}" if cor.pantone else ""
        typer.echo(
            f"  {cor.nome:<12} {cor.hex}  RGB{cor.rgb}  "
            f"CMYK{tuple(round(c * 100) for c in cor.cmyk)}{pantone}"
        )
    typer.echo(
        "formatos: " + ", ".join(FORMATOS)
    )


@app.command("web")
def web(
    porta: int = typer.Option(8501, "--porta", "-p"),
    headless: bool = typer.Option(False, "--headless"),
) -> None:
    """Abre a interface web (Streamlit)."""
    aplicativo = Path(__file__).with_name("app.py")
    comando = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(aplicativo),
        "--server.port",
        str(porta),
    ]
    if headless:
        comando.append("--server.headless=true")
    try:
        subprocess.run(comando, check=True)
    except FileNotFoundError as exc:
        typer.secho(
            "Streamlit nao encontrado. Instale com: pip install streamlit",
            fg=typer.colors.RED,
            err=True,
        )
        raise typer.Exit(2) from exc
    except KeyboardInterrupt:
        raise typer.Exit(0) from None


if __name__ == "__main__":
    app()
