# Monitoring a Model with Delayed Outcomes

CloudWalk × IMPA Tech: technical challenge 2 (MLOps).

A fixed model scores each transaction immediately, but the true outcome only arrives **14 days later**.
This project builds monitors that decide when the model needs investigation, using only the data
known at each point in time.

> Status: work in progress.

## Structure

```
.
├── data/       # input data from the challenge package
├── docs/       # problem statement and technical notes
├── results/    # outputs: decision logs, plots, metrics
└── src/        # code
```

## How to run

Environment managed with [`uv`](https://docs.astral.sh/uv/) (Python 3.12).

```bash
uv sync
# commands will be added here
```

## Approach

1. **Baseline monitor:** a metric computed only on outcomes already available (window + alert rule).
2. **Early signal:** a label-free signal that can react before outcomes arrive.
3. **Time simulation:** a day-by-day loop that only sees data known at that moment and logs every decision.
4. **Frozen evaluation:** design choices fixed before the evaluation period, evaluation run once.

## Results

To be added.
