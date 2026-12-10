# Dicionário de dados

Os CSVs usam vírgula como separador, ponto decimal, UTF-8 e cabeçalho. Não há valores ausentes. Os valores são sintéticos; nenhum campo identifica uma pessoa. A data de um evento é o instante da previsão.

## `previsoes.csv`

| Coluna | Tipo e domínio | Significado e disponibilidade |
| --- | --- | --- |
| `id` | texto único, formato `m-00000000` | Chave técnica para unir a previsão ao desfecho. Não é característica do modelo. |
| `timestamp` | instante ISO 8601, UTC (`Z`) | Instante da transação e da emissão da previsão. Toda a linha passa a ser conhecida neste instante. |
| `perfil_risco` | real, aproximadamente padronizado | Indicador sintético calculado a partir de informação histórica disponível antes da transação. Valores maiores representam maior risco no contexto original do modelo. Não é desfecho nem probabilidade. |
| `valor_transacao` | real positivo, reais (R$) | Valor da transação atual, com duas casas decimais. |
| `transacoes_7d` | inteiro não negativo | Contagem sintética de transações anteriores nos sete dias precedentes, excluindo a transação atual. É fornecida pronta; não é reconstruível a partir deste fluxo, que não contém IDs de clientes. |
| `dispositivo_novo` | inteiro, `0` ou `1` | Indica que o dispositivo ainda não era conhecido antes desta transação. |
| `canal` | texto, `app` ou `web` | Canal em que a transação foi iniciada. |
| `probabilidade` | real, `0 < p < 1` | Probabilidade prevista de `desfecho = 1`, emitida por uma regra fixa, a mesma no histórico e em todo o fluxo. |

Todas as características são geradas como informação disponível no momento da decisão. Não existem agregações calculadas sobre transações futuras. As contagens históricas são amostras sintéticas independentes por observação, e não uma simulação completa de trajetórias de clientes. As linhas estão ordenadas por `timestamp`; o ID serve apenas para integridade e associação.

## `desfechos.csv`

| Coluna | Tipo e domínio | Significado e disponibilidade |
| --- | --- | --- |
| `id` | texto único | Mesma chave da previsão. Há exatamente uma correspondência por previsão. |
| `desfecho` | inteiro, `0` ou `1` | Confirmação sintética: `1` representa evento adverso; `0`, ausência desse evento. |
| `available_at` | instante ISO 8601, UTC (`Z`) | Primeiro instante em que `desfecho` é conhecido. É exatamente `timestamp + 14 dias`, para ambas as classes. |

O atraso é fixo e não depende do resultado. Não há censura, rótulos faltantes, revisão posterior ou atraso variável nesta versão. Um desfecho disponível exatamente em `t` pode ser usado em `t`; um desfecho disponível um segundo depois, não. Antes de `available_at`, a ausência de rótulo **não significa classe zero**.

## `historico.csv`

Contém as colunas de `previsoes.csv`, seguidas de `desfecho` e `available_at`. Usa IDs com prefixo `h-`, que não se repetem no fluxo. São 12 semanas anteriores ao monitoramento, de `2022-09-26T00:00:00Z` a `2022-12-19T00:00:00Z`, com fim exclusivo. Todos os seus desfechos ficam disponíveis antes de `2023-01-02T00:00:00Z`.

Pode ser usado para construir uma distribuição de referência e calibrar regras iniciais. Não contém observações das janelas de desenvolvimento ou avaliação. O modelo não é ajustado neste arquivo: seus escores foram produzidos por uma regra analítica já fixa.

## `metadados.json`

Registra a versão do formato, a semente, as quantidades de linhas, os limites dos períodos, o atraso, o fuso e os SHA-256 dos três CSVs. Não contém fronteiras de regimes, probabilidades verdadeiras ou respostas de detecção. Com a configuração padrão, há 750 eventos por semana, 104 semanas no fluxo e 12 no histórico.

## Convenção de tempo e associação

As semanas são intervalos de segunda-feira `00:00:00Z` até a segunda-feira seguinte, com fim exclusivo. Os eventos são distribuídos uniformemente ao longo de cada semana, sem mudança no volume de chegada. O desafio trata mudanças nas características e nos desfechos, não no volume. UTC não muda com horário de verão.

Para uma decisão no instante `t`, o conjunto observável é `timestamp <= t`; o conjunto com desfecho observável é sua interseção com `available_at <= t`. A união deve usar `id`, nunca posição de linha. As duas últimas semanas de qualquer recorte de transações ainda podem ter desfechos pendentes. `replay.py` aplica essas condições antes de devolver as tabelas.

O fluxo termina em `2024-12-30T00:00:00Z` (exclusivo). Todos os desfechos estarão disponíveis antes de `2025-01-13T00:00:00Z`; consultar esse instante final permite fechar a análise posterior. Não se deve usar esse fechamento para alterar decisões que já teriam sido tomadas.
