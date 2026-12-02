"""Генератор нагрузки на TaskManager API для демонстрации мониторинга.

Пример:  python scripts/load_test.py --url http://localhost:5000 --seconds 60
--seconds 0 — работать бесконечно.
"""

import argparse
import json
import random
import time
import urllib.error
import urllib.request


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except OSError:
        return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:5000")
    parser.add_argument("--seconds", type=int, default=60)
    args = parser.parse_args()

    deadline = time.time() + args.seconds if args.seconds else None
    sent = 0
    while deadline is None or time.time() < deadline:
        task_id = random.randint(1, 50)
        action = random.random()
        if action < 0.3:
            priority = random.choice(["low", "medium", "high"])
            call(args.url, "POST", "/tasks", {"title": f"Задача {sent}", "priority": priority})
        elif action < 0.6:
            call(args.url, "GET", "/tasks")
        elif action < 0.75:
            call(args.url, "GET", f"/tasks/{task_id}")
        elif action < 0.85:
            call(args.url, "POST", f"/tasks/{task_id}/complete")
        elif action < 0.95:
            call(args.url, "GET", "/stats")
        else:
            call(args.url, "POST", "/tasks", {"title": ""})  # намеренная ошибка 400
        sent += 1
        if sent % 100 == 0:
            print(f"отправлено запросов: {sent}", flush=True)
        time.sleep(random.uniform(0.02, 0.2))


if __name__ == "__main__":
    main()
