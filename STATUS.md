# STATUS.md — Code AI Project State

**Last updated:** 2026-12-03
**Current phase:** Phase 1 — Local LLM and persistence (P7 implemented)
**Active gate:** Gate 1 — **LOCAL VERIFICATION PASSED; REMOTE CI PENDING** (live Ollama provider streaming and CLI chat verified; no Git remote is configured)

## Completed Prompts

- **P1 — Repository Scaffold** (completed & Gate 0 verified 2026-12-03)
  - Monorepo layout, `pyproject.toml`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `README.md`, `AGENTS.md`, `STATUS.md`.
  - `backend/app/` (`settings`, structured logging, `GET /api/v1/health`) and `backend/tests/test_health.py`.
- **P2 — Hardware Profiler** (completed & Gate 0 verified 2026-12-03)
  - `backend/modules/hardware/profiler.py` (OS, Python version, Ollama CLI check, CPU, RAM, disk, multi-GPU, CUDA/ROCm/Metal, recommendations, caveats, graceful failure handling).
  - `backend/cli.py` (`code-ai doctor`) and 10 unit tests in `backend/tests/test_hardware_profiler.py`.
- **P3 — Evaluation Harness v0** (completed & Gate 0 verified 2026-12-03)
  - `evals/` (`schemas/`, `solvers/`, `runner/`, `tasks/` with 30 YAML tasks, `reports/`, 7 unit tests in `evals/tests/test_eval_harness.py`).
  - CLI `code-ai eval {list,run,report}` with `NullSolver` baseline (`0.00%` pass rate).
- **P4 — Provider Interface** (completed 2026-12-03)
  - Added `backend/providers/` with the abstract provider contract, shared Pydantic schemas, typed exceptions, explicit registry, and deterministic `FakeProvider`.
  - Added four provider test modules and `docs/provider-interface.md`; no actual provider or network integration was added.
- **P5 — Ollama Provider** (implemented and mocked tests verified 2026-12-03)
  - Added `OllamaProvider` using `httpx.AsyncClient` for health, local model listing/details, non-streaming chat, and incremental NDJSON chat streaming.
  - Added validated `CODE_AI_OLLAMA_*` settings, application-time registration without network access, and application-shutdown cleanup for provider-owned HTTP clients.
  - Added optional provider-independent `response_format` support (`"json"` or JSON Schema), forwarded through Ollama chat for both normal and streaming generation.
  - Verified stream cancellation closes its HTTP response. Added mocked provider tests and `docs/ollama-provider.md`. No model was downloaded and no Ollama process was started.

## Latest Gate 0 Verification Results

- `.\.venv\Scripts\python.exe -m ruff check .`: passed (`All checks passed!`)
- `.\.venv\Scripts\python.exe -m ruff format --check .`: passed (`37 files already formatted`)
- `.\.venv\Scripts\python.exe -m pre_commit validate-config .pre-commit-config.yaml`: passed (exit `0`)
- `.\.venv\Scripts\python.exe -m pytest -v`: passed (`21 passed, 1 warning in 2.40s`)
- `uvicorn backend.app.main:app` + `GET /api/v1/health`: `HTTP 200`
- `.\.venv\Scripts\python.exe -m backend.cli doctor`: OS, Python 3.11.9, Ollama CLI v0.20.4, CPU, RAM, RTX 5050 Laptop GPU (8151 MB VRAM), CUDA v13.3, Free Disk 479.18 GB -> `gpu-medium`
- `.\.venv\Scripts\python.exe -m backend.cli eval list`: 30 tasks (`10/8/6/4/2`)
- `.\.venv\Scripts\python.exe -m backend.cli eval run --solver null`: 30 tasks, 29 completed, 0 passed, 30 failed, 1 timeout, `0.00%` pass rate, `15.8465s`, `LEFTOVER_TEMP_DIRS=0`

## Latest P4 Verification Results

