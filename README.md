# Code AI

Local-first, zero-mandatory-cost autonomous AI software engineering platform.

> Current status: **Phase 1 — P7 CLI chat**. See [STATUS.md](STATUS.md) for verified progress and [BUILD_PLAN.md](BUILD_PLAN.md) for the roadmap.

## Requirements

- Python 3.11+

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

## Setup (Linux / macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Running the Backend

```bash
uvicorn backend.app.main:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/api/v1/health
```

## Local model CLI

After starting Ollama and installing at least one model, initialize the usage
database and discover available models:

```powershell
python -m alembic upgrade head
code-ai models list
code-ai config
```

Start a streaming chat with a selected installed model:

```powershell
code-ai chat --model qwen2.5-coder:7b
```

See [the CLI guide](docs/cli.md) for model selection, configuration, and
Windows commands that do not rely on the `code-ai.exe` shim.

## Linting and Tests

```bash
ruff check .
ruff format --check .
pytest -v
```

## Configuration

Settings are loaded via `pydantic-settings` with the `CODE_AI_` prefix (or `.env`):

| Variable | Default | Description |
| --- | --- | --- |
| `CODE_AI_ENVIRONMENT` | `development` | Runtime environment (`development`, `test`, `production`) |
| `CODE_AI_LOG_LEVEL` | `INFO` | Logging level |
| `CODE_AI_LOG_JSON` | `false` | Emit JSON-formatted structured logs |
| `CODE_AI_LOCAL_ONLY` | `true` | Enforce local-only inference by default |
| `CODE_AI_HOST` | `127.0.0.1` | Server bind host |
| `CODE_AI_PORT` | `8000` | Server bind port |
