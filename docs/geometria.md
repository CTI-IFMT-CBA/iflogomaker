# Geometria da marca IF — especificação implementada

Este documento registra **como a geometria foi derivada** e **por que** cada
número é o que é. A referência primária é o *Manual de Aplicação da Marca
Instituto Federal* (3. ed., 2015), páginas 5 a 13 e 18. Onde o texto do pedido
original divergiu do desenho do manual, a decisão está explicitada na última
seção.

## 1. Método de medição

O PDF do manual é vetorial (gerado pelo Illustrator). Para conferir as
proporções, cada página foi rasterizada a 300 dpi e analisada por cor:

- quadrados e círculo: componentes conectados nas cores oficiais;
- texto: faixas de tinta escuras, com altura de caixa e linha de base;
- guias: linhas azuis (construção) e verde (separador da estrutura).

Os números abaixo são razões em relação ao módulo x medido no próprio desenho,
não valores absolutos — o manual não fixa uma escala única.

## 2. Sistema de coordenadas

- Unidade interna: **milímetro**.
- Eixo y **para cima** (convenção matemática); cada renderizador converte para
  o seu sistema (SVG/PNG usam y para baixo).
- Origem local: canto inferior esquerdo da **malha de quadrados**.
- x = lado do módulo. A escala é ancorada na **altura total do símbolo**
  (4,65x), que é o parâmetro altura da API/CLI.

## 3. Símbolo

A malha é 3 colunas × 4 linhas. Com gutter g = 0,20x:

    largura da malha  = 3x + 2g = 3,40x
    altura da malha   = 4x + 3g = 4,60x

Células ocupadas (linha, coluna), com (1,1) ocupada pelo círculo:

| Linha | Colunas ocupadas |
| --- | --- |
| 1 | (1,1) círculo, (1,2), (1,3) |
| 2 | (2,1), (2,2) |
| 3 | (3,1), (3,2), (3,3) |
| 4 | (4,1), (4,2) |

Total: 9 quadrados + 1 círculo = 10 elementos visíveis.

- Lado do quadrado: x.
- Raio dos cantos: 0,10x.
- Círculo: diâmetro 1,10x (raio 0,55x), **centro geométrico da célula (1,1)**.
- Consequência: o círculo transborda 0,05x à esquerda e 0,05x acima da malha,
  mas não à direita nem abaixo.

Caixa delimitadora do símbolo:

    largura = 3,40x + 0,05x = 3,45x
    altura  = 4,60x + 0,05x = 4,65x

O manual (p. 5) mostra exatamente esse transbordo: o topo do círculo define o
limite superior do símbolo.

## 4. Tipografia

Família **Open Sans**, pesos **Bold** (marca) e **Regular** (nome, estrutura e
"DE EDUCAÇÃO…"). As fontes TTF v3.0 estão embutidas em iflogomaker/data/fonts/ e são
medidas com HarfBuzz (kerning real), via uharfbuzz.

A altura de caixa (cap height) da Open Sans é 1462/2048 = **0,713867** do corpo.
Para obter uma altura de caixa alvo, o corpo é:

    corpo = altura_de_caixa / 0,713867

Exemplo: caixa de 0,75x com x = 5,376 mm → caixa 4,032 mm → corpo 5,648 mm.

### Alturas de caixa por variação

| Linha | Altura de caixa |
| --- | --- |
| "INSTITUTO FEDERAL" nas versões com nome (horizontal) | 1,00x |
| "INSTITUTO" / "FEDERAL" (vertical) | 1,00x |
| Nome do instituto | 0,75x |
| Estrutura (campus/polo) | 0,75x |
| Versão institucional completa (as duas linhas) | 0,75x |

Medições que sustentam esses valores (300 dpi, x = 45 px):

- página 10, "INSTITUTO FEDERAL" + "Acre": caixa da marca 46 px (1,02x), caixa
  do nome 35 px (0,78x);
- página 11, "INSTITUTO" vertical: 47 px (1,04x); "Acre" 35 px (0,78x);
- página 10, versão completa: as duas linhas com 34 px (0,75x).

## 5. Versões horizontais

- O texto começa em **3,40x + 0,50x = 3,90x** (a partir do canto esquerdo da
  malha).
- A **última linha de texto** tem a linha de base no **fundo da 4ª linha de
  módulos** (y = 0).
- Cada linha anterior sobe **1,20x** (exatamente o passo entre linhas de
  módulos: x + gutter). Isso reproduz o alinhamento do manual, em que cada
  linha de texto ocupa uma linha da malha.

Consequência: quando a caixa é 1,00x, o intervalo entre linhas é 0,20x (o
"20% x" do manual); quando a caixa é 0,75x, o intervalo visual é 0,45x. O
manual usa o mesmo passo de 1,20x nos dois casos — verificado nas páginas 6,
7 e 10.

Baselines por variação (n = número de linhas):

    baseline_i = (n - i) × 1,20x        (i = 1..n)

