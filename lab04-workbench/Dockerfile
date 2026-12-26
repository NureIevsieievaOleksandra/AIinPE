FROM ubuntu:latest
LABEL authors="Олександра Євсєєва"

ENTRYPOINT ["top", "-b"]FROM python:3.12-slim

# Користувач без прав root
RUN useradd -m -u 1001 appuser

WORKDIR /app

# Встановлюємо uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Залежності (кешування шарів Docker)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --python 3.12

# Код застосунку
COPY app ./app
COPY kb ./kb
COPY workbench ./workbench
COPY tests ./tests
COPY streamlit_app.py ./
COPY .streamlit ./.streamlit

RUN chown -R appuser:appuser /app
USER appuser

ENV PYTHONPATH=/app \
    OBSIDIAN_VAULT=/data/vault \
    CHROMA_PATH=/data/chroma \
    WORKBENCH_DB=/data/workbench.db

EXPOSE 8501

CMD ["uv", "run", "streamlit", "run", "streamlit_app.py", "--server.address=0.0.0.0", "--server.port=8501"]