#!/usr/bin/env bash
# Exemplos de uso da CLI. Rode a partir da raiz do repositório.
set -euo pipefail

SAIDA="saida/exemplos"
mkdir -p "$SAIDA"

# 1. Assinatura horizontal padrão (marca + nome), com reserva de 1x
iflogomaker gerar -i IFMT -v nome --margem-seguranca \
  -f svg,png,pdf -o "$SAIDA"

# 2. Marca + campus, três linhas horizontais
iflogomaker gerar -i IFMT -c "Cuiabá - Cel. Octayde Jorge da Silva" \
  -v nome-estrutura --margem-seguranca -f svg,pdf -o "$SAIDA"

# 3. Versão vertical com campus (a régua separadora entra automaticamente)
iflogomaker gerar -i IFG -c "Goiânia" -l vertical -v nome-estrutura \
  --quebrar-nome --margem-seguranca -f svg,png -o "$SAIDA"

# 4. Monocromática negativa sobre fundo escuro
iflogomaker gerar -i IFRN -e mono-negativa --fundo escuro \
  --margem-seguranca -f png,pdf -o "$SAIDA"

# 5. Snippet TikZ e pacote LaTeX
iflogomaker gerar -i IFSP -v completa-nome -f tex,zip -o "$SAIDA"

# 6. Lote a partir de CSV
iflogomaker lote examples/lote.csv -o "$SAIDA/lote" -f svg,png --dpi 150

# 7. Validação (retorna 2 quando há erro)
iflogomaker validar -i IFMT -l vertical -v completa || true