| Variação | Linhas | Baselines | Caixas |
| --- | --- | --- | --- |
| institucional | 1 | 0 | 1,00x |
| nome | 2 | 1,20x; 0 | 1,00x; 0,75x |
| nome-estrutura | 3 | 2,40x; 1,20x; 0 | 1,00x; 0,75x; 0,75x |
| completa | 2 | 1,20x; 0 | 0,75x; 0,75x |
| completa-nome | 3 | 2,40x; 1,20x; 0 | 0,75x; 0,75x; 0,75x |

## 6. Versões verticais

- Bloco tipográfico centralizado no eixo da malha: **1,70x**.
- O topo da caixa de "INSTITUTO" fica **0,70x abaixo do fundo do símbolo**.
- Linhas consecutivas: passo de **1,20x**.
- Antes do bloco da estrutura há um afastamento de **0,80x** e uma **régua
  verde** fina (0,05x), centralizada no afastamento. A régua é um elemento do
  manual (p. 8 e p. 11): seu comprimento é a largura do texto mais 0,50x de
  cada lado.
- A versão vertical **não existe** com "DE EDUCAÇÃO, CIÊNCIA E TECNOLOGIA"
  (manual, p. 11 e p. 17; a API bloqueia).

Baselines verticais (h_i = caixa da linha i):

    baseline_1 = -(0,70 + h_1)x
    baseline_i = baseline_(i-1) - 1,20x                    (linha normal)
    baseline_i = baseline_(i-1) - (h_(i-1) + 0,80)x         (primeira linha da estrutura)

### 6.1 Bloco da estrutura (vertical)

O tipo da unidade (**Campus**, **Campus Avançado**, **Polo de Inovação**…) é
atômico: nunca é partido entre linhas. Ele ocupa a primeira linha junto com as
primeiras palavras do nome que couberem em **8,0x** (constante
Metricas.largura_max_estrutura). Os separadores " - ", " – " e " — " viram
quebras preferenciais; "|" ou uma nova linha forçam quebra explícita.

Exemplos:

    Campus Cuiabá - Cel. Octayde Jorge da Silva
    -> Campus Cuiabá / Cel. Octayde / Jorge da Silva

    Campus Baixada do Sol
    -> Campus / Baixada do Sol

No pacote LaTeX, as quebras são explícitas com a barra dupla (o tipo continua
na primeira linha).

## 7. Reserva de integridade e assinatura cooperada

- Reserva de integridade: **1,00x** livre em torno da caixa de tinta da marca
  (não apenas do símbolo: descidas e acentos contam).
- Caixa branca de proteção: fundo branco cobrindo todo o canvas; exige a
  reserva de 1x — a API ativa automaticamente e emite aviso.
- Assinatura cooperada: **3,00x** de afastamento no lado escolhido (padrão:
  direita), para composição ao lado de marcas externas ou do bloco MEC.

## 8. Redução máxima

O manual (p. 13) define 1 cm / 30 px para o **símbolo**, não para o texto. A
API verifica a altura total do símbolo (4,65x):

- impressão: erro E110 abaixo de 10 mm (pode ser forçado com --forcar);
- tela: aviso W110 quando a altura em pixels, no dpi pedido, fica abaixo de 30.

## 9. Divergências em relação ao texto do pedido

O pedido original e o desenho do manual divergem em três pontos. A
implementação adota o **manual** como fonte primária (o próprio pedido pede
"rigorosamente a geometria e as normas do manual") e expõe todos os valores
como parâmetros em Metricas, caso seja necessário reproduzir a outra leitura.

| Ponto | Pedido | Manual (medido) | Implementado | Como reverter |
| --- | --- | --- | --- | --- |
| Altura de caixa vertical | 0,70x | 1,00x (p. 8 e 11) | 1,00x | Metricas(altura_caixa_vertical=0.70) |
| Afastamento símbolo–texto vertical | 0,50x | 0,70x (p. 8) | 0,70x | Metricas(gap_vertical=0.50) |
| Intervalo entre linhas | "0,20x" | passo de 1,20x (p. 6/7/10) | passo de 1,20x | alterar Metricas.entrelinha |

Observações:

1. O rótulo "70% x" da página 8 mede a **distância** entre a base do símbolo e
   o topo de "INSTITUTO", não a altura das letras. As letras têm 1,0x, como se
   vê na página 11.
2. O "20% x" do manual é o gutter da malha; com caixas de 1,00x o intervalo
   entre linhas também resulta 0,20x, o que explica o rótulo.

## 10. Parâmetros

Todos os valores ficam em iflogomaker/config.py, na dataclass Metricas:

    lado_modulo=1.0       gutter=0.20          raio=0.10
    diametro_circulo=1.10 gap_horizontal=0.50  gap_vertical=0.70
    gap_estrutura=0.80    espessura_regra=0.05 folga_regra=0.50
    entrelinha=1.20       altura_caixa_regular=0.75
    altura_caixa_marca=1.00  altura_caixa_completa=0.75
    altura_caixa_vertical=1.00  largura_max_nome=6.00
    reserva=1.00          cooperada=3.00
