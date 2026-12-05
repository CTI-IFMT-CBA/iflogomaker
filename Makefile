.PHONY: install dev test lint exemplos latex sincronizar build clean

install:
	pip install -r requirements.txt
	pip install -e .

dev:
	pip install -r requirements-dev.txt
	pip install -e .

test:
	pytest

lint:
	ruff check iflogomaker tests scripts

exemplos:
	python scripts/gerar_exemplos.py

latex:
	$(MAKE) -C iflogomaker-latex doc

sincronizar:
	python scripts/sincronizar_latex.py

build:
	python -m build

clean:
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache saida
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
