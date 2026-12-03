"""Unit tests for YAML task loading, isolated execution, reporting, and CLI eval commands."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest
from backend.cli import app
from pydantic import ValidationError
from typer.testing import CliRunner

from evals.runner import (
    format_markdown_report,
    load_task_file,
    load_tasks,
    read_latest_report,
    run_evaluation,
    run_single_task,
    write_reports,
)
from evals.schemas import EvalReport, EvalTask, SolverContext, SolverResult
from evals.solvers import BaseSolver, NullSolver


class _FixAddSolver(BaseSolver):
    name = "fix-add"

    def __init__(self) -> None:
        self.observed_workspace: Path | None = None
        self.hidden_files_present_during_solve: bool = False

    def solve(self, context: SolverContext) -> SolverResult:
        self.observed_workspace = context.workspace_dir
        hidden_dir = context.workspace_dir.parent / "hidden_tests"
        self.hidden_files_present_during_solve = hidden_dir.exists() and any(hidden_dir.iterdir())
        assert not hasattr(context, "hidden_tests")
        return SolverResult(
            file_edits={"calc.py": "def add(a: int, b: int) -> int:\n    return a + b\n"},
            model_name="mock-local",
            input_tokens=50,
            output_tokens=20,
            retry_count=0,
        )


def _sample_task(task_id: str = "sample_add", timeout: float = 10.0) -> EvalTask:
    return EvalTask(
        id=task_id,
        category="small_functions",
        title="Sample add",
        description="Add two integers.",
        prompt="Implement add(a, b) in calc.py.",
        starter_files={"calc.py": "def add(a: int, b: int) -> int:\n    return 0\n"},
        hidden_tests={
            "test_calc.py": (
                "from calc import add\n\ndef test_add() -> None:\n    assert add(2, 3) == 5\n"
            )
        },
        timeout=timeout,
        expected_behavior="Returns a + b.",
        difficulty="easy",
    )


def test_all_30_repo_tasks_load_and_validate() -> None:
    """All 30 starter YAML tasks load and match the expected category distribution."""
    tasks = load_tasks()
    assert len(tasks) == 30
    counts = Counter(task.category for task in tasks)
    assert counts == {
        "small_functions": 10,
        "bug_fixing": 8,
        "multi_file_editing": 6,
        "algorithms": 4,
        "small_applications": 2,
    }


def test_yaml_task_loading_and_invalid_rejection(tmp_path: Path) -> None:
    """Valid YAML loads cleanly; invalid schema or path traversal is rejected."""
    valid_file = tmp_path / "valid.yaml"
    valid_file.write_text(
        "\n".join(
            [
                "id: valid_one",
                "category: small_functions",
                "title: Valid one",
                "description: Desc here",
                "prompt: Implement f()",
                "difficulty: easy",
                "expected_behavior: Returns 1",
                "starter_files:",
                "  mod.py: 'def f(): return 0'",
                "hidden_tests:",
                "  test_mod.py: 'from mod import f\ndef test_f(): assert f() == 1'",
            ]
        ),
        encoding="utf-8",
    )
    loaded = load_task_file(valid_file)
    assert loaded.id == "valid_one"

    invalid_file = tmp_path / "invalid.yaml"
    invalid_file.write_text(
        "\n".join(
            [
                "id: bad_path",
                "category: small_functions",
                "title: Bad path",
                "description: Desc here",
                "prompt: Implement f()",
                "difficulty: easy",
                "expected_behavior: Returns 1",
                "starter_files:",
                "  '../outside.py': 'x = 1'",
                "hidden_tests:",
                "  test_mod.py: 'assert True'",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValidationError):
        load_task_file(invalid_file)


def test_isolated_execution_solver_invocation_and_cleanup() -> None:
    """Runner isolates temp workspaces, hides tests during solve, and cleans up temp dirs."""
    task = _sample_task()
    solver = _FixAddSolver()

    result = run_single_task(task, solver)
    assert result.passed is True
    assert result.status == "passed"
    assert result.model_name == "mock-local"
    assert result.input_tokens == 50
    assert result.output_tokens == 20
    assert solver.observed_workspace is not None
    assert solver.hidden_files_present_during_solve is False
    assert not solver.observed_workspace.exists()


def test_null_solver_fails_task_and_keeps_null_metrics() -> None:
    """NullSolver leaves starter code untouched, fails hidden tests, and keeps null metrics."""
    task = _sample_task()
    report = run_evaluation([task], NullSolver())

    assert report.total_tasks == 1
    assert report.completed_tasks == 1
    assert report.passed_tasks == 0
    assert report.failed_tasks == 1
    assert report.pass_rate == 0.0
    assert report.model_name is None
    assert report.input_tokens is None
    assert report.output_tokens is None
    assert report.retry_count is None
    assert report.results[0].error_details is not None


def test_timeout_handling_and_cleanup() -> None:
    """Long-running hidden tests trigger timeout status and still clean up temp dirs."""
    slow_task = EvalTask(
        id="slow_task",
        category="small_functions",
        title="Slow test",
        description="Sleeps past timeout.",
        prompt="Implement fast()",
        starter_files={"slow.py": "def fast() -> int:\n    return 1\n"},
        hidden_tests={
            "test_slow.py": (
                "import time\n\ndef test_slow() -> None:\n    time.sleep(3)\n    assert True\n"
            )
        },
        timeout=0.5,
        expected_behavior="Finishes quickly.",
        difficulty="easy",
    )

    result = run_single_task(slow_task, NullSolver())
    assert result.status == "timeout"
    assert result.timed_out is True
    assert result.passed is False
    assert "timed out" in (result.error_details or "").lower()


def test_json_and_markdown_report_generation(tmp_path: Path) -> None:
    """write_reports writes valid latest.json and latest.md with explicit unavailable metrics."""
    report = run_evaluation([_sample_task()], NullSolver())
    json_path, md_path = write_reports(report, output_dir=tmp_path)

    assert json_path.name == "latest.json"
    assert md_path.name == "latest.md"
    loaded = read_latest_report(report_dir=tmp_path)
    assert isinstance(loaded, EvalReport)
    raw_json = json.loads(json_path.read_text(encoding="utf-8"))
    assert raw_json["pass_rate"] == 0.0
    assert raw_json["model_name"] is None
    assert raw_json["input_tokens"] is None

    md_text = md_path.read_text(encoding="utf-8")
    assert "# Code AI Evaluation Report" in md_text
    assert "**Pass rate:** 0.00%" in md_text
    assert "**Model name:** unavailable" in md_text
    assert format_markdown_report(loaded) == md_text


def test_cli_eval_list_run_and_report_leave_tasks_unchanged(tmp_path: Path) -> None:
    """CLI `eval list`, `eval run --solver null`, and `eval report` execute cleanly."""
    task_file = tmp_path / "tasks" / "fixture_task.yaml"
    task_file.parent.mkdir(parents=True, exist_ok=True)
    yaml_content = "\n".join(
        [
            "id: cli_fixture",
            "category: small_functions",
            "title: CLI fixture",
            "description: Fixture for CLI eval commands",
            "prompt: Implement fn() in mod.py",
            "difficulty: easy",
            "expected_behavior: Returns 42",
            "starter_files:",
            "  mod.py: |",
            "    def fn() -> int:",
            "        return 0",
            "hidden_tests:",
            "  test_mod.py: |",
            "    from mod import fn",
            "    def test_fn() -> None:",
            "        assert fn() == 42",
        ]
    )
    task_file.write_text(yaml_content, encoding="utf-8")
    reports_dir = tmp_path / "reports"

    runner = CliRunner()

    list_res = runner.invoke(app, ["eval", "list", "--tasks-dir", str(task_file.parent)])
    assert list_res.exit_code == 0
    assert "cli_fixture" in list_res.stdout

    run_res = runner.invoke(
        app,
        [
            "eval",
            "run",
            "--solver",
            "null",
            "--tasks-dir",
            str(task_file.parent),
            "--output-dir",
            str(reports_dir),
        ],
    )
    assert run_res.exit_code == 0
    assert "Pass rate:      0.00%" in run_res.stdout
    assert task_file.read_text(encoding="utf-8") == yaml_content

    report_res = runner.invoke(app, ["eval", "report", "--report-dir", str(reports_dir)])
    assert report_res.exit_code == 0
    assert "# Code AI Evaluation Report" in report_res.stdout
    assert "cli_fixture" in report_res.stdout
