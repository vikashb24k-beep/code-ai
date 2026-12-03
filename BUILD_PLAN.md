---
date: 2026-12-03
project_name: Code AI
repository: code-ai
status: Implementation guide
title: Code AI --- Sequential Build Plan and Prompt Library
version: 1.0
---

# Code AI --- Sequential Build Plan and Prompt Library

This document converts the Code AI PRD into a dependency-ordered
implementation sequence. It preserves the session preamble, 39
implementation prompts, phase gates, and recovery prompts from the
reviewed prompt pack.

**Source of truth:** `PRD.md` defines the product and its requirements.
This document defines the implementation order and task prompts. If a
prompt conflicts with the PRD, follow the PRD and revise the prompt
before implementation.

## How to use this document

1.  Follow prompts in order unless a dependency is already satisfied and
    verified.
2.  At the start of every new coding session, paste P0 and require the
    agent to read `AGENTS.md` and `STATUS.md`.
3.  Paste only one implementation prompt at a time.
4.  Use one focused Git branch and one small commit per prompt or
    coherent task.
5.  Inspect the diff and run the stated checks before accepting the
    work.
6.  Require the agent to update `STATUS.md` after every task.
7.  At each phase gate, run the evaluation suite and tag the verified
    commit.
8.  If a gate fails, fix the current phase before moving forward.
9.  Do not let an agent implement future phases or unrelated features.
10. Keep hosted providers disabled until explicitly configured and
    approved.

## Build principles

-   CLI first; Tauri desktop application after the autonomous loop is
    proven.
-   Evaluation harness in Phase 0, before model routing.
-   Thin custom provider interface first; consider LiteLLM later as an
    optional adapter.
-   Sequential agent loop before multi-agent parallelism.
-   Sandbox and security controls before broad autonomous execution.
-   SQLite schema grows incrementally through Alembic migrations.
-   A restricted subprocess fallback is not equivalent to Docker
    isolation.
-   Every phase gate is mandatory.

## Verdict: Is the Blueprint Fit?

Yes, about 90% fit. The vision, architecture, phase order (backend and
local LLM first, sequential agent before multi-agent, sandbox before
autonomy, evals early) and engineering rules are sound. It is much more
realistic than the first PRD. I changed only the things that would slow
you down or cause rework: 1. Evals moved to Phase 0. In the blueprint
the evaluation framework is prompt 28 (last). It must exist before the
router so every later change is measured. It is now P3. 2. Added a
project memory file for the AI assistant (AGENTS.md + STATUS.md). A
coding assistant forgets between sessions; these two files carry the
rules and current state. Without them, long projects drift. 3. Decided
the first interface: CLI. The blueprint says "CLI or VS Code extension".
Choose the CLI (code-ai chat, code-ai run). It is the fastest to build
and test. Tauri comes after the agent loop works. 4. Added a security
prompt (P23) for secret redaction, prompt-injection defence and audit
logs. In the blueprint these are scattered rules; they need one owner
and tests. 5. Added a Docker-unavailable fallback to the sandbox. Many
student laptops (especially Windows or low-RAM machines) cannot run
rootless Docker well. The fallback is a restricted subprocess with
strong warnings and approvals. 6. Added structured-output and repo-map
work (P9, P14). Small local models need JSON-schema or
grammar-constrained output and compact repo maps to be reliable. 7.
Added phase gates. After each phase you run the eval suite and tag the
commit. No gate passed means no next phase. 8. Added packaging, CI,
license audit and release (P39), which the blueprint omitted. 9. Kept
database small at first. Create only the tables a prompt needs, using
Alembic migrations. Do not create all 30 tables up front. 10. Decision
on LiteLLM: write a thin custom provider interface first. Add LiteLLM
later as just another adapter if you want its provider coverage.

## How to Use This Pack

1.  Do the prompts in order. Each one lists what it depends on.
2.  Start every new assistant session with the Session Preamble (P0).
    Then paste only the current prompt.
3.  One prompt = one task = one Git branch = one commit (or small PR).
4.  After each prompt, run the checks it lists, read the diff, and ask
    the assistant to update STATUS.md.
