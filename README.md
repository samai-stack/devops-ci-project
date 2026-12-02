# TaskManager — CI-конвейер на GitHub Actions

![CI](https://github.com/samai-stack/devops-ci-project/actions/workflows/ci.yml/badge.svg)

Учебный проект по дисциплине «DevOps-инженерия» (СРОП-1, тема 4):
**разработка системы автоматической сборки и тестирования программного продукта на основе GitHub Actions.**

Команда (Satbayev University, 2026):

| Участник | Роль |
|---|---|
| Джумаков Артур | Руководитель проекта, QA-инженер |
| Рахимов Самат | DevOps-инженер |
| Пахриева Гульназ | Разработчик |

## Что делает конвейер

При каждом `push` и `pull_request` GitHub Actions автоматически запускает файл
[`.github/workflows/ci.yml`](.github/workflows/ci.yml):

```
push / pull_request
        │
        ├──────────────────────────────────────────────┐
        ▼                                              ▼
 ┌────────┐  ┌──────────────────┐  ┌────────┐  ┌────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────┐
 │ lint   │─▶│ test 3.10–3.12   │─▶│ build  │─▶│ docker │─▶│ deploy       │  │ iac          │  │ notify │
 │ flake8 │  │ pytest, cov ≥70% │  │ wheel  │  │ → GHCR │  │ Terraform +  │◀─│ terraform    │  │Telegram│
 └────────┘  └──────────────────┘  └────────┘  └────────┘  │ проверка     │  │ validate,    │  └────────┘
                                                           │ мониторинга  │  │ compose      │
                                                           └──────────────┘  └──────────────┘
```

| Job | Что делает | Результат |
|---|---|---|
| **lint** | проверка стиля и сложности кода (flake8) | ошибка стиля → конвейер красный |
| **test** | pytest на трёх версиях Python, покрытие ≥ 70% | артефакты `junit.xml`, `coverage.xml`, `htmlcov/` |
| **build** | сборка пакета `python -m build`, проверка установки | артефакт `dist/` |
| **docker** | сборка образа, smoke-тест `/health`, публикация в `ghcr.io` (кроме PR) | образ `ghcr.io/<owner>/<repo>` |
| **iac** | `terraform fmt`/`validate`, проверка `docker-compose.yml` | ошибка в IaC → конвейер красный |
| **deploy** | только `main`: `terraform apply` образа этого коммита, проверка приложения, Prometheus, Grafana, Loki, снимок метрик, `terraform destroy` | окружение `staging` во вкладке Deployments |
| **notify** | итоговая таблица в Summary + сообщение в Telegram | статус каждого job |

Дополнительно: кэширование pip, отмена устаревших запусков (`concurrency`),
ручной запуск (`workflow_dispatch`), минимальные права `GITHUB_TOKEN`.

## Программный продукт

REST API для списка задач (Flask).

| Метод | URL | Описание |
|---|---|---|
| GET | `/health` | проверка работоспособности |
| GET | `/tasks?done=true` | список задач (фильтр необязателен) |
| POST | `/tasks` | создать задачу `{"title": "...", "priority": "low/medium/high"}` |
| GET | `/tasks/<id>` | получить задачу |
| PATCH | `/tasks/<id>` | изменить название/приоритет |
| POST | `/tasks/<id>/complete` | отметить выполненной |
| DELETE | `/tasks/<id>` | удалить |
| GET | `/stats` | статистика выполнения |
| GET | `/metrics` | метрики для Prometheus |

## Структура

```
.
├── src/taskmanager/        исходный код (models.py — логика, app.py — API, metrics.py — метрики)
├── tests/                  автотесты pytest
├── .github/workflows/ci.yml конфигурация CI
├── Dockerfile              многоэтапная сборка образа
├── docker-compose.yml      приложение + Prometheus, Grafana, cAdvisor, Loki, Alloy
├── infra/terraform/        инфраструктура как код (провайдер Docker)
├── monitoring/             конфиги Prometheus, алерты, дашборд Grafana, Alloy
├── scripts/                генератор нагрузки и проверка развёртывания
├── pyproject.toml          метаданные пакета, настройки pytest и coverage
├── requirements.txt        зависимости приложения
├── requirements-dev.txt    зависимости для разработки и CI
└── docs/                   пошаговый план и отчёт о тестировании
```

## Локальный запуск

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt

flake8 src tests                       # линтер
pytest --cov=taskmanager               # тесты + покрытие
python -m build                        # сборка пакета
$env:PYTHONPATH="src"; python -m taskmanager.app   # запуск на http://localhost:5000
```

Docker:

```powershell
docker build -t taskmanager .
docker run -p 5000:5000 taskmanager
```

## Мониторинг и развёртывание

Полный стек на своём компьютере (нужен Docker Desktop):

```powershell
docker compose up -d --build                   # приложение + мониторинг + логи
docker compose --profile demo up -d loadgen    # генератор нагрузки для графиков
```

| Сервис | Адрес | Назначение |
|---|---|---|
| TaskManager | http://localhost:5000 | приложение |
| Grafana | http://localhost:3000 | дашборд «TaskManager — мониторинг» (вход admin/admin для редактирования) |
| Prometheus | http://localhost:9090 | метрики и алерты (`AppDown`, `HighErrorRate`, `SlowResponses`) |

Метрики: доступность, запросы в секунду, коды ответов, время ответа p95, CPU и память
процесса (`prometheus-client`) и контейнеров (cAdvisor). Логи всех контейнеров собирает
Grafana Alloy и отправляет в Loki, они видны на том же дашборде.

То же окружение как код (Terraform, окружение `staging` на портах 5001/9091/3001):

```powershell
cd infra/terraform
terraform init
terraform apply -var "docker_host=npipe:////./pipe/dockerDesktopLinuxEngine" -var "app_image=taskmanager:local" -var "pull_app_image=false"
bash ../../scripts/verify_deploy.sh            # 9 автоматических проверок
terraform destroy -var "docker_host=npipe:////./pipe/dockerDesktopLinuxEngine" -var "app_image=taskmanager:local" -var "pull_app_image=false"
```

Подробнее: [docs/МОНИТОРИНГ_И_РАЗВЁРТЫВАНИЕ.md](docs/МОНИТОРИНГ_И_РАЗВЁРТЫВАНИЕ.md).

## Как добавить новый тест

1. Создать файл `tests/test_<что_тестируем>.py`.
2. Написать функцию `def test_...():` с `assert`.
3. Проверить локально `pytest`, затем `git push` — конвейер прогонит тест сам.

## Правила работы с репозиторием

- Ветки: `main` (стабильная), `develop` (интеграция), `feature/<задача>`.
- В `main` изменения попадают **только через pull request** после code review
  и успешного прохождения конвейера (защита ветки в Settings → Branches).
- Проверка конвейера на ошибочных сценариях: [docs/ОТЧЁТ_О_ТЕСТИРОВАНИИ.md](docs/ОТЧЁТ_О_ТЕСТИРОВАНИИ.md).
- Доска задач — GitHub Projects: «Не начато» → «В работе» → «На проверке» → «Завершено».

## Секреты

| Секрет | Зачем | Обязателен |
|---|---|---|
| `GITHUB_TOKEN` | публикация образа в GHCR | создаётся автоматически |
| `TELEGRAM_TOKEN` | токен бота для уведомлений | нет |
| `TELEGRAM_CHAT_ID` | id чата для уведомлений | нет |
