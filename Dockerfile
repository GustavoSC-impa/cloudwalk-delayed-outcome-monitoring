# Imagem oficial do uv com Python 3.12 (Linux)
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# 1) Dependências primeiro: esta camada só é refeita se o lock mudar
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen

# 2) Depois o código e os dados
COPY . .

# Comando padrão (será trocado pelo script do monitor)
CMD ["uv", "run", "--frozen", "python", "02-monitoramento/replay.py", "--ate", "2023-06-01T00:00:00Z"]
