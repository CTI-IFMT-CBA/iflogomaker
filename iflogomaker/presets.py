"""Presets dos 38 Institutos Federais e estruturas de aplicação.

Os dados ficam em data/institutos.json para permitir edição sem tocar no
código. O campo 'nome' é o complemento que aparece na linha 2 da marca
(por exemplo, "Acre"), exatamente como no manual; 'nome_completo' é a
denominação legal.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from typing import Any


@dataclass(frozen=True)
class Instituto:
    sigla: str
    nome: str
    nome_completo: str
    uf: str

    def __str__(self) -> str:  # pragma: no cover - conveniência
        return f"{self.sigla} - {self.nome_completo}"


def _sem_acento(texto: str) -> str:
    normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in normalizado if not unicodedata.combining(c)).lower()


@lru_cache(maxsize=1)
def _dados() -> dict[str, Any]:
    caminho = resources.files("iflogomaker") / "data" / "institutos.json"
    with caminho.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


@lru_cache(maxsize=1)
def institutos() -> tuple[Instituto, ...]:
    """Os 38 institutos da Rede Federal, em ordem de sigla."""
    return tuple(
        Instituto(
            sigla=item["sigla"],
            nome=item["nome"],
            nome_completo=item["nome_completo"],
            uf=item["uf"],
        )
        for item in _dados()["institutos"]
    )


@lru_cache(maxsize=1)
def _indice() -> dict[str, Instituto]:
    indice: dict[str, Instituto] = {}
    for instituto in institutos():
        for chave in (instituto.sigla, instituto.nome, instituto.nome_completo):
            indice[_sem_acento(chave)] = instituto
    return indice


def por_sigla(sigla: str) -> Instituto | None:
    """Busca exata pela sigla (ignora caixa e acentos)."""
    return _indice().get(_sem_acento(sigla.strip()))


def resolver(termo: str) -> Instituto | None:
    """Resolve sigla, nome curto ou denominação completa."""
    if not termo:
        return None
    chave = _sem_acento(" ".join(termo.split()))
    if chave in _indice():
        return _indice()[chave]
    # aceita "IFMT - Instituto Federal..." e variações com hífen
    for separador in (" - ", " – ", " — ", ":", ","):
        if separador in chave:
            candidato = _indice().get(chave.split(separador)[0].strip())
            if candidato:
                return candidato
    return None


def buscar(texto: str) -> list[Instituto]:
    """Busca parcial por sigla, nome ou UF."""
    chave = _sem_acento(texto)
    if not chave:
        return list(institutos())
    if len(chave) == 2 and chave.upper() in {i.uf for i in institutos()}:
        return [i for i in institutos() if i.uf.upper() == chave.upper()]
    resultado = [
        i
        for i in institutos()
        if chave in _sem_acento(i.sigla)
        or chave in _sem_acento(i.nome)
        or chave in _sem_acento(i.nome_completo)
    ]
    return resultado


def siglas() -> tuple[str, ...]:
    return tuple(i.sigla for i in institutos())


def tipos_estrutura() -> tuple[str, ...]:
    return tuple(_dados()["tipos_estrutura"])


def campi(sigla: str) -> tuple[str, ...]:
    """Lista de campi de exemplo para a sigla informada (pode estar vazia)."""
    instituto = por_sigla(sigla)
    chave = instituto.sigla if instituto else sigla
    return tuple(_dados().get("campi", {}).get(chave, ()))


def nome_para_marca(termo: str) -> str:
    """Converte sigla/nome completo no complemento usado na marca."""
    instituto = resolver(termo)
    if instituto is not None:
        return instituto.nome
    return " ".join(termo.split())
