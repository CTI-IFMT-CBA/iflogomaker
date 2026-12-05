from __future__ import annotations

import csv

from typer.testing import CliRunner

from iflogomaker.cli import app

runner = CliRunner()


def test_listar_38():
    resultado = runner.invoke(app, ["listar"])
    assert resultado.exit_code == 0
    assert resultado.stdout.count("Instituto Federal") >= 38


def test_listar_json():
    resultado = runner.invoke(app, ["listar", "--json"])
    assert resultado.exit_code == 0
    assert resultado.stdout.strip().startswith("[")


def test_listar_campi():
    resultado = runner.invoke(app, ["listar", "--campi", "IFMT"])
    assert resultado.exit_code == 0
    assert "Cuiabá" in resultado.stdout


def test_gerar_svg_png(tmp_path):
    resultado = runner.invoke(
        app,
        [
            "gerar",
            "-i",
            "IFMT",
            "-c",
            "Cuiabá",
            "-v",
            "nome-estrutura",
            "-f",
            "svg,png",
            "-o",
            str(tmp_path),
            "--margem-seguranca",
        ],
    )
    assert resultado.exit_code == 0, resultado.output
    arquivos = list(tmp_path.iterdir())
    assert {a.suffix for a in arquivos} == {".svg", ".png"}


def test_gerar_vertical_completa_bloqueada(tmp_path):
    resultado = runner.invoke(
        app,
        ["gerar", "-i", "IFMT", "-l", "vertical", "-v", "completa", "-o", str(tmp_path)],
    )
    assert resultado.exit_code == 2
    assert "E100" in resultado.output


def test_gerar_tamanho_minimo_bloqueado(tmp_path):
    resultado = runner.invoke(
        app, ["gerar", "-i", "IFMT", "-a", "5mm", "-o", str(tmp_path)]
    )
    assert resultado.exit_code == 2
    assert "E110" in resultado.output


def test_gerar_tamanho_minimo_forcado(tmp_path):
    resultado = runner.invoke(
        app, ["gerar", "-i", "IFMT", "-a", "5mm", "-o", str(tmp_path), "--forcar"]
    )
    assert resultado.exit_code == 0
    assert list(tmp_path.glob("*.svg"))


def test_validar_ok():
    resultado = runner.invoke(app, ["validar", "-i", "IFMT"])
    assert resultado.exit_code == 0
    assert "OK" in resultado.output


def test_lote_csv(tmp_path):
    entrada = tmp_path / "lote.csv"
    with entrada.open("w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["instituto", "campus", "layout", "variacao", "altura"])
        escritor.writerow(["IFMT", "Cuiabá", "horizontal", "nome", "25mm"])
        escritor.writerow(["IFSP", "", "horizontal", "institucional", "20mm"])
    saida = tmp_path / "saida"
    resultado = runner.invoke(
        app, ["lote", str(entrada), "-o", str(saida), "-f", "svg"]
    )
    assert resultado.exit_code == 0, resultado.output
    assert len(list(saida.glob("*.svg"))) == 2


def test_lote_json(tmp_path):
    entrada = tmp_path / "lote.json"
    entrada.write_text(
        '[{"instituto": "IFMT", "variacao": "nome", "altura": "25mm"}]',
        encoding="utf-8",
    )
    saida = tmp_path / "saida"
    resultado = runner.invoke(app, ["lote", str(entrada), "-o", str(saida)])
    assert resultado.exit_code == 0, resultado.output
    assert len(list(saida.glob("*.svg"))) == 1


def test_arquivo_inexistente(tmp_path):
    resultado = runner.invoke(app, ["lote", str(tmp_path / "nao.csv")])
    assert resultado.exit_code == 2
