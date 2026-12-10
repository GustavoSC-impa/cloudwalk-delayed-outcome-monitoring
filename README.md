# Monitoring a Model with Delayed Outcomes

CloudWalk × IMPA Tech: technical challenge 2 (MLOps).

A fixed model scores each transaction immediately, but the true outcome only arrives **14 days later**.
This project builds monitors that decide when the model needs investigation, using only the data
known at each point in time.

> Status: work in progress.

## Structure

```
.
├── 02-monitoramento/   # challenge package: data, replay.py reader, statement, code
│   └── dados/          # historico, previsoes, desfechos (CSV) + metadata
├── docs/               # general instructions, guidelines, package notes
├── results/            # outputs: decision logs, plots, metrics
├── Dockerfile
└── pyproject.toml, uv.lock   # pinned environment (uv, Python 3.12)
```

## How to run

With Docker:

```bash
docker build -t monitoring .
docker run --rm monitoring
```

Or with [`uv`](https://docs.astral.sh/uv/) (Python 3.12):

```bash
uv sync --frozen
uv run --frozen python 02-monitoramento/replay.py --ate 2023-06-01T00:00:00Z
```

## Approach

1. **Baseline monitor:** a metric computed only on outcomes already available (window + alert rule).
2. **Early signal:** a label-free signal that can react before outcomes arrive.
3. **Time simulation:** a day-by-day loop that only sees data known at that moment and logs every decision.
4. **Frozen evaluation:** design choices fixed before the evaluation period, evaluation run once.

## Results

To be added.
