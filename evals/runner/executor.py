"""Isolated temporary-directory task execution and metrics aggregation."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from evals.schemas.task import (
    CategorySummary,
    EvalReport,
    EvalTask,
    SolverContext,
    SolverResult,
    TaskCategory,
    TaskResult,
    validate_safe_relative_path,
)
from evals.solvers.base import BaseSolver

_MAX_ERROR_CHARS = 1500


def _write_workspace_files(base_dir: Path, files: dict[str, str]) -> list[Path]:
    """Write relative files safely under `base_dir`, preventing path escapes."""
    written: list[Path] = []
    resolved_base = base_dir.resolve()
    for rel_str, content in files.items():
        safe_rel = validate_safe_relative_path(rel_str)
        target = (resolved_base / safe_rel).resolve()
        if not target.is_relative_to(resolved_base):
            raise ValueError(f"Resolved path escapes workspace: {rel_str}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written.append(target)
    return written


def _summarize_failure(stdout: str, stderr: str) -> str:
    combined = "\n".join(part.strip() for part in (stdout, stderr) if part.strip())
    if not combined:
        return "Tests failed with no output."
    if len(combined) <= _MAX_ERROR_CHARS:
        return combined
    return combined[-_MAX_ERROR_CHARS:]


def run_single_task(
    task: EvalTask,
    solver: BaseSolver,
    timeout_override: float | None = None,
) -> TaskResult:
    """Execute one evaluation task inside an isolated temporary workspace."""
    effective_timeout = timeout_override if timeout_override is not None else task.timeout
    started = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix=f"code_ai_eval_{task.id}_") as tmp_dir:
        tmp_root = Path(tmp_dir)
        workspace_dir = tmp_root / "workspace"
        hidden_dir = tmp_root / "hidden_tests"
        workspace_dir.mkdir(parents=True, exist_ok=True)
        hidden_dir.mkdir(parents=True, exist_ok=True)

        _write_workspace_files(workspace_dir, task.starter_files)

        context = SolverContext(
            task_id=task.id,
            category=task.category,
            title=task.title,
            description=task.description,
            prompt=task.prompt,
            expected_behavior=task.expected_behavior,
            difficulty=task.difficulty,
            workspace_dir=workspace_dir,
            starter_files=sorted(task.starter_files.keys()),
        )

        try:
            solver_result: SolverResult = solver.solve(context)
        except Exception as exc:
            elapsed = round(time.perf_counter() - started, 4)
            return TaskResult(
                task_id=task.id,
                category=task.category,
                title=task.title,
                difficulty=task.difficulty,
                status="error",
                passed=False,
                execution_time_s=elapsed,
                error_details=f"Solver error: {exc}",
            )

        if solver_result.error:
            elapsed = round(time.perf_counter() - started, 4)
            return TaskResult(
                task_id=task.id,
                category=task.category,
                title=task.title,
                difficulty=task.difficulty,
                status="error",
                passed=False,
                execution_time_s=elapsed,
                error_details=solver_result.error,
                model_name=solver_result.model_name,
                input_tokens=solver_result.input_tokens,
                output_tokens=solver_result.output_tokens,
                retry_count=solver_result.retry_count,
            )

        if solver_result.file_edits:
            _write_workspace_files(workspace_dir, solver_result.file_edits)

        test_paths = _write_workspace_files(hidden_dir, task.hidden_tests)
        env = os.environ.copy()
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{workspace_dir}{os.pathsep}{existing_pp}" if existing_pp else str(workspace_dir)
        )
        cmd = [sys.executable, "-m", "pytest", "-q", *[str(p) for p in test_paths]]

        try:
            completed = subprocess.run(
                cmd,
                cwd=workspace_dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=effective_timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            elapsed = round(time.perf_counter() - started, 4)
            return TaskResult(
                task_id=task.id,
                category=task.category,
                title=task.title,
                difficulty=task.difficulty,
                status="timeout",
                passed=False,
                execution_time_s=elapsed,
                timed_out=True,
                error_details=f"Hidden tests timed out after {effective_timeout:.2f}s.",
                model_name=solver_result.model_name,
                input_tokens=solver_result.input_tokens,
                output_tokens=solver_result.output_tokens,
                retry_count=solver_result.retry_count,
            )

        elapsed = round(time.perf_counter() - started, 4)
        passed = completed.returncode == 0
        return TaskResult(
            task_id=task.id,
            category=task.category,
            title=task.title,
            difficulty=task.difficulty,
            status="passed" if passed else "failed",
            passed=passed,
            execution_time_s=elapsed,
            timed_out=False,
            error_details=None
            if passed
            else _summarize_failure(completed.stdout, completed.stderr),
            model_name=solver_result.model_name,
            input_tokens=solver_result.input_tokens,
            output_tokens=solver_result.output_tokens,
            retry_count=solver_result.retry_count,
        )


def _sum_optional(values: list[int | None]) -> int | None:
    present = [val for val in values if val is not None]
    return sum(present) if present else None


def run_evaluation(
    tasks: list[EvalTask],
    solver: BaseSolver,
    timeout_override: float | None = None,
) -> EvalReport:
    """Run all provided evaluation tasks and aggregate metrics into an EvalReport."""
    results = [run_single_task(task, solver, timeout_override=timeout_override) for task in tasks]

    total = len(results)
    completed = sum(1 for r in results if r.status in {"passed", "failed"})
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    timeouts = sum(1 for r in results if r.timed_out)
    total_time = round(sum(r.execution_time_s for r in results), 4)
    pass_rate = round((passed / total) * 100.0, 2) if total > 0 else 0.0

    grouped: dict[TaskCategory, list[TaskResult]] = defaultdict(list)
    for result in results:
        grouped[result.category].append(result)

    categories: list[CategorySummary] = []
    for cat in (
        "small_functions",
        "bug_fixing",
        "multi_file_editing",
        "algorithms",
        "small_applications",
    ):
        cat_results = grouped.get(cat, [])
        if not cat_results:
            continue
        cat_total = len(cat_results)
        cat_passed = sum(1 for r in cat_results if r.passed)
        cat_completed = sum(1 for r in cat_results if r.status in {"passed", "failed"})
        cat_timeouts = sum(1 for r in cat_results if r.timed_out)
        cat_time = round(sum(r.execution_time_s for r in cat_results), 4)
        categories.append(
            CategorySummary(
                category=cat,
                total=cat_total,
                completed=cat_completed,
                passed=cat_passed,
                failed=cat_total - cat_passed,
                timeout_count=cat_timeouts,
                pass_rate=round((cat_passed / cat_total) * 100.0, 2),
                execution_time_s=cat_time,
            )
        )

    models = sorted({r.model_name for r in results if r.model_name is not None})
    model_name = ", ".join(models) if models else None

    return EvalReport(
        solver_name=solver.name,
        generated_at=datetime.now(UTC),
        total_tasks=total,
        completed_tasks=completed,
        passed_tasks=passed,
        failed_tasks=failed,
        pass_rate=pass_rate,
        total_execution_time_s=total_time,
        timeout_count=timeouts,
        model_name=model_name,
        input_tokens=_sum_optional([r.input_tokens for r in results]),
        output_tokens=_sum_optional([r.output_tokens for r in results]),
        retry_count=_sum_optional([r.retry_count for r in results]),
        categories=categories,
        results=results,
    )
