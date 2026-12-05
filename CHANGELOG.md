# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/).
Versionamento semântico.

## [1.0.0] - 2026-12-05

### Adicionado

- Núcleo geométrico paramétrico (módulo x, gutter 0,20x, raio 0,10x, círculo
  1,10x) com IR independente de renderizador.
- Cinco variações horizontais e três verticais, com alinhamento por linha de
  módulo e régua de estrutura na vertical.
- Esquemas colorida, colorida-escura, mono-positiva, mono-negativa e cinza,
  com HEX/RGB/CMYK/Pantone oficiais.
- Reserva de integridade (1x), caixa branca de proteção e assinatura
  cooperada (3x).
- Renderizadores SVG (contornos ou fonte embutida), PNG/JPG (72–600 dpi),
  PDF (RGB/CMYK) e TikZ/LaTeX.
- CLI (Typer) com geração individual, em lote (CSV/JSON), listagem, validação
  e servidor web.
- Aplicação Streamlit com pré-visualização em três fundos, grade de construção
  e sete downloads.
- Presets dos 38 institutos, tipos de estrutura e campi de exemplo do IFMT.
- Guardrails E100–E124 e avisos W110–W160 com códigos estáveis.
- Pacote LaTeX instituto-federal-logomaker.sty (repositório iflogomaker-latex), compatível com pdfLaTeX,
  XeLaTeX e LuaLaTeX, com documentação e testes l3build.
- 110+ testes (unidade, renderização, CLI, app, LaTeX e paridade raster).
- CI (GitHub Actions) e scripts de geração de exemplos/sincronização.
