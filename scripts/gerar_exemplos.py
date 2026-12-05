#!/usr/bin/env python3
"""Gera a galeria de exemplos usada na documentação e nos READMEs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from iflogomaker.api import preparar, renderizar  # noqa: E402
from iflogomaker.config import Especificacao  # noqa: E402
from iflogomaker.fonts import caminho_fonte  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]

EXEMPLOS = [
    (
        "horizontal-institucional",
        "Horizontal - institucional",
        dict(layout="horizontal", variacao="institucional"),
    ),
    (
        "horizontal-nome",
        "Horizontal - marca + nome",
        dict(layout="horizontal", variacao="nome", instituto="Mato Grosso"),
    ),
    (
        "horizontal-nome-estrutura",
        "Horizontal - marca + nome + campus",
        dict(
            layout="horizontal",
            variacao="nome-estrutura",
            instituto="Mato Grosso",
            estrutura="Cuiabá - Cel. Octayde Jorge da Silva",
        ),
    ),
    (
        "horizontal-completa",
        "Institucional completa",
        dict(layout="horizontal", variacao="completa"),
    ),
    (
        "horizontal-completa-nome",
        "Completa + nome",
        dict(layout="horizontal", variacao="completa-nome", instituto="Mato Grosso"),
    ),
    (
        "vertical-institucional",
        "Vertical - institucional",
        dict(layout="vertical", variacao="institucional"),
    ),
    (
        "vertical-nome",
        "Vertical - marca + nome",
        dict(layout="vertical", variacao="nome", instituto="Mato Grosso"),
    ),
    (
        "vertical-nome-estrutura",
        "Vertical - marca + nome + campus",
        dict(
            layout="vertical",
            variacao="nome-estrutura",
            instituto="Mato Grosso",
            estrutura="Cuiabá - Cel. Octayde Jorge da Silva",
        ),
    ),
    (
        "esquema-escuro",
        "Colorida sobre fundo escuro",
        dict(
            layout="horizontal",
            variacao="nome",
            instituto="Mato Grosso",
            esquema="colorida-escura",
            fundo="escuro",
        ),
    ),
    (
        "esquema-mono",
        "Monocromática positiva",
        dict(
            layout="horizontal",
            variacao="nome",
            instituto="Mato Grosso",
            esquema="mono-positiva",
        ),
    ),
    (
        "esquema-negativa",
        "Monocromática negativa",
        dict(
            layout="horizontal",
            variacao="nome",
            instituto="Mato Grosso",
            esquema="mono-negativa",
            fundo="escuro",
        ),
    ),
    (
        "esquema-cinza",
        "Escala de cinza",
        dict(
            layout="horizontal",
            variacao="nome",
            instituto="Mato Grosso",
            esquema="cinza",
        ),
    ),
]


def _spec(base: dict) -> Especificacao:
    dados = dict(altura=30.0, reserva=True)
    dados.update(base)
    return Especificacao(**dados)


def contact_sheet(caminhos: list[tuple[str, Path]], destino: Path) -> None:
    colunas = 3
    largura_celula, altura_celula = 1100, 330
    linhas = (len(caminhos) + colunas - 1) // colunas
    folha = Image.new("RGB", (colunas * largura_celula, linhas * altura_celula), "white")
    desenho = ImageDraw.Draw(folha)
    fonte = ImageFont.truetype(str(caminho_fonte("regular")), 22)
    fonte_negrito = ImageFont.truetype(str(caminho_fonte("bold")), 24)
    for indice, (legenda, caminho) in enumerate(caminhos):
        linha, coluna = divmod(indice, colunas)
        x0 = coluna * largura_celula
        y0 = linha * altura_celula
        imagem = Image.open(caminho).convert("RGBA")
        escala = min(
            (largura_celula - 80) / imagem.width,
            (altura_celula - 90) / imagem.height,
        )
        nova = imagem.resize(
            (max(1, int(imagem.width * escala)), max(1, int(imagem.height * escala))),
            Image.LANCZOS,
        )
        fundo = Image.new("RGBA", nova.size, (255, 255, 255, 255))
        fundo.alpha_composite(nova)
        px = x0 + (largura_celula - nova.width) // 2
        py = y0 + 18 + (altura_celula - 90 - nova.height) // 2
        folha.paste(fundo.convert("RGB"), (px, py))
        desenho.rectangle([x0 + 8, y0 + 8, x0 + largura_celula - 8, y0 + altura_celula - 8], outline="#e5e5e5")
        desenho.text(
            (x0 + 28, y0 + altura_celula - 58),
            legenda,
            font=fonte_negrito,
            fill="#111111",
        )
        desenho.text(
            (x0 + 28, y0 + altura_celula - 30),
            "iflogomaker - Manual de Aplicação da Marca IF (2015)",
            font=fonte,
            fill="#777777",
        )
    folha.save(destino, optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=str(RAIZ / "docs" / "imagens"))
    parser.add_argument("--dpi", type=int, default=220)
    args = parser.parse_args()
    destino = Path(args.dir)
    destino.mkdir(parents=True, exist_ok=True)
    itens: list[tuple[str, Path]] = []
    for nome, legenda, base in EXEMPLOS:
        espec = _spec(base)
        desenho, _ = preparar(espec, dpi=args.dpi)
        caminho = destino / f"{nome}.png"
        caminho.write_bytes(renderizar(desenho, "png", dpi=args.dpi))
        print(f"gerado {caminho}")
        itens.append((legenda, caminho))
    contact_sheet(itens, destino / "galeria.png")
    print(f"gerado {destino / 'galeria.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
