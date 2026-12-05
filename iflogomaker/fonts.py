"""Tipografia oficial: Open Sans Bold e Open Sans Regular.

O módulo encapsula três responsabilidades:

* localizar os arquivos TTF embutidos no pacote;
* medir o texto (largura, caixa e contorno de tinta) com precisão tipográfica;
* entregar os contornos dos glifos para os renderizadores vetoriais.

O HarfBuzz (pacote uharfbuzz) é usado quando disponível para aplicar kerning
e ligaduras exatamente como o LaTeX/browser fariam. Sem ele, a medição cai
para a soma das larguras do hmtx, sem kerning.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

try:  # pragma: no cover - depende do ambiente
    import uharfbuzz as hb
except Exception:  # pragma: no cover
    hb = None


PESOS = ("regular", "bold")
_ARQUIVOS = {
    "regular": "OpenSans-Regular.ttf",
    "bold": "OpenSans-Bold.ttf",
}


def diretorio_fontes() -> Path:
    """Caminho do diretório de fontes embutido no pacote."""
    return Path(str(resources.files("iflogomaker") / "data" / "fonts"))


def caminho_fonte(peso: str) -> Path:
    """Caminho do TTF de um peso (regular/bold)."""
    if peso not in _ARQUIVOS:
        raise ValueError(f"peso inválido: {peso!r} (use 'regular' ou 'bold')")
    caminho = diretorio_fontes() / _ARQUIVOS[peso]
    if not caminho.exists():  # pragma: no cover - instalação corrompida
        raise FileNotFoundError(
            f"fonte Open Sans não encontrada em {caminho}. "
            "Reinstale o pacote (pip install -e .) ou verifique data/fonts."
        )
    return caminho


@dataclass(frozen=True)
class Glifo:
    """Um glifo posicionado pelo shaper, em unidades da fonte."""

    nome: str
    gid: int
    indice_char: int
    avanca: int
    desloc_x: int = 0
    desloc_y: int = 0


@dataclass(frozen=True)
class CaixaTinta:
    """Caixa de tinta em milímetros, relativa à linha de base e à origem do texto."""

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


class Fonte:
    """Uma face Open Sans com métricas e introspecção de glifos."""

    def __init__(self, caminho: Path) -> None:
        self.caminho = Path(caminho)
        self._tt = TTFont(str(caminho), lazy=True)
        self.unidades_por_em = self._tt["head"].unitsPerEm
        self._cmap = self._tt.getBestCmap()
        self._hmtx = self._tt["hmtx"]
        self._ordem = self._tt.getGlyphOrder()
        self._glifos = self._tt.getGlyphSet()
        os2 = self._tt["OS/2"]
        hhea = self._tt["hhea"]
        self.altura_caixa = os2.sCapHeight / self.unidades_por_em
        self.altura_x = os2.sxHeight / self.unidades_por_em
        self.ascendente = hhea.ascent / self.unidades_por_em
        self.descendente = hhea.descent / self.unidades_por_em
        self._hb = None
        if hb is not None:
            blob = hb.Blob.from_file_path(str(caminho))
            self._hb = hb.Font(hb.Face(blob))

    # -- shaping --------------------------------------------------------
    def _shaping_fallback(self, texto: str) -> list[Glifo]:
        glifos: list[Glifo] = []
        for i, ch in enumerate(texto):
            gid = self._cmap.get(ord(ch))
            if gid is None:
                gid = self._cmap.get(ord("?"), 0)
            nome = self._ordem[gid]
            avanca = self._hmtx[nome][0]
            glifos.append(Glifo(nome=nome, gid=gid, indice_char=i, avanca=avanca))
        return glifos

    def _mapa_bytes(self, texto: str) -> dict[int, int]:
        """Mapeia deslocamento em bytes UTF-8 para índice de caractere."""
        mapa: dict[int, int] = {}
        byte = 0
        for i, ch in enumerate(texto):
            mapa[byte] = i
            byte += len(ch.encode("utf-8"))
        mapa[byte] = len(texto)
        return mapa

    def posicionar(self, texto: str) -> list[Glifo]:
        """Retorna os glifos posicionados (kerning/ligaduras aplicados)."""
        if self._hb is None:
            return self._shaping_fallback(texto)
        buf = hb.Buffer()
        buf.add_str(texto)
        buf.guess_segment_properties()
        hb.shape(
            self._hb,
            buf,
            {"kern": True, "liga": True, "clig": True, "calt": True},
        )
        mapa = self._mapa_bytes(texto)
        glifos: list[Glifo] = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            gid = info.codepoint
            glifos.append(
                Glifo(
                    nome=self._ordem[gid],
                    gid=gid,
                    indice_char=mapa.get(info.cluster, 0),
                    avanca=pos.x_advance,
                    desloc_x=pos.x_offset,
                    desloc_y=pos.y_offset,
                )
            )
        return glifos

    # -- medição --------------------------------------------------------
    def largura_em(self, texto: str) -> float:
        """Largura de avanço do texto, em ems."""
        return sum(g.avanca for g in self.posicionar(texto)) / self.unidades_por_em

    def tinta_em(self, texto: str) -> tuple[float, float, float, float]:
        """Caixa de tinta em ems (x0, y0, x1, y1)."""
        avanco = 0
        x0 = y0 = float("inf")
        x1 = y1 = float("-inf")
        for g in self.posicionar(texto):
            pen = BoundsPen(self._glifos)
            self._glifos[g.nome].draw(pen)
            if pen.bounds is not None:
                gx0, gy0, gx1, gy1 = pen.bounds
                gx0 += avanco + g.desloc_x
                gx1 += avanco + g.desloc_x
                gy0 += g.desloc_y
                gy1 += g.desloc_y
                x0 = min(x0, gx0)
                y0 = min(y0, gy0)
                x1 = max(x1, gx1)
                y1 = max(y1, gy1)
            avanco += g.avanca
        if x0 == float("inf"):
            return (0.0, 0.0, 0.0, 0.0)
        escala = self.unidades_por_em
        return (x0 / escala, y0 / escala, x1 / escala, y1 / escala)

    def caminho_glifo(self, nome: str) -> str:
        """Contorno SVG do glifo em unidades da fonte (y para cima)."""
        pen = SVGPathPen(self._glifos, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
        self._glifos[nome].draw(pen)
        return pen.getCommands()


class Medidor:
    """Mede texto e converte alturas de caixa em corpos tipográficos."""

    def __init__(self) -> None:
        self.fontes = {peso: Fonte(caminho_fonte(peso)) for peso in PESOS}

    def fonte(self, peso: str) -> Fonte:
        if peso not in self.fontes:
            raise ValueError(f"peso inválido: {peso!r}")
        return self.fontes[peso]

    def corpo_para_caixa(self, altura_caixa: float, peso: str = "regular") -> float:
        """Corpo tipográfico (em) necessário para obter a altura de caixa dada."""
        return altura_caixa / self.fonte(peso).altura_caixa

    def largura(self, texto: str, peso: str, altura_caixa: float) -> float:
        """Largura de avanço, na mesma unidade de altura_caixa."""
        if not texto:
            return 0.0
        return self.fonte(peso).largura_em(texto) * self.corpo_para_caixa(
            altura_caixa, peso
        )

    def tinta(self, texto: str, peso: str, altura_caixa: float) -> CaixaTinta:
        """Caixa de tinta, na mesma unidade de altura_caixa."""
        if not texto:
            return CaixaTinta(0.0, 0.0, 0.0, 0.0)
        corpo = self.corpo_para_caixa(altura_caixa, peso)
        x0, y0, x1, y1 = self.fonte(peso).tinta_em(texto)
        return CaixaTinta(x0 * corpo, y0 * corpo, x1 * corpo, y1 * corpo)


@lru_cache(maxsize=1)
def medidor_padrao() -> Medidor:
    """Medidor compartilhado (as fontes são carregadas uma única vez)."""
    return Medidor()


def fontes_disponiveis() -> dict[str, str]:
    """Nomes dos arquivos de fonte embutidos e seus caminhos."""
    return {
        peso: str(caminho_fonte(peso)) for peso in PESOS
    }
