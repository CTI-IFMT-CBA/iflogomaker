# Arquitetura

## Princípio central

Existe **um único cálculo de geometria**; os renderizadores são "burros" e só
traduzem uma descrição vetorial comum. Assim, o SVG, o PNG, o PDF e o TikZ não
podem divergir por reimplementação: eles compartilham as mesmas coordenadas.

    Especificacao
         |
         v
    validation.normalizar  (guardrails + reserva automática)
         |
         v
    geometry.construir  -->  Desenho (IR em mm, y para cima)
         |
         +--> renderer_svg    (XML, y para baixo)
         +--> renderer_png    (Pillow, supersampling)
         +--> renderer_pdf    (ReportLab, pontos, CMYK opcional)
         +--> renderer_latex  (TikZ, pontos TeX)
         |
         v
    api.exportar / api.pacote_zip

## A IR (desenho intermediário)

iflogomaker/geometry.py produz um Desenho com:

- largura e altura do canvas (mm);
- elementos, em ordem de pintura:
  - Retangulo(x, y, largura, altura, raio, papel);
  - Circulo(cx, cy, r, papel);
  - Texto(x, y_da_linha_de_base, conteudo, peso, altura_caixa, ancoragem, papel);
  - Linha(x1, y1, x2, y2, espessura, papel);
- caixa_marca e caixa_simbolo;
- margens (esquerda, direita, topo, base);
- x (módulo em mm) e a especificação normalizada.

O campo papel ("quadrado", "circulo", "texto", "regra", "fundo") é resolvido
em cor pelo renderizador, através da paleta do esquema. Nenhuma cor concreta
entra na IR.

Unidades e orientação:

- milímetros, y para cima;
- o canto inferior esquerdo do canvas é (0,0);
- a margem já está embutida: a IR sempre descreve o arquivo final, não a marca
  "solta". Reserva, fundo e cooperada são resolvidos antes de emitir.

## Medição de texto

iflogomaker/fonts.py encapsula a Open Sans:

- fontTools lê o TTF (upem, sCapHeight, ascender, descender, contornos);
- uharfbuzz posiciona os glifos (kerning/ligaduras) e devolve avanços e
  deslocamentos em unidades da fonte; sem HarfBuzz há fallback para hmtx;
- a altura de caixa desejada vira corpo tipográfico por
  corpo = caixa / 0,713867;
- a caixa de tinta (usada no bounding box) é a união dos contornos reais dos
  glifos — por isso acentos e descidas entram corretamente na reserva.

Isso mantém a medição independente de sistema operacional: o mesmo TTF é usado
em todas as plataformas.

## Renderizadores

### SVG (renderer_svg.py)

- viewBox em milímetros; width/height em mm (tamanho físico preservado);
- texto convertido em contornos por padrão (fidelidade, sem dependência de
  fonte); a opção "fonte" mantém <text> e embute os dois TTF em base64;
- y convertido por y_svg = altura - y;
- guias de construção opcionais (malha, linhas de base, caixa da marca,
  limite da reserva) em ciano tracejado — nunca exportadas por padrão.

### PNG/JPG (renderer_png.py)

- pixels por milímetro = dpi/25,4;
- supersampling 4x/2x/1x conforme o tamanho, reduzido com Lanczos, para bordas
  suaves em tamanhos pequenos;
- Pillow com o motor Raqm (HarfBuzz) reproduz o kerning da medição;
- PNG transparente mantém alfa; PNG com fundo e JPG são achatados;
- dpi gravado no arquivo.

### PDF (renderer_pdf.py)

- ReportLab em pontos PostScript (mm × 72/25,4);
- TTF embutido e subsetado; cada cluster de texto é desenhado na posição
  calculada pelo HarfBuzz, preservando o kerning;
- modo CMYK usa os valores oficiais do manual (DeviceCMYK);
- página do tamanho exato do canvas, sem bleed.

### TikZ (renderer_latex.py e instituto-federal-logomaker.sty)

O snippet gerado é autocontido: cores, fonte e coordenadas em milímetros.
Usa 
ode[anchor=base west] para texto alinhado à esquerda e

ode[anchor=base] para texto centralizado — o TeX mede a própria largura, o
que evita depender das métricas do Python para centralizar.

O instituto-federal-logomaker.sty aplica o mesmo algoritmo em PGF/TikZ:

- calcula x a partir da altura pedida (x = altura/4,65);
- mede a altura de caixa da fonte carregada (não assume a métrica do TTF),
  com settoheight em um "H" a 100 pt;
- coleta as linhas em macros indexadas, mede cada uma com hbox e deriva
  baselines, régua e canvas;
- fixa o bounding box com path[use as bounding box] para que o standalone
  tenha exatamente o tamanho do canvas.

Detalhe importante: cada definecolor no preâmbulo do documento gera um espaço
em modo horizontal e alarga o bounding box; as definições terminam com % no
.sty e no snippet. Sem isso, o PDF saía ~6 mm mais largo.

## Paridade entre Python e LaTeX

Os testes de integração (tests/test_latex.py):

1. compilam o snippet TikZ com pdfLaTeX e comparam o tamanho da página com o
   canvas calculado pelo Python (tolerância 0,3 pt);
2. compilam o .sty com pdfLaTeX, XeLaTeX e LuaLaTeX;
3. verificam que a cópia embutida em iflogomaker/data/latex/instituto-federal-logomaker.sty é idêntica
   ao repositório iflogomaker-latex (script scripts/sincronizar_latex.py).

O teste de raster (tests/test_parity.py) mede a área dos 9 quadrados e do
círculo e a posição da margem de 1x na imagem gerada, fechando o ciclo entre
geometria, fonte e rasterizador.

## Validação

validation.verificar devolve uma lista de Problema (código, nível, mensagem).
Nada é lançado durante a verificação; normalizar converte a lista em
ErroValidacao quando há erros. A CLI imprime todos os problemas de uma vez e
sai com código 2. Apenas E110 (redução máxima) é ignorável, e somente via
construir(..., ignorar={"E110"}), usado pelo --forcar.

Campos como rotacao, escala_x/escala_y, contorno, sombra e fonte existem na
especificação **para poderem ser rejeitados explicitamente** — a API não
oferece nenhum caminho legítimo para produzir uma marca distorcida.

## Presets

iflogomaker/data/institutos.json guarda os 38 institutos (sigla, nome curto usado na
marca, denominação legal e UF), os tipos de estrutura e campi de exemplo do
IFMT. presets.resolver aceita sigla, nome ou denominação completa, ignorando
caixa e acentos.

## Testes e qualidade

- pytest: unidade (config, geometria, validação, fontes), renderização (SVG,
  PNG, JPG, PDF), CLI (Typer CliRunner), app (Streamlit AppTest), LaTeX
  (compilação real) e paridade raster.
- ruff com regras E/F/I/UP/B/SIM.
- CI no GitHub Actions: matriz de Python, ruff, pytest e um job com TeX Live.

## Pontos de extensão

- novas variações: adicionar em Variacao e no coletor de linhas de geometry;
- novas métricas: campos em Metricas (tudo é múltiplo de x);
- novo formato: implementar um renderizador que consuma Desenho e registrar em
  api.renderizar;
- novo esquema: adicionar em Esquema e em colors.PALETAS.
