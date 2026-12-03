"""Typer CLI entrypoint for Code AI."""

from __future__ import annotations

import asyncio
from collections import Counter
from pathlib import Path
from typing import Annotated

import typer
from evals.runner import (
    format_markdown_report,
    load_tasks,
    read_latest_report,
    run_evaluation,
    write_reports,
)
from evals.schemas import TaskCategory
from evals.solvers import get_solver
from sqlalchemy.exc import SQLAlchemyError

from backend.app.config import Settings, get_settings
from backend.app.config.user_config import (
    config_display_values,
    set_user_config_value,
    user_config_path,
)
from backend.app.database import Database, UsageLoggingProvider, UsageRepository
from backend.modules.hardware.profiler import HardwareProfile, profile_hardware
from backend.providers import (
    ChatMessage,
    GenerationRequest,
    ModelInfo,
    OllamaProvider,
    ProviderError,
)

app = typer.Typer(
    name="code-ai",
    help="Code AI — local-first autonomous software engineering platform.",
    no_args_is_help=True,
)
eval_app = typer.Typer(
    name="eval",
    help="List, run, and view Code AI evaluation benchmarks.",
    no_args_is_help=True,
)
models_app = typer.Typer(
    name="models",
    help="Discover models available from the configured local provider.",
    no_args_is_help=True,
)
config_app = typer.Typer(
    name="config",
    help="Show or update user-scoped Code AI settings.",
    no_args_is_help=False,
)
app.add_typer(eval_app, name="eval")
app.add_typer(models_app, name="models")
app.add_typer(config_app, name="config")


@app.callback()
def main() -> None:
    """Code AI command-line interface."""


def _format_gb(mb_value: int | None) -> str:
    if mb_value is None:
        return "unknown"
    return f"{mb_value / 1024.0:.2f} GB ({mb_value} MB)"


def format_doctor_report(profile: HardwareProfile) -> str:
    """Format a HardwareProfile into a concise human-readable diagnostics report."""
    phys = profile.cpu.physical_cores or "?"
    logical = profile.cpu.logical_cores or "?"
    cuda_ver = (
        f" (v{profile.accelerators.cuda_version})" if profile.accelerators.cuda_version else ""
    )
    free_disk = f"{profile.disk.free_gb} GB" if profile.disk.free_gb is not None else "unknown"
    total_disk = f"{profile.disk.total_gb} GB" if profile.disk.total_gb is not None else "unknown"
    ollama_status = (
        f"installed (v{profile.runtime.ollama_version})"
        if profile.runtime.ollama_installed and profile.runtime.ollama_version
        else (
            "installed (version unknown)" if profile.runtime.ollama_installed else "not installed"
        )
    )
    lines = [
        "CODE AI SYSTEM DIAGNOSTICS (Detected Hardware Facts)",
        "=" * 54,
        f"Operating System: {profile.os.system} {profile.os.release} ({profile.os.architecture})",
        f"Python:           {profile.runtime.python_version} ({profile.runtime.python_executable})",
        f"Ollama CLI:       {ollama_status}",
        f"CPU:              {profile.cpu.model or 'unknown'} (physical={phys}, logical={logical})",
        f"RAM:              total={_format_gb(profile.memory.total_mb)}, "
        f"available={_format_gb(profile.memory.available_mb)}",
        f"Free Disk:        {free_disk} free / {total_disk} total ({profile.disk.path})",
        f"CUDA:             {'available' if profile.accelerators.cuda_available else 'unavailable'}"
        f"{cuda_ver}",
        "ROCm:             "
        f"{'available' if profile.accelerators.rocm_available else 'unavailable'}",
        f"Metal:            "
        f"{'available' if profile.accelerators.metal_available else 'unavailable'}",
    ]

    if profile.gpus:
        lines.append("GPU / VRAM:")
        for idx, gpu in enumerate(profile.gpus, start=1):
            vram = (
                "unified system memory"
                if gpu.unified_memory
                else f"total={_format_gb(gpu.vram_total_mb)}, free={_format_gb(gpu.vram_free_mb)}"
            )
            driver = f", driver={gpu.driver_version}" if gpu.driver_version else ""
            lines.append(f"  {idx}. {gpu.name} [{gpu.vendor}/{gpu.backend}] ({vram}{driver})")
    else:
        lines.append("GPU / VRAM:       none detected")

    rec = profile.recommendation
    lines.extend(
        [
            "",
            "LOCAL MODEL RECOMMENDATIONS (Estimated — Not Guaranteed)",
            "-" * 56,
            f"- Tier:                       {rec.tier} (mode={rec.execution_mode})",
            f"- Recommended model sizes:    {', '.join(rec.recommended_parameter_sizes)}",
            f"- Suggested quantizations:    {', '.join(rec.recommended_quantizations)}",
            f"- Estimated memory required:  {rec.estimated_memory_gb}",
            f"- GPU acceleration available: {'yes' if rec.gpu_acceleration_available else 'no'}",
            f"- CPU inference practical:    {'yes' if rec.cpu_inference_practical else 'no'}",
            f"- Context hint:               {rec.max_context_hint}",
            f"- Rationale:                  {rec.rationale}",
            f"- Caveat:                     {rec.caveat}",
        ]
    )

    warnings: list[str] = [
        *profile.detection_warnings,
        *profile.accelerators.notes,
        *rec.warnings,
    ]
    if not profile.runtime.ollama_installed:
        warnings.append("Ollama CLI is not installed on PATH.")
    if not profile.accelerators.cuda_available:
        warnings.append("CUDA accelerator is unavailable.")
    if not profile.accelerators.rocm_available:
        warnings.append("ROCm accelerator is unavailable.")
    if not profile.accelerators.metal_available:
        warnings.append(
            "Metal accelerator is unavailable (macOS Apple Silicon only)."
            if profile.os.system != "Darwin"
            else "Metal accelerator is unavailable."
        )

    lines.append("")
    lines.append("WARNINGS")
    lines.append("-" * 8)
    for warning in dict.fromkeys(warnings):
        lines.append(f"- {warning}")

    return "\n".join(lines)