5.  Never paste several prompts at once.
6.  At each GATE, run the evals and tag the commit (for example gate-1).
    If it fails, fix before moving on.
7.  If the assistant gets stuck, use the Recovery Prompts in Section 5.
    Works with any coding assistant (Claude Code, Antigravity, Cursor,
    Copilot agent, Aider).

## Session Preamble and Project Files

### P0. Session Preamble (paste at the start of every session)

You are a senior engineer working on Code AI (repo: code-ai), a
local-first, zero-mandatory-cost, tool-verified autonomous AI coding
platform.

Rules:

- First read `AGENTS.md` and `STATUS.md`. If either is missing, tell me.
- Inspect existing code before changing anything. Never assume a file is absent.
- Do only the task in the prompt. No extra features or large rewrites.
- Do not add a dependency without a one-line justification and license check.
- Python: type hints, Pydantic validation, logging, and pytest tests. Use strict TypeScript.
- Never use a paid provider silently.
- Never run destructive commands without asking.
- Verify with real commands. Show the output. Never say tests pass unless you ran them.
- Prefer small, reviewable diffs.
- At the end, list files changed, how to run and test, known limitations, and update `STATUS.md`.

### P0b. Create AGENTS.md and STATUS.md (run once, after P1)

Create AGENTS.md (permanent rules: the preamble above, repo layout,
coding standards, how to run tests, security rules) and STATUS.md
(current phase, completed prompts, in-progress work, known issues, next
prompt). Keep both under 150 lines. Update STATUS.md at the end of every
task.

## The Build Prompts

Each prompt ends with Done when. All follow the preamble.

## PHASE 0 -- Foundation

### P1. Repository scaffold

Create the code-ai monorepo: backend/ (FastAPI,
app/{api,core,config,database,schemas}, modules/, providers/, tools/,
prompts/, tests/), shared/, infrastructure/, evals/, docs/. Add
pyproject.toml (Python 3.11+), Ruff, pytest, pre-commit, .gitignore,
README, LICENSE (ask me which), config via pydantic-settings, structured
logging, GET /api/v1/health, and a GitHub Actions workflow running
ruff + pytest. Create only what is needed now. Done when: `uvicorn`
starts, health returns 200, `ruff check` and `pytest` pass, CI file
exists.

### P2. Hardware profiler

Build backend/modules/hardware/profiler.py: detect OS, CPU, RAM, free
disk, GPU, VRAM, CUDA/ROCm/Metal availability. Fail gracefully when
detection fails. Return a Pydantic model and recommend model size and
quantization tiers (no hardcoded VRAM assumptions). Add CLI command
`code-ai doctor`. Do not download or start any model. Done when: doctor
prints a report on my machine, tests mock GPU/no-GPU cases.

### P3. Evaluation harness v0

Build evals/: a task format (YAML: id, category, prompt, starter files,
hidden tests, timeout), a runner that executes a solver function against
each task in a temp dir and runs the tests, and a report writer (JSON +
markdown: pass rate, time, tokens, retries). Create 30 tasks: 10 small
functions, 8 bug fixes, 6 multi-file edits, 4 algorithms, 2 tiny apps.
Include a trivial "null solver" baseline. No model integration yet. Done
when: `code-ai eval run --solver null` produces a report with 0% pass.

#### GATE 0: repository scaffold, doctor, evaluation harness, lint, tests, and CI are verified. Tag `gate-0`.

## PHASE 1 -- Local LLM

### P4. Provider interface (depends on P1)

Define backend/providers/base.py: BaseLLMProvider with async generate,
stream, health_check, list_models, get_model_info. Add Pydantic schemas:
ChatMessage, GenerationConfig, GenerationResult (text, tokens in/out,
latency, finish_reason), ProviderError hierarchy (timeout, rate_limit,
unavailable, invalid_request, auth). Add a FakeProvider for tests. Done
when: interface tests pass using FakeProvider.

### P5. Ollama provider (P4)

Implement OllamaProvider over its HTTP API: health, list models, model
info, generate, streaming, timeouts, cancellation, error mapping to
ProviderError. Support JSON-schema structured output where Ollama
supports it. Integration tests are marked and skipped when Ollama is not
running. Done when: with Ollama running, a streamed completion works
from a script.

