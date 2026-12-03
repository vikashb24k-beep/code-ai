"""YAML task loading and Pydantic schema validation."""

from __future__ import annotations

from pathlib import Path

import yaml

from evals.schemas.task import EvalTask, TaskCategory

DEFAULT_TASKS_DIR = Path(__file__).resolve().parents[1] / "tasks"


def load_task_file(path: Path) -> EvalTask:
    """Load and validate a single YAML evaluation task definition."""
    raw_text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError(f"Task file must contain a YAML mapping: {path}")
    return EvalTask.model_validate(data)


def load_tasks(
    tasks_dir: Path | None = None,
    category: TaskCategory | None = None,
) -> list[EvalTask]:
    """Load and validate all YAML tasks in `tasks_dir`, optionally filtered by category."""
    root = tasks_dir or DEFAULT_TASKS_DIR
    if not root.exists():
        raise FileNotFoundError(f"Evaluation tasks directory does not exist: {root}")

    yaml_files = sorted(
        [*root.rglob("*.yaml"), *root.rglob("*.yml")],
        key=lambda p: p.as_posix(),
    )
    tasks: list[EvalTask] = []
    seen_ids: set[str] = set()

    for file_path in yaml_files:
        task = load_task_file(file_path)
        if task.id in seen_ids:
            raise ValueError(f"Duplicate evaluation task id '{task.id}' in {file_path}")
        seen_ids.add(task.id)
        if category is None or task.category == category:
            tasks.append(task)

    return tasks
