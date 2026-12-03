# Database persistence and usage logging

Code AI uses SQLAlchemy 2.x with SQLite for local persistence. The database
stores provider configuration, discovered model metadata, and generation
usage. Persistence is local; no database content is sent to external services.
The three application tables are introduced by Alembic migrations rather than
being created or reset during application startup.

## Database location and configuration

By default, the database is stored outside the source repository:

- Windows: `%LOCALAPPDATA%\code-ai\code-ai.db`
- macOS: `~/Library/Application Support/code-ai/code-ai.db`
- Linux: `$XDG_DATA_HOME/code-ai/code-ai.db`, or
  `~/.local/share/code-ai/code-ai.db` when `XDG_DATA_HOME` is unset

Set `CODE_AI_DATABASE_URL` to override the default. SQLAlchemy database URLs
are accepted, for example:

```powershell
$env:CODE_AI_DATABASE_URL = "sqlite:///C:/data/code-ai-dev.db"
```

Non-SQLite SQLAlchemy URLs may be configured for future database backends.
SQLite foreign-key enforcement is enabled for every application connection.
Database sessions commit successful operations, roll back failures, and are
closed at the end of each repository operation.

## Tables

- `providers`: provider name/type, non-secret base URL, enabled state, and
  UTC creation/update timestamps.
- `models`: model identifier and available metadata, with a foreign key to
  `providers` and uniqueness per provider.
- `model_usage`: provider/model, task type, optional reported token counts,
  latency, success state, sanitized error label, and UTC creation time.

Usage rows never include prompts or generated text. Missing token counts stay
`NULL`; they are not estimated.

## Migrations

Install the project dependencies, then run migrations from the project root:

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
```

The same command is safe to run again after an upgrade. It upgrades the
configured database and does not erase existing data. The application does not
run migrations automatically; upgrade the database before issuing generation
requests that use the usage-logging provider.

## Usage logging

The application registers a `UsageLoggingProvider` around each configured
provider. The wrapper preserves the provider interface and records generation
attempts without requiring the CLI or orchestrator to call the repository.
Each request gets one row when it begins; completion updates that row with
latency, outcome, and token counts only when the provider reports them.
Streaming records are finalized on completion, provider failure, cancellation,
or an early consumer close. Health and model discovery calls are not usage
records.

Errors are persisted as a safe exception class and operation label, not as raw
exception text. This prevents prompts, credentials, or provider response
bodies from entering the usage table. A database write failure is surfaced to
the caller rather than silently dropping the record.

## Inspecting usage

Use the SQLite CLI with the configured database path:

```powershell
sqlite3 "$env:LOCALAPPDATA\code-ai\code-ai.db" "SELECT provider, model, task_type, input_tokens, output_tokens, latency, success, created_at FROM model_usage ORDER BY created_at DESC LIMIT 20;"
```

Repository consumers can also call `UsageRepository.list_usage_records()`
and `UsageRepository.get_usage_summary()` for typed records and aggregates.

## Development reset safety

Do not reset a production or user database to troubleshoot migrations. For a
development database only, stop Code AI, confirm the exact path selected by
`CODE_AI_DATABASE_URL`, and make a backup before manually removing that one
database file. Re-run `alembic upgrade head` afterward. No reset command is
run by the application or its test suite.