### P6. Persistence and usage logging (P5)

Add SQLAlchemy/SQLModel + Alembic with SQLite. Create only: providers,
models, model_usage (model, task_type, tokens, latency, success, error,
created_at). Wrap providers so each call logs usage. Add repository
classes and tests. Done when: calls through the wrapper create rows;
migrations run from scratch.

### P7. CLI chat (P6)

Add a Typer CLI: `code-ai chat` (streaming, model selection, Ctrl+C
cancel), `code-ai models list`, `code-ai config`. Config lives in a user
config dir. No agent logic yet. Done when: I can chat with a local model
from the terminal with streaming.

#### GATE 1: run code-ai doctor, chat works, evals run, CI green. Tag gate-1.

## PHASE 2 -- Model Router

### P8. Model registry (P6)

Implement the model registry: register/discover (from Ollama),
enable/disable, search, capability scores per task category, context
length, quantization, memory need. Add model_capabilities table and a
seed file with conservative default scores that the user can edit.
Capability data must be overridable from measured eval results later.
Done when: discovery populates the registry; CLI
`models list --capabilities` works.

### P9. Task classifier (P5, P8)

Build a task classifier returning strict JSON (Pydantic validated):
category from {completion, generation, editing, explanation, algorithm,
architecture, debugging, testing, review, documentation, repo_analysis},
complexity 1-5, needs_tools, needs_long_context, confidence. Use
schema-constrained output with a retry and a rule-based fallback when
confidence is low. Add 40 labelled examples as tests. Done when:
accuracy on the labelled examples is reported and a fallback path is
tested.

### P10. Router v0 (P8, P9)

Implement the router: Privacy Gate (private project removes hosted
providers) -\> hard constraint filters (capability, context length,
availability, hardware fit, quota, paid not approved) -\> configurable
weighted score (capability .35, quality .25, reliability .15, resource
fit .15, latency .10) -\> decision record. Fallback loop with
excluded-model list, max attempts, time budget and token budget; clear
failure report. Never choose a paid provider unless the user enabled it.
Log every decision. Done when: unit tests cover each filter, loop-exit
conditions and the no-paid rule.

### P11. Free hosted provider (P4, P10)

Add one optional hosted provider (Gemini or Groq, via its documented
API). Keys stored in the OS keyring, never in the DB or logs. Support
streaming, rate-limit detection with backoff, quota tracking in
provider_quotas, health check, and a clear data-leaves-your-machine
warning. Disabled by default; needs explicit opt-in. Do not hardcode
quota numbers. Done when: with a key it works; without opt-in the router
never selects it; tests use mocks.

### P12. Router evaluation (P3, P10)

Wire the eval runner to the router so a solver can be "one model" or
"routed". Run the 30 tasks for two local models and for routed mode;
produce a comparison report (pass rate, latency, tokens). Use results to
update capability scores via a documented script. Done when: report is
saved in evals/reports/ and capability scores are updated from data.

#### GATE 2: routed mode \>= best single model on the eval suite (or documented reason). Tag gate-2.

## PHASE 3 -- Context Engine

### P13. Scanner (P6)

Build the repository scanner: walk a project, ignore .git, node_modules,
venvs, build outputs, large binaries, generated files; detect languages
and frameworks; hash files; record in files table; mark sensitive files
(.env, keys, credentials) as excluded and never read their content.
Never modify project files. Done when: scanning a sample repo lists
files, languages and exclusions; tests include secrets.

### P14. Symbols and repo map (P13)

Integrate Tree-sitter for Python, JavaScript/TypeScript and Java first.
Extract classes, functions, methods, imports with line ranges into a
symbols table. Generate a compact "repo map" (paths + signatures) that
fits a token budget. Done when: repo map for a sample project is under
the budget and tests check symbol ranges.

### P15. Retrieval (P14)

