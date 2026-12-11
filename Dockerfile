# Imagem oficial do uv com Python 3.12 (Linux)
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# Ambiente Python fora de /app, para não ser coberto quando a pasta do projeto é montada
ENV UV_PROJECT_ENVIRONMENT=/opt/venv

# 1) Dependências primeiro: esta camada só é refeita se o lock mudar
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen

# 2) Depois o código e os dados
COPY . .

# Comando padrão: roda os dois monitores no calendário completo e salva as tabelas em /app/results
# (monte a pasta para receber os arquivos: docker run --rm -v "$(pwd)/results:/app/results" monitoring)
CMD ["uv", "run", "--frozen", "python", "02-monitoramento/monitor.py"]
