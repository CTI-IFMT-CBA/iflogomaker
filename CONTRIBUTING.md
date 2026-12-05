# Como contribuir

Obrigado pelo interesse! Este projeto implementa uma norma gráfica; mudanças de
geometria precisam de justificativa documental (página e figura do manual).

## Ambiente

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    pip install -e .

## Antes de abrir um PR

    ruff check iflogomaker tests scripts
    pytest

Se alterar o instituto-federal-logomaker.sty, rode também:

    python scripts/sincronizar_latex.py
    pytest tests/test_latex.py

## Regras

- Não altere as métricas oficiais sem citar a fonte no manual.
- Toda nova variação precisa de teste de geometria e de renderização.
- Mantenha os renderizadores "burros": toda decisão de posição fica em
  geometry.py.
- Documente decisões que divergem do manual em docs/geometria.md.