Implement retrieval: filename match, SQLite FTS5 keyword search, symbol
search, import/ reference lookup, then a ranker. Return file, line
range, snippet and a one-line reason why it was retrieved. Respect a
token budget. Treat file content as untrusted data. Done when: queries
like "where is login handled" return relevant ranges in a test repo.

### P16. Incremental indexing and project memory (P15)

Add a file watcher (with polling fallback) that re-indexes only changed
files and removes stale entries. Add project_memory and
project_decisions tables with CLI commands to view, edit and delete
entries. Never store secrets. Done when: editing a file updates the
index in seconds; memory is user-editable.

#### GATE 3: retrieval finds the right files for 80%+ of 20 hand-written questions. Tag gate-3.

## PHASE 4 -- Safe Code Editing

### P17. Patch engine (P15)

Implement edits as validated search/replace blocks and unified diffs.
Validate that the target text matches exactly once, the file hash is
unchanged, and the result parses (Tree-sitter or compiler check).
Support multi-file patches, atomic apply, and a dry run. Never rewrite
whole files unless creating a new one. Done when: tests cover mismatch,
ambiguous match, stale hash and rollback on failure.

### P18. Git manager and checkpoints (P17)

Implement Git helpers: status, diff, create hidden checkpoint
commits/stashes before edits, restore checkpoint, branches, worktrees.
Never push, force-push or delete branches without explicit approval.
Never overwrite uncommitted user changes. Done when: apply -\>
checkpoint -\> restore round trip works in a test repo with dirty files.

### P19. Diff review in the CLI (P17, P18)

Add `code-ai edit "<instruction>"`: retrieve context, ask the routed
model for a patch in the structured format, show a colored diff, and
accept/reject per file or hunk. Log everything. Stop after a bounded
number of repair attempts if the patch does not apply. Done when: I can
edit a real file end to end, and reject leaves the repo unchanged.

## PHASE 5 -- Execution and Safety

### P20. Tool manager and permissions (P17)

Build the tool registry with the tools: read_file, search_files,
list_directory, write_file, edit_file, apply_patch, run_command,
run_tests, build_project, inspect_git, restore_checkpoint. Each declares
input/output schema, permission level (1-4), risk (low/medium/high),
timeout and limits. Permission manager enforces levels and requires
approval for medium/high risk. Audit-log every call. Done when: tests
prove that a level-1 session cannot write and high risk needs approval.

### P21. Sandbox (P20)

Implement the sandbox: rootless Docker when available (no privileged
mode, no Docker socket, CPU/memory/time limits, network off by default,
mounted workspace only). If Docker is unavailable, fall back to a
restricted subprocess in a temp copy with timeouts, clearly warn the
user and require approval. Support cancel and cleanup. Document what the
boundary does NOT protect. Done when: a runaway or network-calling
script is stopped or blocked in tests.

### P22. Test runner (P21)

Detect the project's test framework (pytest, npm test,
JUnit/Maven/Gradle), run tests in the sandbox, parse results into
structured reports (passed, failed, errors, failing test names,
tracebacks), and compare before/after. A run that did not execute is
reported as "not run". Done when: reports are correct for sample Python
and JS projects with passing and failing tests.

### P23. Redaction, injection defence, audit (P20)

Implement secret redaction (regex + entropy + Gitleaks if present)
applied to prompts, logs and traces. Add prompt-injection defences: wrap
retrieved/web/file text as untrusted data, never let it change
permissions or call tools directly, strip instructions in tool outputs.
Add tests with malicious README/comment payloads and fake API keys. Done
when: the injection tests fail to escalate permissions and no secret
appears in logs.

#### GATE 4: an eval task can be edited, run and tested inside the sandbox with rollback. Tag gate-4.

## PHASE 6 -- Single-Agent Autonomous Loop

### P24. Single-agent loop (P19, P22, P23)

Implement: plan -\> retrieve context -\> generate patch -\> apply -\>
run tests -\> read failures -\> fix -\> finish. Use a state machine with
budgets (steps, retries, tokens, wall-clock), a checkpoint after each
verified green step, and a final report listing real test results. Stop
and ask the user when budgets are exceeded. Command:
`code-ai task "<instruction>"`. Done when: it completes at least 50% of
the small-function and bug-fix eval tasks.