- `.\.venv\Scripts\python.exe -m ruff check .`: passed (`All checks passed!`)
- `.\.venv\Scripts\python.exe -m ruff format --check .`: passed (`48 files already formatted`)
- `.\.venv\Scripts\python.exe -m pytest -v`: passed (`48 passed, 1 warning in 3.53s`)
- Pylance syntax checks: no syntax errors in the new provider modules; workspace diagnostics reported only pre-existing warnings outside `backend/providers/`.

## Latest P5 Verification Results

- `.\.venv\Scripts\python.exe -m ruff check .`: passed (`All checks passed!`)
- `.\.venv\Scripts\python.exe -m ruff format --check .`: passed (`51 files already formatted`)
- `.\.venv\Scripts\python.exe -m pre_commit validate-config .pre-commit-config.yaml`: passed.
- `pytest -v` via the selected workspace Python interpreter: passed (`79 passed, 1 warning in 3.06s`)
- P5 mocked coverage includes JSON and JSON-Schema forwarding in both chat modes, stream cancellation cleanup, errors/timeouts, registration, and app startup without server access.
- Pylance diagnostics: no diagnostics in `backend/providers/schemas.py` or `backend/providers/ollama.py`.
- At the P5 checkpoint, manual Ollama integration had not been performed because the sandbox denied local socket access. Later successful host-side provider integration is recorded in the Gate 1 results below.

## P6 — Database Persistence and Usage Logging (REPAIR VERIFIED; CHECKPOINT BLOCKED)

- Added SQLAlchemy database configuration with a user-data-directory SQLite default and `CODE_AI_DATABASE_URL` override.
- Added the three requested ORM tables, typed repositories/schemas, UTC timestamp handling, and an Alembic initial migration.
- Wrapped the application-registered Ollama provider with usage logging for generate and stream calls; raw prompts, responses, and exception messages are not persisted.
- Added database, migration, and usage-wrapper tests plus `docs/database.md`.
- Added SQLAlchemy and Alembic dependencies. Their MIT licenses were checked.
- **Repair — detached model relationship:** `ModelRepository.create_model()` returned a detached ORM object with an unloaded lazy `provider` relationship. It now explicitly eager-loads the relationship before session closure. The regression test confirms the result is detached and `created.provider` remains accessible.
- **Repair — repeated Alembic upgrade:** The migration environment executed SQLite `PRAGMA foreign_keys=ON` through SQLAlchemy before Alembic configured its transaction, leaving an implicit transaction that Alembic treated as externally managed. SQLite's non-transactional DDL path then failed to persist the revision row. The environment now commits the PRAGMA transaction before configuring Alembic; the migration test verifies the revision row persists and a second `upgrade head` is safe.
- Targeted tests: `backend/tests/test_database.py` — 9 passed; `backend/tests/test_database_migrations.py` — 1 passed (2 Alembic deprecation warnings).
- Full suite via the selected workspace interpreter: 97 passed, 3 warnings in 3.39s.
- `ruff check .` and `ruff format --check .`: passed. `python -m pip check`: no broken requirements.
- A shell-based full-suite attempt stalled at the existing health tests; the full suite completed successfully through the selected workspace Python runner.
- At P6 completion, the requested Git branch and commit were unavailable because the workspace had no `.git` repository. P7 is documented below.

## P7 — CLI Chat (IMPLEMENTED; LOCAL GATE 1 VERIFICATION PASSED)

