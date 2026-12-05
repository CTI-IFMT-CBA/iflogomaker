# iflogomaker

[![CI](https://github.com/CTI-IFMT-CBA/iflogomaker/actions/workflows/ci.yml/badge.svg)](https://github.com/CTI-IFMT-CBA/iflogomaker/actions/workflows/ci.yml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Autor:** Robert de Amorim Pontes ([@geosmina](https://github.com/geosmina)) — robert.pontes@ifmt.edu.br — [ORCID 0009-0005-6606-7755](https://orcid.org/0009-0005-6606-7755)

**Gerador paramétrico da marca Instituto Federal** — um único núcleo geométrico
em Python, com saídas em **SVG, PNG, PDF, TikZ/LaTeX** e interface web.

O desenho segue o *Manual de Aplicação da Marca Instituto Federal*, 3. ed.
(2015), instituído pela Portaria Setec/MEC nº 31/2015: malha de módulos de
lado **x**, gutter de **0,20x**, raio de **0,10x**, círculo de **1,10x**,
reserva de integridade de **1x**, assinatura cooperada de **3x** e tipografia
**Open Sans** (Bold/Regular).

![Galeria de assinaturas](docs/imagens/galeria.png)

> **Aviso:** este é um projeto independente, não oficial. A marca Instituto
> Federal é um símbolo institucional da Rede Federal/MEC; o uso deve respeitar
> o manual e a legislação aplicável. Os arquivos de fonte Open Sans são
> distribuídos sob a SIL Open Font License (ver iflogomaker/data/fonts/OFL.txt).

---

## Sumário

- [Recursos](#recursos)
- [Instalação](#instalação)
- [Linha de comando](#linha-de-comando)
- [Lotes (CSV/JSON)](#lotes-csvjson)
- [API Python](#api-python)
- [Interface web](#interface-web)
- [LaTeX](#latex)
- [Geometria implementada](#geometria-implementada)
- [Regras e validação](#regras-e-validação)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Testes](#testes)
- [Como citar](#como-citar)
- [Uso de IA generativa](#uso-de-ia-generativa)
- [Sobre o projeto](#sobre-o-projeto)
- [Licença e créditos](#licença-e-créditos)

---

## Recursos

- **Núcleo único** (iflogomaker/geometry.py): calcula o símbolo, a tipografia e as
  áreas de proteção em milímetros; todos os renderizadores consomem a mesma
  descrição vetorial, então SVG, PNG, PDF e TikZ são geometricamente idênticos.
- **Cinco variações horizontais e três verticais** oficiais, com as regras de
  alinhamento por linha de módulo do manual.
- **Cinco esquemas cromáticos** (colorida, colorida sobre fundo escuro,
  monocromática positiva/negativa e escala de cinza) com HEX/RGB/CMYK/Pantone.
- **Reserva de integridade (1x)**, caixa branca de proteção e assinatura
  cooperada (3x).
- **Validação** dos usos incorretos: redução máxima, versão vertical com
  "DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA", distorção, rotação, contorno, sombra e
  troca de fonte.
- **38 institutos** embarcados, com nomes legais e campi de exemplo do IFMT.
- **Pacote LaTeX** em repositório separado: [iflogomaker-latex](https://github.com/CTI-IFMT-CBA/iflogomaker-latex).
- **CLI** (Typer), **Streamlit** e **API** programática.

### Formatos de saída

| Formato | Conteúdo |
| --- | --- |
| SVG | vetorial puro; texto em contornos (padrão) ou TTF embutido |
| PDF | vetorial, tamanho físico exato, opção CMYK |
| PNG | 72/150/300/600 dpi, transparente ou com fundo |
| JPG | compressão configurável, fundo composto em branco |
| TEX | trecho TikZ pronto para colar (--tex-completo gera documento autocontido) |
| ZIP | pacote LaTeX (instituto-federal-logomaker.sty + exemplo + licença) |

---

## Instalação

Requer Python 3.10+.

    git clone https://github.com/CTI-IFMT-CBA/iflogomaker.git
    cd iflogomaker
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    pip install -e .

As fontes Open Sans já vêm embutidas em iflogomaker/data/fonts/ — não é preciso
instalar a fonte no sistema para gerar os arquivos.

---

## Linha de comando

    iflogomaker gerar \
      --instituto IFMT \
      --campus "Cuiabá - Cel. Octayde Jorge da Silva" \
      --variacao nome-estrutura \
      --esquema colorida \
      --altura 25mm \
      --margem-seguranca \
      --formato svg,png,pdf,tex,zip \
      --saida saida/

Saída:

    x = 5.376 mm | simbolo = 18.8 x 25.0 mm | arquivo = 146.6 x 37.1 mm
      -> saida/horizontal-nome-estrutura-ifmt-mato-grosso-campus-cuiaba-cel-octayde-jorge-da-silva.svg
      -> ...

### Comandos

| Comando | Descrição |
| --- | --- |
| iflogomaker gerar | gera uma assinatura |
| iflogomaker lote ARQUIVO | gera várias assinaturas a partir de CSV/JSON |
| iflogomaker listar | lista os 38 institutos, campi ou tipos de estrutura |
| iflogomaker validar | valida uma configuração sem gerar arquivos |
| iflogomaker info | versão, fontes, cores e formatos |
| iflogomaker web | abre a interface Streamlit |

### Opções principais de gerar

| Opção | Valores | Padrão |
| --- | --- | --- |
| --instituto / -i | sigla, nome curto ou denominação completa | — |
| --nome | nome exibido na linha 2 | derivado do instituto |
| --campus / -c | nome da estrutura | — |
| --tipo-estrutura | Campus, Campus Avançado, Polo de Inovação… | Campus |
| --layout / -l | horizontal, vertical | horizontal |
| --variacao / -v | institucional, nome, nome-estrutura, completa, completa-nome | nome |
| --esquema / -e | colorida, colorida-escura, mono-positiva, mono-negativa, cinza | colorida |
| --altura / -a | altura total do símbolo (25mm, 2.5cm, 1in, 120px) | 25mm |
| --margem-seguranca | ativa a reserva de 1x | desativada |
| --fundo | transparente, branco, escuro | transparente |
| --formato / -f | svg,png,png-transparente,png-branco,jpg,pdf,tex,zip | svg |
| --dpi | 72/150/300/600 | 300 |
| --cmyk | PDF em CMYK | RGB |
| --tex-completo | .tex como documento completo | trecho TikZ |
| --cooperada | reserva de 3x | desativada |
| --quebrar-nome | quebra automática do nome (vertical) | desativada |
| --forcar | permite gerar abaixo de 10 mm (com aviso) | bloqueado |

Exemplos:

    # Marca pura, monocromática negativa sobre fundo escuro
    iflogomaker gerar -i IFSP -v institucional -e mono-negativa --fundo escuro -f png

    # Versão vertical com campus, nome quebrado em duas linhas
    iflogomaker gerar -i IFMT -c "Cuiabá - Cel. Octayde Jorge da Silva" \
      -l vertical -v nome-estrutura --quebrar-nome -f svg

    # Lista de campi de exemplo e tipos de estrutura
    iflogomaker listar --campi IFMT
    iflogomaker listar --tipos

    # Validação (sai com código 2 se violar o manual)
    iflogomaker validar -i IFMT -l vertical -v completa

---

## Lotes (CSV/JSON)

    instituto,campus,layout,variacao,altura,esquema,reserva
    IFMT,Cuiabá - Cel. Octayde Jorge da Silva,horizontal,nome-estrutura,25mm,colorida,true
    IFSP,,horizontal,institucional,20mm,mono-positiva,false

    iflogomaker lote exemplos/lote.csv --saida saida/ --formato svg,png --dpi 300

O JSON aceita uma lista de objetos ou {"itens": [...]}. Colunas vazias usam
os padrões. Erros de um item não interrompem os demais; ao final o comando
retorna código 2 se algum item falhou.

---

## API Python

    from iflogomaker.config import Especificacao
    from iflogomaker.geometry import construir
    from iflogomaker.api import exportar_varios

    spec = Especificacao(
        instituto="Mato Grosso",
        sigla="IFMT",
        estrutura="Cuiabá - Cel. Octayde Jorge da Silva",
        layout="horizontal",
        variacao="nome-estrutura",
        esquema="colorida",
        altura=25.0,          # altura total do símbolo, em mm
        reserva=True,
    )
    desenho = construir(spec)          # valida e calcula a geometria
    arquivos = exportar_varios(
        desenho, ["svg", "pdf", "png"], "saida/", dpi=300
    )
    print(desenho.largura, desenho.altura, desenho.x)

A função iflogomaker.api.preparar devolve também a lista de avisos do manual;
iflogomaker.api.renderizar devolve bytes para qualquer formato.

---

## Interface web

    streamlit run iflogomaker/app.py
    # ou
    iflogomaker web

A interface tem pré-visualização em tempo real sobre fundo claro, escuro ou
xadrez, grade de construção opcional, seletores de instituto/campus/estrutura,
esquema cromático, reserva de integridade e downloads diretos (SVG, PDF, PNG
transparente, PNG com fundo branco, JPG, código TikZ e pacote ZIP).

![Interface web do iflogomaker](docs/imagens/app.png)

### Streamlit Community Cloud

Para publicar a interface:

- Repositório: CTI-IFMT-CBA/iflogomaker
- Branch: main
- **Main file path: streamlit_app.py** (ou iflogomaker/app.py)
- Requirements: requirements.txt
- Python: 3.10 ou superior (recomendado 3.12)

Não use iflogomaker/__init__.py como arquivo principal: ele é o inicializador
do pacote e usa imports relativos. Também não é necessário criar um
__init__.py na raiz do repositorio.

---

## LaTeX

O pacote instituto-federal-logomaker.sty vive em um repositório separado,
[**iflogomaker-latex**](https://github.com/CTI-IFMT-CBA/iflogomaker-latex) (licença LPPL 1.3c).

    \documentclass{article}
    \usepackage{instituto-federal-logomaker}
    \begin{document}
    \iflogomaker[layout=horizontal, variacao=nome, instituto={Mato Grosso}]{25mm}

    \iflogomaker[layout=vertical, variacao=nome-estrutura,
            instituto={Mato Grosso},
            campus={Cuiabá \\ Cel. Octayde \\ Jorge da Silva}]{20mm}
    \end{document}

Compila com **pdfLaTeX**, **XeLaTeX** e **LuaLaTeX**. O argumento é a altura
total do símbolo. Na vertical, o tipo da unidade ocupa a primeira linha e a
sequência de duas barras invertidas controla as quebras seguintes.

A fonte **Open Sans é obrigatória**: em pdfLaTeX o pacote carrega
\textsf{opensans} e interrompe com erro se ele faltar; em XeLaTeX/LuaLaTeX
procura a família no sistema (ou os arquivos TTF) e também falha
explicitamente sem ela. Consulte o README do repositório LaTeX para a tabela
completa de chaves.

---

## Geometria implementada

Todas as medidas são múltiplos do módulo x; a escala é fixada pela altura do
símbolo (4,65x, incluindo o transbordo do círculo).

| Elemento | Valor | Referência |
| --- | --- | --- |
| Lado do módulo | x | manual p. 5 |
| Gutter (horizontal e vertical) | 0,20x | manual p. 5 |
| Raio dos cantos | 0,10x | manual p. 5 |
| Círculo | 1,10x de diâmetro, centro da célula (1,1) | manual p. 5 |
| Malha | 3 colunas × 4 linhas = 3,40x × 4,60x | manual p. 5 |
| Caixa do símbolo | 3,45x × 4,65x | derivado |
| Afastamento símbolo–texto (horizontal) | 0,50x | manual p. 6 |
| Afastamento símbolo–texto (vertical) | 0,70x | manual p. 8 (medido) |
| Entrelinha | 1,20x (uma linha de módulos) | manual p. 6 |
| Altura de caixa regular | 0,75x | manual p. 6 |
| Altura de caixa da marca (versões com nome) | 1,00x | manual p. 6 |
| Altura de caixa vertical | 1,00x | manual p. 8/11 |
| Reserva de integridade | 1,00x | manual p. 12 |
| Assinatura cooperada | 3,00x | manual p. 18 |
| Redução máxima | 10 mm (impressão) / 30 px (tela) | manual p. 13 |

A derivação completa, incluindo as medições feitas no PDF do manual e as
decisões onde o texto do pedido e o desenho do manual divergem, está em
[**docs/geometria.md**](docs/geometria.md). A arquitetura interna está em
[**docs/arquitetura.md**](docs/arquitetura.md).

---

## Regras e validação

O comando iflogomaker validar (e a API) aplica os usos incorretos do manual:

| Código | Regra |
| --- | --- |
| E100 | versão vertical com "DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA" |
| E101/E102 | campos obrigatórios ausentes na variação |
| E110 | símbolo menor que 10 mm (impressão) |
| E120 | rotação |
| E121 | distorção não proporcional |
| E122 | contorno (*outline*) |
| E123 | sombra/efeitos |
| E124 | fonte diferente de Open Sans |
| W110 | símbolo menor que 30 px em tela |
| W130 | caixa branca sem reserva (reserva ativada automaticamente) |
| W140–W142 | combinações de contraste inadequadas |
| W150 | cooperada com reserva redundante |

Erros impedem a geração (código de saída 2); avisos são impressos e a geração
continua. Apenas a redução máxima (E110) pode ser forçada com --forcar.

---

## Estrutura do projeto

    iflogomaker/
      config.py          # enums, métricas e especificação
      colors.py          # paleta oficial (HEX/RGB/CMYK/Pantone)
      fonts.py           # Open Sans embutida, shaping e medição
      geometry.py        # núcleo geométrico e descrição vetorial (IR)
      validation.py      # guardrails do manual
      presets.py         # 38 institutos e estruturas
      renderer_svg.py    # SVG (contornos ou fonte embutida)
      renderer_png.py    # PNG/JPG (Pillow, supersampling)
      renderer_pdf.py    # PDF vetorial (ReportLab, CMYK opcional)
      renderer_latex.py  # código TikZ/LaTeX
      api.py             # validação + exportação
      cli.py             # Typer
      app.py             # Streamlit
      data/              # fontes, institutos.json e instituto-federal-logomaker.sty
    tests/               # 110+ testes (unidade, renderização, CLI, app, LaTeX)
    docs/                # geometria, arquitetura e imagens
    scripts/             # geração de exemplos e sincronização do .sty
    examples/            # CSV, JSON e snippets

---

## Testes

    pip install -r requirements-dev.txt
    pytest                      # sem LaTeX: os testes de compilação são pulados
    ruff check iflogomaker tests scripts

Com TeX Live instalado (pdflatex, xelatex, lualatex e pdfinfo), os testes de
compilação verificam que o snippet TikZ e o instituto-federal-logomaker.sty geram páginas do
tamanho exato calculado pelo núcleo Python.

---

## Como citar

Se este projeto foi útil, cite a release correspondente:

    @software{iflogomaker,
      author  = {Pontes, Robert de Amorim},
      title   = {iflogomaker: gerador paramétrico da marca Instituto Federal},
      year    = {2026},
      version = {1.0.0},
      url     = {https://github.com/CTI-IFMT-CBA/iflogomaker},
      doi     = {10.5281/zenodo.24867270}
    }

DOI: [10.5281/zenodo.24867270](https://doi.org/10.5281/zenodo.24867270)

## Uso de IA generativa

Foi usada IA generativa (DeepSeek) para escrever e rodar testes, melhorar o
código e alinhá-lo aos padrões do Manual de Aplicação da Marca. Toda mudança
é revisada e testada pelos mantenedores, que respondem pelas releases
publicadas.

## Sobre o projeto

Projeto de hobby, feito de forma independente, sem vínculo com o MEC, a Setec,
os Institutos Federais ou qualquer órgão público, e sem intenção comercial. A
marca Instituto Federal é um símbolo institucional do Governo Federal; este
projeto não concede direitos sobre ela.

---

## Licença e créditos

- Autor e mantenedor: **Robert de Amorim Pontes** ([@geosmina](https://github.com/geosmina)) — robert.pontes@ifmt.edu.br — [ORCID 0009-0005-6606-7755](https://orcid.org/0009-0005-6606-7755).
- Código: **MIT** (ver [LICENSE](LICENSE)).
- Pacote LaTeX: **LPPL 1.3c** (repositório separado).
- Open Sans: **SIL OFL 1.1** (ver iflogomaker/data/fonts/OFL.txt).
- Manual de referência: *Manual de Aplicação da Marca Instituto Federal*,
  3. ed., 2015, MEC/Setec.
- Projeto inspirado pelo trabalho dos programadores visuais da Rede Federal
  (ficha técnica do manual).

Este projeto não é afiliado ao MEC nem à Rede Federal. "Instituto Federal" e a
marca correspondente são símbolos institucionais do Governo Federal; o uso
deste gerador não concede qualquer direito sobre a marca.