### P25. Debugging strategy (P24)

Add failure classification (syntax, import, type, runtime,
test-assertion, dependency, env), error-signature hashing for
repeated-error detection, and strategy change when the same signature
appears twice (re-retrieve context, switch model, ask the user). Add
rollback to the last green checkpoint. Done when: tests show a repeated
error triggers a different strategy, not the same retry.

### P26. Review and security gates (P24)

Add a review step that runs Ruff, Bandit, Semgrep, Gitleaks and Trivy
when installed (skip gracefully otherwise) and asks a model to review
the diff. Separate confirmed tool findings from model opinions. Make a
configurable Definition-of-Done gate (build, tests, lint, security) that
the loop must satisfy. Done when: a deliberately vulnerable sample is
flagged and blocks completion.

### P27. Loop evaluation (P12, P24-P26)

Run the full eval suite with the autonomous loop for two models and
routed mode. Produce a baseline report (completion, build, test pass,
retries, tokens, local share, time) and list the top 5 failure causes
with examples. Done when: baseline saved; failure analysis written to
docs/EVAL-BASELINE.md.

#### GATE 5: the loop is reliable on bounded tasks (target 60%+ on small tasks, honestly reported). Tag gate-5. Do not start multi-agent before this.

## PHASE 7 -- Multi-Agent

### P28. Agent framework (P24)

Build the agent framework: agent id, role, instructions, model policy,
tool permissions, input/output schemas, budgets, retry policy, lifecycle
states, cancellation. Agents communicate only through structured task
messages stored in the DB (tasks, task_dependencies, agent_runs,
agent_messages). Done when: two fake agents exchange validated messages
and respect budgets in tests.

### P29. Sequential orchestrator (P28)

Implement the orchestrator with four roles: Planner, Coder,
Tester/Debugger, Reviewer, run sequentially with dependencies and
budgets. Reuse the single-agent loop internals. Produce a completion
report. Use LangGraph only if it clearly reduces code; otherwise a small
custom state machine. Done when: it beats or matches the single-agent
loop on multi-file eval tasks.

### P30. Plan mode with approval (P29)

Add plan generation (objective, requirements, architecture, tasks,
dependencies, expected files, risks, validation, Definition of Done) as
an editable file the user can change and approve before execution.
Command: `code-ai plan` then `code-ai run --plan plan.yaml`. Done when:
edits to the plan change what the orchestrator executes.

### P31. Parallel agents with worktrees (P18, P29)

Add parallel execution only for independent tasks, each in its own Git
worktree, with file ownership declared in the plan and an integration
step that merges and re-runs tests. Handle conflicts by escalating to
the user. Enforce a concurrency limit based on hardware. Done when: two
independent tasks run in parallel and merge cleanly; conflict case is
tested.

#### GATE 6: multi-agent improves a measured metric versus single-agent. If not, keep sequential. Tag gate-6.

## PHASE 8 -- API and Desktop App

### P32. FastAPI integration (P24-P31)

Expose existing modules via /api/v1 (projects, models, providers, tasks,
agents, context, code, execution, tests, git, settings) and WebSockets
(/ws/agents, /ws/execution, /ws/models, /ws/project). Pydantic schemas,
consistent errors, request/task IDs, cancellation, permission checks. No
business logic in route handlers. Done when: OpenAPI docs load, API
tests pass, CLI still works.

### P33. Desktop shell (P32)

Create apps/desktop with Tauri + React + TypeScript + Tailwind +
Zustand + Zod + Monaco: welcome screen, project open, file explorer,
editor tabs, AI chat with streaming, model selector, status bar (model,
RAM/GPU, task, local-only). Connect to the backend; Tauri starts and
stops the Python backend. Done when: I can open a project, chat, and see
streaming output in the app.

### P34. Agents, models, execution views (P33)

Add: diff viewer with accept/reject, agent dashboard (status, model,
progress, approvals), model manager (load/unload, usage, quotas),
terminal and test panels, execution timeline, settings and privacy
controls (local-only toggle, provider opt-in). Done when: a full `task`
run can be watched and approved from the UI.

