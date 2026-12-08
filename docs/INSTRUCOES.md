# Internship in HPC, MLOps and AI Research | CloudWalk × IMPA Tech - Technical Challenge

# Technical Challenge: Pick One of Three

## Goal
Choose **one** of the three challenges below, the one closest to the area you want to work in, and solve it end to end. Do not submit more than one.

| # | Challenge | Area | What you will do |
|---|-----------|------|------------------|
| 1 | **Explainability of credit risk** | AI research | Explain a pre-trained CatBoost classifier and evaluate your explanations: fidelity, stability and runtime cost. |
| 2 | **Monitoring a model with delayed outcomes** | MLOps | Build monitors that decide when a fixed model needs investigation, using only what was known at each point in time. |
| 3 | **CPU inference and parallelization** | HPC | Implement vectorized and multi-process inference, and benchmark when parallelism helps and what it costs. |

Each challenge is self-contained, uses fully synthetic data, and runs on a laptop CPU. No GPU, cluster or paid API is needed. Suggested effort: **4 to 6 hours per challenge**, excluding environment setup. Prioritize the essential scope; optional extensions are not required for a strong submission.

### Challenge 1: Explainability of credit risk
A team needs to understand the predictions of a tabular risk model. You receive synthetic financial data and a trained CatBoost classifier that estimates the probability of default within 90 days. You do not need to train a better model.
- Apply a local explanation method and justify it, stating the scale it operates on (probability, log-odds, etc.).
- Explain three test cases (low, intermediate and high predicted risk) in terms a non-specialist can follow.
- Evaluate **fidelity** with a quantitative criterion, and say what it does and does not measure.
- Evaluate **stability** by repeating the explanation and/or slightly perturbing the inputs while keeping them plausible.
- Measure **runtime**: repeated runs, preparation vs. explanation, environment and parameters.
- Write a brief critique: synthetic data, correlated features, choice of reference, fidelity vs. usefulness, no causal interpretation.

Expected background: basic Python, tables, classification and probability.

### Challenge 2: Monitoring a model with delayed outcomes
A model scores each transaction immediately, but the true outcome only arrives **14 days later**. The team wants to know when the model needs investigation, without treating every change in the transaction profile as a loss of quality. The model is fixed; you monitor it, you do not retrain it.
- Implement a baseline monitor that uses only outcomes already available (choose a metric, window and alert rule).
- Propose a signal that can react **before** outcomes arrive, compare it to the baseline, and discuss when it fires without any loss of performance.
- Simulate the passage of time: at each instant, use only data known at that moment, update the monitor and log the decision.
- Freeze your design choices before the evaluation period, run the evaluation once, and report alerts, coverage, limitations and processing cost.

Expected background: basic Python, pandas and probability.

### Challenge 3: CPU inference and parallelization
You receive a ready-made model (a 64 → 32 → 1 fully connected network), a synthetic input generator, a slow scalar implementation and a numerical oracle. You do not need to train anything.
- Start from the sequential reference and find its main costs.
- Implement vectorized inference in a single process, preserving `float64`, output shape and row order.
- Implement parallel inference with **2 processes** using the `spawn` start method, and explain how data is shared or transferred.
- Check correctness against the expected outputs (`rtol=1e-10`, `atol=1e-10`), including a single observation, incomplete final batches and incompatible feature counts.
- Build a reproducible benchmark on three input sizes (1k, 10k and 100k rows): latency, throughput and speedup, with the baseline identified.
- Report whether parallelism paid off, which costs explain the result, and what was measured vs. hypothesized. A slower result that is correctly measured and explained is valid.

Expected background: Python, NumPy arrays and matrix multiplication.

## How to Get the Materials
The files with all data, models and starter code for the three challenges were sent to you in the email. The environment is pinned with `uv` (Python 3.12), and each package includes its own full problem statement, with the exact deliverables and evaluation criteria for that challenge.

## Interview
- If you advance to the interview stage, you are expected to speak with authority about the topic and your study: methodology choices, assumptions, limitations, results, and possible improvements. Be prepared to defend every decision you made.

## Submission
- Provide code/configs, checkpoints, README, technical documentation, and experiment evidence (videos, plots, logs). Ensure the repository is reproducible end-to-end.
- Follow the guidelines in this link: [Global Guidelines](https://gist.github.com/ggoncalvescw/beb0bf13967eed4b7b54c6959cc80350)
- When you complete this challenge, send the **full project** to **ingridy@cloudwalk.io**.
