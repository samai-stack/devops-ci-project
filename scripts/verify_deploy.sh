#!/usr/bin/env bash
# Проверка развёрнутого окружения: приложение, Prometheus, Grafana, Loki.
# Использование: scripts/verify_deploy.sh <app_url> <prometheus_url> <grafana_url>
set -euo pipefail

APP=${1:-http://127.0.0.1:5001}
PROM=${2:-http://127.0.0.1:9091}
GRAFANA=${3:-http://127.0.0.1:3001}

# Повторяет команду до 30 раз с паузой 3 с
retry() {
  for _ in $(seq 1 30); do
    if "$@"; then return 0; fi
    sleep 3
  done
  return 1
}

check() {
  local name=$1; shift
  if retry "$@"; then echo "OK   $name"; else echo "FAIL $name"; exit 1; fi
}

app_health()   { curl -fs "$APP/health" | grep -q '"status":"ok"'; }
app_traffic()  { curl -fs -X POST -H 'Content-Type: application/json' \
                   -d '{"title":"deploy check"}' "$APP/tasks" > /dev/null && curl -fs "$APP/tasks" > /dev/null; }
prom_target()  { curl -fs "$PROM/api/v1/targets" | grep -q '"job":"taskmanager".*"health":"up"\|"health":"up".*"job":"taskmanager"'; }
prom_metric()  { curl -fs --get "$PROM/api/v1/query" --data-urlencode 'query=http_requests_total' \
                   | grep -q '"endpoint":"/tasks"'; }
prom_cadvisor(){ curl -fs --get "$PROM/api/v1/query" --data-urlencode 'query=container_memory_working_set_bytes{name!=""}' \
                   | grep -q '"name"'; }
prom_rules()   { curl -fs "$PROM/api/v1/rules" | grep -q '"name":"AppDown"'; }
grafana_ok()   { curl -fs "$GRAFANA/api/health" | grep -q '"database": *"ok"'; }
grafana_dash() { curl -fs "$GRAFANA/api/dashboards/uid/taskmanager" | grep -q 'TaskManager'; }
loki_logs()    { curl -fs --get "$GRAFANA/api/datasources/proxy/uid/loki/loki/api/v1/label/container/values" \
                   | grep -q 'app'; }

check "приложение отвечает на /health"            app_health
check "API создаёт и возвращает задачи"           app_traffic
check "Prometheus собирает метрики приложения"    prom_target
check "метрика http_requests_total есть"          prom_metric
check "cAdvisor отдаёт CPU и память контейнеров"  prom_cadvisor
check "правила алертов загружены"                 prom_rules
check "Grafana работает"                          grafana_ok
check "дашборд TaskManager загружен"              grafana_dash
check "логи приложения попадают в Loki"           loki_logs
echo "Развёртывание проверено"
