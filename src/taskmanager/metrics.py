"""Метрики Prometheus: количество запросов, время ответа, число задач."""

import time

from flask import Flask, Response, g, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter(
    "http_requests_total",
    "Количество HTTP-запросов",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "http_request_duration_seconds",
    "Время обработки HTTP-запроса",
    ["method", "endpoint"],
)
TASKS = Gauge("taskmanager_tasks", "Количество задач", ["state"])


def _endpoint() -> str:
    # Шаблон маршрута (/tasks/<int:task_id>), а не реальный URL,
    # чтобы число временных рядов не росло с каждым id.
    return request.url_rule.rule if request.url_rule else "unmatched"


def _start_timer():
    g.start_time = time.perf_counter()


def _record(response):
    if request.path != "/metrics":
        endpoint = _endpoint()
        LATENCY.labels(request.method, endpoint).observe(time.perf_counter() - g.start_time)
        REQUESTS.labels(request.method, endpoint, str(response.status_code)).inc()
    return response


def init_metrics(app: Flask) -> None:
    """Подключает сбор метрик и эндпоинт /metrics к приложению."""
    app.before_request(_start_timer)
    app.after_request(_record)

    @app.get("/metrics")
    def metrics():
        stats = app.extensions["task_manager"].stats()
        TASKS.labels("done").set(stats["done"])
        TASKS.labels("pending").set(stats["pending"])
        return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
