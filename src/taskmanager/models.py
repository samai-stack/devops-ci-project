"""Бизнес-логика: хранение и обработка задач."""

from dataclasses import dataclass, asdict
from typing import Dict, List, Optional

PRIORITIES = ("low", "medium", "high")


class TaskNotFoundError(Exception):
    """Задача с указанным id не найдена."""


class ValidationError(ValueError):
    """Некорректные входные данные."""


@dataclass
class Task:
    id: int
    title: str
    priority: str = "medium"
    done: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


class TaskManager:
    """Хранит задачи в памяти и выполняет операции над ними."""

    def __init__(self) -> None:
        self._tasks: Dict[int, Task] = {}
        self._next_id = 1

    @staticmethod
    def _validate_title(title) -> str:
        if not isinstance(title, str) or not title.strip():
            raise ValidationError("Название задачи не может быть пустым")
        if len(title) > 200:
            raise ValidationError("Название задачи длиннее 200 символов")
        return title.strip()

    @staticmethod
    def _validate_priority(priority) -> str:
        if priority not in PRIORITIES:
            raise ValidationError(
                f"Приоритет должен быть одним из: {', '.join(PRIORITIES)}"
            )
        return priority

    def add(self, title, priority: str = "medium") -> Task:
        task = Task(
            id=self._next_id,
            title=self._validate_title(title),
            priority=self._validate_priority(priority),
        )
        self._tasks[task.id] = task
        self._next_id += 1
        return task

    def get(self, task_id: int) -> Task:
        try:
            return self._tasks[task_id]
        except KeyError:
            raise TaskNotFoundError(f"Задача {task_id} не найдена") from None

    def list(self, done: Optional[bool] = None) -> List[Task]:
        tasks = sorted(self._tasks.values(), key=lambda t: t.id)
        if done is None:
            return tasks
        return [t for t in tasks if t.done == done]

    def complete(self, task_id: int) -> Task:
        task = self.get(task_id)
        task.done = True
        return task

    def update(self, task_id: int, title=None, priority=None) -> Task:
        task = self.get(task_id)
        if title is not None:
            task.title = self._validate_title(title)
        if priority is not None:
            task.priority = self._validate_priority(priority)
        return task

    def delete(self, task_id: int) -> None:
        self.get(task_id)
        del self._tasks[task_id]

    def stats(self) -> dict:
        total = len(self._tasks)
        done = sum(1 for t in self._tasks.values() if t.done)
        progress = round(done / total * 100, 1) if total else 0.0
        return {
            "total": total,
            "done": done,
            "pending": total - done,
            "progress": progress,
        }
