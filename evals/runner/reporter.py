"""JSON and Markdown report generation and loading for evaluation runs."""

from __future__ import annotations

from pathlib import Path

from evals.schemas.task import EvalReport

DEFAULT_REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"


def _fmt_optional(value: object) -> str:
    return str(value) if value is not None else "unavailable"


def _extract_error_headline(error_details: str | None) -> str:
    """Pick the most informative single line from pytest/runner failure output."""
    if not error_details:
        return ""
    lines = [line.strip() for line in error_details.splitlines() if line.strip()]
    for prefix in ("E   ", "FAILED ", "ERROR "):
        for line in lines:
            if line.startswith(prefix):
                return line
    for line in lines:
        if not line.endswith("%]") and not set(line) <= {"=", "-", "_", " "}:
            return line
    return lines[0] if lines else ""


def format_markdown_report(report: EvalReport) -> str:
    """Render an EvalReport as a concise Markdown summary."""
    lines = [
        "# Code AI Evaluation Report",
        "",
        f"- **Solver:** `{report.solver_name}`",
        f"- **Generated at (UTC):** {report.generated_at.isoformat()}",
        f"- **Total tasks:** {report.total_tasks}",
        f"- **Completed tasks:** {report.completed_tasks}",
        f"- **Passed tasks:** {report.passed_tasks}",
        f"- **Failed tasks:** {report.failed_tasks}",
        f"- **Pass rate:** {report.pass_rate:.2f}%",
        f"- **Total execution time:** {report.total_execution_time_s:.4f}s",
        f"- **Timeouts:** {report.timeout_count}",
        f"- **Model name:** {_fmt_optional(report.model_name)}",
        f"- **Input tokens:** {_fmt_optional(report.input_tokens)}",
        f"- **Output tokens:** {_fmt_optional(report.output_tokens)}",
        f"- **Retry count:** {_fmt_optional(report.retry_count)}",
        "",
        "## Category Breakdown",
        "",
        "| Category | Total | Completed | Passed | Failed | Timeouts | Pass Rate | Time (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for cat in report.categories:
        lines.append(
            f"| `{cat.category}` | {cat.total} | {cat.completed} | {cat.passed} | "
            f"{cat.failed} | {cat.timeout_count} | {cat.pass_rate:.2f}% | "
            f"{cat.execution_time_s:.4f} |"
        )

    lines.extend(
        [
            "",
            "## Task Results",
            "",
            "| Task ID | Category | Difficulty | Status | Time (s) | "
            "Model | Tokens (In/Out) | Retries |",
            "| --- | --- | --- | --- | ---: | --- | --- | --- |",
        ]
    )

    for res in report.results:
        tokens = (
            f"{res.input_tokens}/{res.output_tokens}"
            if res.input_tokens is not None or res.output_tokens is not None
            else "unavailable"
        )
        lines.append(
            f"| `{res.task_id}` | `{res.category}` | {res.difficulty} | {res.status} | "
            f"{res.execution_time_s:.4f} | {_fmt_optional(res.model_name)} | "
            f"{tokens} | {_fmt_optional(res.retry_count)} |"
        )

    failed_or_err = [r for r in report.results if not r.passed and r.error_details]
    if failed_or_err:
        lines.extend(["", "## Error Details", ""])
        for res in failed_or_err:
            headline = _extract_error_headline(res.error_details)
            lines.append(f"- **`{res.task_id}` ({res.status}):** `{headline}`")

    lines.append("")
    return "\n".join(lines)


def write_reports(report: EvalReport, output_dir: Path | None = None) -> tuple[Path, Path]:
    """Write `latest.json` and `latest.md` to `output_dir`."""
    target_dir = output_dir or DEFAULT_REPORTS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    json_path = target_dir / "latest.json"
    md_path = target_dir / "latest.md"

    json_path.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md_path.write_text(format_markdown_report(report), encoding="utf-8")
    return json_path, md_path


def read_latest_report(report_dir: Path | None = None) -> EvalReport:
    """Load `latest.json` from `report_dir` and validate as an EvalReport."""
    target_dir = report_dir or DEFAULT_REPORTS_DIR
    json_path = target_dir / "latest.json"
    if not json_path.exists():
        raise FileNotFoundError(f"No evaluation report found at {json_path}")
    return EvalReport.model_validate_json(json_path.read_text(encoding="utf-8"))