@app.command("doctor")
def doctor(
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print the hardware profile as JSON."),
    ] = False,
    path: Annotated[
        Path | None,
        typer.Option("--path", help="Directory path to inspect for free disk space."),
    ] = None,
) -> None:
    """Inspect local hardware capabilities and recommend compatible model tiers."""
    profile = profile_hardware(disk_path=path)
    if json_output:
        typer.echo(profile.model_dump_json(indent=2))
        return
    typer.echo(format_doctor_report(profile))


async def _list_models(settings: Settings) -> list[ModelInfo]:
    provider = OllamaProvider(settings=settings)
    try:
        return await provider.list_models()
    finally:
        await provider.aclose()


@models_app.command("list")
def models_list() -> None:
    """List installed models from the configured Ollama server."""
    try:
        models = asyncio.run(_list_models(get_settings()))
    except ProviderError as exc:
        typer.echo(f"Unable to list models: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    if not models:
        typer.echo("No installed Ollama models found.")
        return

    typer.echo("Installed Ollama models")
    for model in models:
        label = model.id
        if model.display_name and model.display_name != model.id:
            label = f"{label} - {model.display_name}"
        if model.context_length is not None:
            label += f" (context: {model.context_length})"
        typer.echo(f"- {label}")


async def _chat_session(model_option: str | None) -> None:
    settings = get_settings()
    database = Database.from_settings(settings)
    provider = UsageLoggingProvider(OllamaProvider(settings=settings), UsageRepository(database))
    try:
        models = await provider.list_models()
        if not models:
            raise ProviderError(
                "No installed Ollama models were found. Install a model before chatting.",
                provider_name=provider.name,
            )

        model_ids = {model.id for model in models}
        selected_model = model_option or settings.ollama_default_model
        if selected_model is not None and selected_model not in model_ids:
            raise ProviderError(
                f"Model '{selected_model}' is not installed. Run `code-ai models list`.",
                provider_name=provider.name,
                model=selected_model,
            )
        if selected_model is None:
            if len(models) == 1:
                selected_model = models[0].id
            else:
                typer.echo("Select a model:")
                for index, model in enumerate(models, start=1):
                    typer.echo(f"  {index}. {model.id}")
                selection = typer.prompt("Model number or identifier").strip()
                if selection.isdigit() and 1 <= int(selection) <= len(models):
                    selected_model = models[int(selection) - 1].id
                elif selection in model_ids:
                    selected_model = selection
                else:
                    raise ProviderError(
                        "Model selection did not match an installed model.",
                        provider_name=provider.name,
                    )

        typer.echo(f"Chatting with {selected_model}. Enter /exit to quit.")
        messages: list[ChatMessage] = []
        while True:
            try:
                prompt = typer.prompt("You", prompt_suffix=">")
            except EOFError:
                break
            prompt = prompt.strip()
            if prompt.casefold() in {"/exit", "/quit", "exit", "quit"}:
                break
            if not prompt:
                continue

            messages.append(ChatMessage(role="user", content=prompt))
            typer.echo("Code AI: ", nl=False)
            response_parts: list[str] = []
            async for chunk in provider.stream(
                GenerationRequest(model=selected_model, messages=messages)
            ):
                typer.echo(chunk.text, nl=False)
                response_parts.append(chunk.text)
            typer.echo()
            messages.append(ChatMessage(role="assistant", content="".join(response_parts)))
    finally:
        try:
            await provider.aclose()
        finally:
            database.dispose()


@app.command("chat")
def chat(
    model: Annotated[
        str | None,
        typer.Option("--model", "-m", help="Installed model identifier to use."),
    ] = None,
) -> None:
    """Start an interactive streaming chat with a local Ollama model."""
    try:
        asyncio.run(_chat_session(model))
    except (KeyboardInterrupt, asyncio.CancelledError):
        typer.echo("\nChat cancelled.", err=True)
        raise typer.Exit(code=130) from None
    except SQLAlchemyError as exc:
        typer.echo(
            "Usage database is unavailable or not migrated. Run "
            "`python -m alembic upgrade head` and try again.",
            err=True,
        )
        raise typer.Exit(code=1) from exc
    except ProviderError as exc:
        typer.echo(f"Chat failed: {exc}", err=True)
        raise typer.Exit(code=1) from exc


@config_app.callback(invoke_without_command=True)
def config_command(ctx: typer.Context) -> None:
    """Show the current user configuration when no subcommand is supplied."""
    if ctx.invoked_subcommand is not None:
        return
    settings = get_settings()
    typer.echo(f"Configuration file: {user_config_path()}")
    for key, value in config_display_values(settings).items():
        typer.echo(f"{key}: {value}")


@config_app.command("set")
def config_set(
    key: Annotated[str, typer.Argument(help="Setting name shown by `code-ai config`.")],
    value: Annotated[str, typer.Argument(help="New non-secret setting value.")],
) -> None:
    """Set one validated, non-secret user configuration value."""
    try:
        config_file = set_user_config_value(key, value)
    except ValueError as exc:
        typer.echo(f"Configuration error: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    typer.echo(f"Updated {key} in {config_file}")


@eval_app.command("list")
def eval_list(
    category: Annotated[
        str | None,
        typer.Option("--category", help="Filter tasks by category."),
    ] = None,
    tasks_dir: Annotated[
        Path | None,
        typer.Option("--tasks-dir", help="Custom evaluation tasks directory."),
    ] = None,
) -> None:
    """List available evaluation tasks and category counts."""
    cat_filter: TaskCategory | None = category  # type: ignore[assignment]
    try:
        tasks = load_tasks(tasks_dir=tasks_dir, category=cat_filter)
    except (FileNotFoundError, ValueError) as exc:
        typer.echo(f"Error loading evaluation tasks: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    counts = Counter(task.category for task in tasks)
    typer.echo(f"Code AI Evaluation Tasks ({len(tasks)} total)")
    typer.echo("=" * 40)
    for task in tasks:
        typer.echo(f"- {task.id:<30} [{task.category:<18} | {task.difficulty:<6}] {task.title}")
    typer.echo("")
    typer.echo("Category counts:")
    for cat_name, count in counts.items():
        typer.echo(f"  {cat_name}: {count}")


@eval_app.command("run")
def eval_run(
    solver: Annotated[
        str,
        typer.Option("--solver", help="Solver name to run (e.g., null)."),
    ] = "null",
    category: Annotated[
        str | None,
        typer.Option("--category", help="Optional category filter."),
    ] = None,
    limit: Annotated[
        int | None,
        typer.Option("--limit", min=1, help="Optional maximum number of tasks to run."),
    ] = None,
    timeout: Annotated[
        float | None,
        typer.Option("--timeout", min=0.1, help="Override per-task timeout in seconds."),
    ] = None,
    tasks_dir: Annotated[
        Path | None,
        typer.Option("--tasks-dir", help="Custom evaluation tasks directory."),
    ] = None,
    output_dir: Annotated[
        Path | None,
        typer.Option("--output-dir", help="Directory to write latest.json and latest.md."),
    ] = None,
) -> None:
    """Run evaluation tasks using the selected solver and write reports."""
    cat_filter: TaskCategory | None = category  # type: ignore[assignment]
    try:
        selected_solver = get_solver(solver)
        tasks = load_tasks(tasks_dir=tasks_dir, category=cat_filter)
    except (FileNotFoundError, ValueError) as exc:
        typer.echo(f"Error preparing evaluation run: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    if limit is not None:
        tasks = tasks[:limit]

    report = run_evaluation(tasks, selected_solver, timeout_override=timeout)
    json_path, md_path = write_reports(report, output_dir=output_dir)

    typer.echo("Code AI Evaluation Run Complete")
    typer.echo("=" * 31)
    typer.echo(f"Solver:         {report.solver_name}")
    typer.echo(f"Total tasks:    {report.total_tasks}")
    typer.echo(f"Completed:      {report.completed_tasks}")
    typer.echo(f"Passed:         {report.passed_tasks}")
    typer.echo(f"Failed:         {report.failed_tasks}")
    typer.echo(f"Timeouts:       {report.timeout_count}")
    typer.echo(f"Pass rate:      {report.pass_rate:.2f}%")
    typer.echo(f"Total time (s): {report.total_execution_time_s:.4f}")
    typer.echo(f"JSON report:    {json_path}")
    typer.echo(f"Markdown:       {md_path}")


@eval_app.command("report")
def eval_report(
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Print latest.json instead of Markdown."),
    ] = False,
    report_dir: Annotated[
        Path | None,
        typer.Option("--report-dir", help="Directory containing latest.json."),
    ] = None,
) -> None:
    """Display the latest evaluation report."""
    try:
        report = read_latest_report(report_dir=report_dir)
    except FileNotFoundError as exc:
        typer.echo(f"Error: {exc}. Run `code-ai eval run --solver null` first.", err=True)
        raise typer.Exit(code=1) from exc

    if json_output:
        typer.echo(report.model_dump_json(indent=2))
        return
    typer.echo(format_markdown_report(report))


if __name__ == "__main__":
    app()
