"""REST API на Flask поверх TaskManager."""

from flask import Blueprint, Flask, current_app, jsonify, request

from taskmanager import __version__
from taskmanager.metrics import init_metrics
from taskmanager.models import TaskManager, TaskNotFoundError, ValidationError

api = Blueprint("api", __name__)


def _store() -> TaskManager:
    return current_app.extensions["task_manager"]


@api.app_errorhandler(TaskNotFoundError)
def not_found(err):
    return jsonify(error=str(err)), 404


@api.app_errorhandler(ValidationError)
def bad_request(err):
    return jsonify(error=str(err)), 400


@api.get("/health")
def health():
    return jsonify(status="ok", version=__version__)


@api.get("/tasks")
def list_tasks():
    done_param = request.args.get("done")
    done = None
    if done_param is not None:
        done = done_param.lower() in ("1", "true", "yes")
    return jsonify([t.to_dict() for t in _store().list(done=done)])


@api.post("/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    task = _store().add(data.get("title"), data.get("priority", "medium"))
    return jsonify(task.to_dict()), 201


@api.get("/tasks/<int:task_id>")
def get_task(task_id):
    return jsonify(_store().get(task_id).to_dict())


@api.patch("/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True) or {}
    task = _store().update(task_id, data.get("title"), data.get("priority"))
    return jsonify(task.to_dict())


@api.post("/tasks/<int:task_id>/complete")
def complete_task(task_id):
    return jsonify(_store().complete(task_id).to_dict())


@api.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    _store().delete(task_id)
    return "", 204


@api.get("/stats")
def stats():
    return jsonify(_store().stats())


def create_app(manager: TaskManager = None) -> Flask:
    app = Flask(__name__)
    app.extensions["task_manager"] = manager or TaskManager()
    app.register_blueprint(api)
    init_metrics(app)
    return app


def main() -> None:  # pragma: no cover - точка входа
    create_app().run(host="0.0.0.0", port=5000)


if __name__ == "__main__":  # pragma: no cover
    main()