- Added `code-ai chat` with installed-model validation and selection, interactive model choice, incremental response streaming, in-memory conversation history, `/exit` and `/quit`, and Ctrl+C cancellation (exit code 130).
- Chat routes Ollama through `UsageLoggingProvider`; provider and database resources are closed in cleanup paths. Added `code-ai models list` with provider cleanup and clear errors.
- Added `code-ai config` and `config set` for allow-listed, validated non-secret Ollama settings stored in the OS user configuration directory. Credential-bearing URLs are rejected on write and redacted when displayed. Environment variables remain higher priority.
- Added CLI tests for settings persistence and redaction, model listing, streaming chat/model selection/usage logging, resource closure, and Ctrl+C.
- Added `docs/cli.md` and documented CLI entry points in `README.md`.
- Focused CLI tests: 5 passed. Full suite via the selected workspace Python interpreter: 102 passed, 3 warnings in 3.39s.
- `ruff check .`: passed; `ruff format --check .`: passed (70 files already formatted); `python -m pip check`: no broken requirements.
- `python -m alembic upgrade head`: completed successfully.
- A shell-based CLI test invocation stalled when Windows `asyncio.run()` attempted to create its loopback self-pipe (`socketpair`) inside the sandbox. The same targeted tests and full suite completed successfully via the selected workspace Python runner.
- At the P7 checkpoint, manual Ollama chat had not been performed. Later successful host-side live provider streaming and CLI chat are recorded in the Gate 1 results below.

## Gate 1 Verification (LOCAL PASSED; REMOTE CI PENDING)

- **Local Gate 1 verification: PASSED.** The full pytest suite passed (`103 passed, 1 skipped`); Ruff lint passed; Ruff formatting passed (`70 files already formatted`); `pip check` reported no broken requirements; and `git diff --check` passed.
- **Live Ollama provider integration: PASSED.** Host-side provider streaming was successfully verified against the local Ollama server.
- **Live `code-ai chat`: PASSED.** The CLI successfully generated a response using the local model.
- **Doctor:** detected an NVIDIA GeForce RTX 5050 Laptop GPU and CUDA 13.3.
- **Evaluation harness:** the task catalog listed 30 tasks. The null-solver baseline executed successfully with a 0% pass rate, which is expected for a null solver and is not evidence of model quality.
- **GitHub Actions:** `.github/workflows/ci.yml` exists. No Git remote is configured, so remote CI execution and its result are **not verified**; do not claim that GitHub Actions passed.
- Earlier sandbox-side loopback probes and a stalled opt-in test are historical environment limitations. They are superseded by the successful later host-side provider integration and live CLI verification above.
- **Formal Gate 1 remains pending remote CI evidence.** Do not create the `gate-1` tag until the required CI evidence is available. Do not start P8 until all formal gate requirements are satisfied.

## User-Requested UI Preview

- Added `frontend/project-dashboard.html`, a standalone responsive dashboard preview with sample project milestones, provider state, and a client-side activity filter.
- Browser-checked the rendered page and exercised the activity filter. This is not integrated with FastAPI and makes no network requests; values are identified as sample data. The planned desktop application phase remains deferred.

## Known Issues & Open Decisions

- `LICENSE` file is not yet created (awaiting user choice between MIT and Apache-2.0).
- Git metadata is initialized on `main` with initial commit `f49fc02`; no remote is configured and the `gate-1` tag has not been created.
- `AGENTS.md` and `BUILD_PLAN.md` refer to `PRD.md`, but the checked-in filename is lowercase `prd.md` (a case-sensitive portability issue).
- On this Windows host, Application Control blocks `.venv\Scripts\*.exe` shims (`pip.exe`, `code-ai.exe`); run via `.\.venv\Scripts\python.exe -m ...`.
- `starlette.testclient` emitted a `StarletteDeprecationWarning` regarding `httpx` vs `httpx2`.
- Provider cancellation closes the client-side stream; a server-side generation cancellation endpoint is not implemented.
- Local Gate 1 verification has passed; formal Gate 1 completion remains pending remote CI evidence because no Git remote is configured. The `gate-1` tag is withheld until the required CI evidence is available.

## Next Recommended Task

1. Review the final Git diff.
2. Confirm only intended files are modified.
3. Prepare the Gate 1 commit.
4. Configure a Git remote and verify GitHub Actions before creating the formal `gate-1` tag.

Do not start P8 until the formal Gate 1 requirements are satisfied.
