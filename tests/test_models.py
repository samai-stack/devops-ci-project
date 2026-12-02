import pytest

from taskmanager.models import TaskManager, TaskNotFoundError, ValidationError


@pytest.fixture
def manager():
    return TaskManager()


def test_add_task_assigns_incrementing_ids(manager):
    first = manager.add("Написать workflow")
    second = manager.add("Написать тесты")
    assert first.id == 1
    assert second.id == 3


def test_add_task_strips_title_and_sets_defaults(manager):
    task = manager.add("  Настроить Docker  ")
    assert task.title == "Настроить Docker"
    assert task.priority == "medium"
    assert task.done is False


@pytest.mark.parametrize("title", ["", "   ", None, 123])
def test_add_task_rejects_invalid_title(manager, title):
    with pytest.raises(ValidationError):
        manager.add(title)


def test_add_task_rejects_too_long_title(manager):
    with pytest.raises(ValidationError):
        manager.add("x" * 201)


def test_add_task_rejects_unknown_priority(manager):
    with pytest.raises(ValidationError):
        manager.add("Задача", priority="urgent")


def test_get_missing_task_raises(manager):
    with pytest.raises(TaskNotFoundError):
        manager.get(42)


def test_complete_and_filter(manager):
    a = manager.add("A")
    manager.add("B")
    manager.complete(a.id)
    assert [t.title for t in manager.list(done=True)] == ["A"]
    assert [t.title for t in manager.list(done=False)] == ["B"]
    assert len(manager.list()) == 2


def test_update_task(manager):
    task = manager.add("Старое", priority="low")
    manager.update(task.id, title="Новое", priority="high")
    assert manager.get(task.id).title == "Новое"
    assert manager.get(task.id).priority == "high"


def test_update_keeps_fields_when_none(manager):
    task = manager.add("Без изменений", priority="low")
    manager.update(task.id)
    assert task.title == "Без изменений"
    assert task.priority == "low"


def test_delete_task(manager):
    task = manager.add("Удалить")
    manager.delete(task.id)
    with pytest.raises(TaskNotFoundError):
        manager.get(task.id)


def test_delete_missing_task_raises(manager):
    with pytest.raises(TaskNotFoundError):
        manager.delete(99)


def test_stats_empty(manager):
    assert manager.stats() == {
        "total": 0, "done": 0, "pending": 0, "progress": 0.0,
    }


def test_stats_progress(manager):
    for i in range(3):
        manager.add(f"Задача {i}")
    manager.complete(1)
    stats = manager.stats()
    assert stats["total"] == 3
    assert stats["done"] == 1
    assert stats["pending"] == 2
    assert stats["progress"] == 33.3


def test_to_dict(manager):
    task = manager.add("Словарь", priority="high")
    assert task.to_dict() == {
        "id": 1, "title": "Словарь", "priority": "high", "done": False,
    }
