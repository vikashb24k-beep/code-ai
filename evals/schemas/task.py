"""Pydantic models and path validation for evaluation tasks and results."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Literal

from pydantic import BaseModel, Field, field_validator

TaskCategory = Literal[
    "small_functions",
    "bug_fixing",
    "multi_file_editing",
    "algorithms",
    "small_applications",
]

Difficulty = Literal["easy", "medium", "hard"]


def validate_safe_relative_path(raw_path: str) -> Path:
    """Validate that a task/solver file path is relative and cannot escape the workspace."""
    normalized = raw_path.replace("\\", "/").strip()
    if not normalized:
        raise ValueError("File path cannot be empty.")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise ValueError(f"Absolute paths are not allowed: {raw_path}")

    pure = PurePosixPath(normalized)
    if ".." in pure.parts or "." in pure.parts:
        raise ValueError(f"Path traversal segments are not allowed: {raw_path}")
    return Path(*pure.parts)


class EvalTask(BaseModel):
    """Schema-validated YAML evaluation task definition."""

    id: str = Field(pattern=r"^[a-z0-9_]+$", min_length=2, max_length=64)
    category: TaskCategory
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5)
    prompt: str = Field(min_length=5)
    starter_files: dict[str, str] = Field(min_length=1)
    hidden_tests: dict[str, str] = Field(min_length=1)
    timeout: float = Field(default=15.0, gt=0.0, le=300.0)
    expected_behavior: str = Field(min_length=5)
    difficulty: Difficulty

    @field_validator("starter_files")
    @classmethod
    def _validate_starter_files(cls, files: dict[str, str]) -> dict[str, str]:
        for path in files:
            validate_safe_relative_path(path)
        return files

    @field_validator("hidden_tests")
    @classmethod
    def _validate_hidden_tests(cls, files: dict[str, str]) -> dict[str, str]:
        for path in files:
            safe = validate_safe_relative_path(path)
            if safe.suffix != ".py":
                raise ValueError(f"Hidden test files must be Python files (.py): {path}")
        return files


class SolverContext(BaseModel):
    """Task context exposed to a solver (never includes hidden tests)."""

    task_id: str
    category: TaskCategory
    title: str
    description: str
    prompt: str
    expected_behavior: str
    difficulty: Difficulty
    workspace_dir: Path
    starter_files: list[str]


class SolverResult(BaseModel):
    """Changes and optional telemetry returned by a solver."""

    file_edits: dict[str, str] = Field(default_factory=dict)
    model_name: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    retry_count: int | None = None
    error: str | None = None

    @field_validator("file_edits")
    @classmethod
    def _validate_edits(cls, edits: dict[str, str]) -> dict[str, str]:
        for path in edits:
            validate_safe_relative_path(path)
        return edits


class TaskResult(BaseModel):
    """Execution outcome for a single evaluation task."""

    task_id: str
    category: TaskCategory
    title: str
    difficulty: Difficulty
    status: Literal["passed", "failed", "timeout", "error"]
    passed: bool
    execution_time_s: float
    timed_out: bool = False
    error_details: str | None = None
    model_name: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    retry_count: int | None = None


class CategorySummary(BaseModel):
    """Aggregated evaluation metrics for one task category."""

    category: TaskCategory
    total: int
    completed: int
    passed: int
    failed: int
    timeout_count: int
    pass_rate: float
    execution_time_s: float


class EvalReport(BaseModel):
    """Complete evaluation run report."""

    solver_name: str
    generated_at: datetime
    total_tasks: int
    completed_tasks: int
    passed_tasks: int
    failed_tasks: int
    pass_rate: float
    total_execution_time_s: float
    timeout_count: int
    model_name: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    retry_count: int | None = None
    categories: list[CategorySummary]
    results: list[TaskResult]
