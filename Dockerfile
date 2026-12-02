# ---------- Этап 1: сборка wheel-пакета ----------
FROM python:3.12-slim AS builder
WORKDIR /build
RUN pip install --no-cache-dir build
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m build --wheel --outdir /dist

# ---------- Этап 2: минимальный образ для запуска ----------
FROM python:3.12-slim
LABEL org.opencontainers.image.title="taskmanager" \
      org.opencontainers.image.description="TaskManager REST API (CI на GitHub Actions)"
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=builder /dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl \
    && useradd --create-home appuser
USER appuser
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')"
# Production-сервер gunicorn вместо встроенного сервера Flask.
# Один воркер с потоками: задачи хранятся в памяти процесса,
# несколько воркеров видели бы разные списки задач.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", \
     "--access-logfile", "-", "taskmanager.app:create_app()"]
