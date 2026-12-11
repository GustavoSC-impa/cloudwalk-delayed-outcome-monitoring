# Monitoramento de um modelo com desfechos atrasados

CloudWalk × IMPA Tech — desafio técnico 2 (MLOps).

## Visão geral

Um modelo fixo dá a cada transação uma probabilidade de evento adverso **na hora**, mas o desfecho real só chega **14 dias depois**. Este projeto simula a passagem do tempo semana a semana e, em cada segunda-feira, usa **só o que já era conhecido** naquele instante para decidir se o modelo precisa de investigação.

São duas estratégias:

| Estratégia | Usa desfecho? | Estatística | Alerta |
|---|---|---|---|
| **Monitor de referência** | Sim (só os que já chegaram) | Brier dos desfechos que chegaram na semana anterior | Brier ≥ 0,20 |
| **Sinal antecipado** | Não | Média prevista da semana anterior − referência acumulada | Diferença ≥ 0,02 |

Os parâmetros foram escolhidos só com o histórico (2022) e o desenvolvimento (2023), congelados em [`parametros.json`](02-monitoramento/entrega/parametros.json) e avaliados **uma única vez** em 2024. O relatório está em [`docs/relatorio.md`](docs/relatorio.md).

## Arquitetura

```
replay.snapshot(t)  →  monitor.py  →  results/*.csv
(só dados com           (decide toda       (decisões e episódios
 timestamp ≤ t e         segunda-feira)      de cada estratégia)
 available_at ≤ t)
```

| Arquivo | Papel |
|---|---|
| `02-monitoramento/replay.py` | Leitor do pacote do desafio: devolve só o que se sabia no instante `t` |
| `02-monitoramento/monitor.py` | Os dois monitores (`rodar_monitor_referencia`, `rodar_sinal`), os episódios e o comando único |
| `02-monitoramento/graficos.py` | Cálculos auxiliares por semana e gráficos (Altair) |
| `02-monitoramento/entrega/parametros.json` | Parâmetros congelados das duas estratégias |
| `02-monitoramento/entrega/01_monitor.ipynb` | Desenho do monitor de referência (2022 + 2023) |
| `02-monitoramento/entrega/02_sinal.ipynb` | Desenho do sinal e comparação com o monitor (2022 + 2023) |
| `02-monitoramento/entrega/03_avaliacao.ipynb` | Execução única no calendário completo (2023, 2024 e pós-fluxo) e gráficos |
| `02-monitoramento/analises_auxiliares/` | Análises exploratórias usadas para escolher a métrica e a referência |

## Como rodar

### Com Docker

```bash
docker build -t monitoring .
docker run --rm -v "$(pwd)/results:/app/results" monitoring
```

O `-v` faz as tabelas geradas aparecerem na pasta `results/` da sua máquina.

### Com uv (Python 3.12)

```bash
uv sync --frozen
uv run --frozen python 02-monitoramento/monitor.py
```

### Notebooks

Com o VS Code e a extensão Dev Containers: *Reopen in Container* e escolher o kernel `/opt/venv/bin/python`.

## Guia de demonstração

1. Rode o comando único (Docker ou uv). Ele imprime, para cada estratégia, as decisões por período e os episódios, e salva em `results/`:
   - `decisoes_brier.csv`, `decisoes_sinal.csv`: uma linha por segunda-feira (`instante_decisao`, `estrategia`, `periodo`, `estatistica`, `limiar`, `n_observacoes`, `alerta`, `decisao`);
   - `episodios_brier.csv`, `episodios_sinal.csv`: alertas consecutivos juntados (`estrategia`, `periodo`, `instante_alerta`, `ultimo_alerta`, `semanas_em_alerta`).
2. Abra os notebooks na ordem `01_monitor` → `02_sinal` → `03_avaliacao` para ver as escolhas, os gráficos e a execução única.

Na tabela de decisões, `alerta` é o **estado** (verdadeiro em toda decisão com estatística ≥ limiar) e `decisao = informacao_insuficiente` marca as decisões com menos de 600 observações.

## Resultados (episódios)

| Estratégia | Período | Primeiro alerta | Último alerta | Semanas em alerta |
|---|---|---|---|---|
| Monitor de referência | desenvolvimento | 24/07/2023 | 09/10/2023 | 12 |
| Monitor de referência | avaliação | 05/08/2024 | 21/10/2024 | 12 |
| Sinal antecipado | desenvolvimento | 10/07/2023 | 25/09/2023 | 12 |
| Sinal antecipado | avaliação | 22/07/2024 | 07/10/2024 | 12 |

Nenhum alerta no pós-fluxo (06/01 e 13/01/2025).

## Estrutura

```
.
├── 02-monitoramento/
│   ├── dados/                 # dados do desafio (histórico, previsões, desfechos)
│   ├── replay.py              # leitor do desafio
│   ├── monitor.py             # monitores + comando único
│   ├── graficos.py            # cálculos por semana e gráficos
│   ├── entrega/               # parametros.json + notebooks 01, 02 e 03
│   └── analises_auxiliares/   # notebooks exploratórios
├── docs/                      # enunciado, diretrizes e relatório
├── results/                   # tabelas de decisões e episódios
├── Dockerfile, .devcontainer/
└── pyproject.toml, uv.lock    # ambiente fixado (uv, Python 3.12)
```