## PHASE 9 -- Product Capabilities

### P35. Templates and full-stack generation (P29)

Add validated project templates (React + FastAPI + SQLite, Express +
Mongo) and let the planner start from a template instead of inventing
structure. Generate auth, CRUD, tests, Dockerfile and README on top. A
project is complete only when build, start and tests pass. Done when: a
template-based task manager app passes its own acceptance checklist.

### P36. AI/ML project generation (P35)

Add an ML template path: dataset inspection, preprocessing, EDA,
training script with reproducible config and seeds, evaluation metrics,
inference API. Never fabricate metrics; only report values produced by
executed code. Done when: a small tabular and a small image
classification project run end to end.

### P37. Observability and task replay (P32)

Record per task: instruction, plan, model decisions, tool calls, diffs,
outputs, test results, retries, errors (secrets redacted). Add
`code-ai replay <task_id>` and a UI timeline. Add OpenTelemetry traces
that stay local by default. Done when: any past run can be replayed step
by step.

### P38. MVP acceptance run (all)

Run the MVP scenario: "Build a task management app with React, FastAPI
and SQLite: user registration, login, task CRUD, dashboard, validation,
tests." Fill the acceptance checklist with real evidence (commands,
outputs, test counts). List every failure and fix the top ones. Do not
mark anything passed without evidence. Done when: checklist is complete
or failures are documented honestly in docs/MVP-REPORT.md.

### P39. Packaging, docs, license audit, release (P38)

Add installers or `pipx` packaging, a one-command setup, docs (README,
quickstart, architecture, configuration, security model, limitations), a
dependency license audit (report incompatibilities), CHANGELOG,
versioning and a release workflow in CI. Done when: a clean machine can
install and run the quickstart.

## Recovery and Maintenance Prompts

### R1. Assistant is stuck or looping

Stop. Summarize in 5 lines: the goal, what you tried, what failed (exact
errors), and your top 2 hypotheses. Propose one different approach. Do
not repeat a previous attempt. Ask me if you need information.

### R2. Review after every prompt

Review the diff you just made as a strict reviewer: correctness, missing
tests, security, scope creep, unnecessary dependencies, naming. List
problems with file and line, then fix only the confirmed ones and re-run
tests.

### R3. Check scope

List every file you changed and justify each against the current prompt.
Revert anything out of scope.

### R4. Honest completion report

Give: what works (with commands run and results), what is untested,
known bugs, shortcuts taken, and the next prompt to run. Update
STATUS.md.

### R5. Refactor safely

Refactor `<module>`{=html} to improve `<goal>`{=html} without changing
behavior. First run the tests and record results. Change in small steps,
re-run after each, and stop if anything regresses.

## Practical Tips

• Model choice for building Code AI itself: use the strongest assistant
you have access to for P10, P17, P21, P24 and P29 (the hard ones); a
smaller one is fine for scaffolding and UI. • Hardware first: run P2
before choosing models. Small coder models (a few billion parameters)
for edits plus one mid-size model for planning is a sensible start;
check current Ollama model lists yourself because versions change
quickly. • Free API caution: free tiers change and may use prompts for
training. Keep private code local. • Timebox: about 1 prompt per 1 to 3
days part-time puts Gate 1 around week 2 to 3 and Gate 5 around week 10
to 14. Treat that as an estimate. • Commit rule: commit only after tests
pass; tag every gate. • If a gate fails, do not add features. Improve
prompts, retrieval, validation or model routing and re-run the evals.

## Build Order at a Glance

Phase Prompts Result 0 Foundation P0-P3 Repo, doctor, evals 1 Local LLM
P4-P7 CLI chat with Ollama 2 Router P8-P12 Measured model routing 3
Context P13-P16 Repo understanding 4 Editing P17-P19 Safe diffs and
rollback 5 Execution P20-P23 Sandbox, tests, security basics 6 Single
agent P24-P27 Autonomous loop with baseline 7 Multi-agent P28-P31
Orchestrator, plan mode, worktrees 8 App P32-P34 API and desktop UI 9
Product P35-P39 Templates, ML, replay, MVP, release
