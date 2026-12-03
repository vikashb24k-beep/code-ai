---
date: 2026-12-03
project_name: Code AI
repository: code-ai
status: Final Product Requirements Baseline
subtitle: Final Product Definition and Agent Build Specification
title: Code AI --- Product Requirements Document
version: 1.1
---

# 1. Document Purpose

This document is the authoritative Product Requirements Document (PRD)
for **Code AI**. It defines what the product is, who it serves, what it
must do, how its major systems interact, what is in and out of scope,
and how successful implementation will be verified.

This PRD is written for software-development agents and human
contributors. An agent using this document must understand the product
before implementing any module.

**Instruction to implementation agents:** Treat this PRD as the
product-level source of truth. Implement only the requested phase or
task. Do not attempt to build the entire product in one operation.
Inspect the existing repository and documentation before making changes.
If a technical choice is not specified here, propose a compatible option
and explain the trade-off rather than silently changing the product
direction.

# 2. Product Identity

  -----------------------------------------------------------------------
  Attribute                           Definition
  ----------------------------------- -----------------------------------
  Product name                        Code AI

  Repository / project directory      `code-ai`

  Product category                    Local-first autonomous AI software
                                      engineering platform

  Primary interface                   CLI first; desktop application after the autonomous loop

  Core architecture                   Multi-LLM, tool-using,
                                      agent-orchestrated software
                                      engineering system

  Primary inference mode              Local models

  Optional inference mode             User-enabled free-tier hosted APIs

  Mandatory AI subscription           None

  Primary goal                        Turn natural-language software
                                      requirements into verified working
                                      software
  -----------------------------------------------------------------------

**Tagline:** Your Free, Open-Source Autonomous AI Software Engineer.

"Zero cost" means zero mandatory AI inference fees. Users may still
incur hardware, electricity, internet, hosting, or other infrastructure
costs.

# 3. Product Vision

Code AI is intended to behave like a small, coordinated software
engineering team rather than a conventional question-and-answer chatbot.

A developer gives Code AI a high-level instruction. Code AI interprets
the requirements, asks clarifying questions when needed, creates an
editable plan, understands the relevant repository context, selects an
appropriate available model, performs code changes through controlled
tools, runs the software, tests it, diagnoses failures, applies fixes,
reviews the result, and reports what was actually verified.

The central product promise is:

> One instruction → Understand → Plan → Retrieve Context → Select Model
> → Code → Execute → Test → Fix → Review → Deliver working software.

The product's differentiator is not the number of models or agents. It
is the reliable coordination of models, project context, tools,
execution, validation, permissions, and recovery to produce useful,
verifiable software.

# 4. Problem Statement

Developers often use separate tools for code completion, chat,
repository search, terminal execution, testing, debugging, code review,
and project planning. Many AI coding workflows also depend on paid
hosted inference or provide suggestions without verifying that the
resulting application works.

Code AI aims to address these problems by providing:

-   A local-first AI development workflow.
-   Optional, explicitly enabled free hosted model providers.
-   Provider-independent model selection.
-   Repository-level context rather than open-file-only context.
-   Multi-step planning and controlled autonomous execution.
-   Real execution, builds, tests, and validation.
-   Automated debugging and bounded recovery.
-   User-visible permissions, diffs, logs, checkpoints, and rollback.
-   A unified experience for learning, coding, and building complete
    applications.

# 5. Target Users and Use Cases

## 5.1 Primary users

-   Students learning programming and software engineering.
-   Independent developers and hobbyists.
-   Developers building full-stack applications.
-   AI/ML practitioners building data and machine-learning projects.
-   Developers maintaining and debugging existing repositories.
-   Developers who prefer local inference or need offline capability.

## 5.2 Primary use cases

1.  Generate a function or code snippet from a natural-language request.
2.  Explain code, algorithms, errors, or architecture.
3.  Modify or refactor selected code with a reviewable diff.
4.  Understand an existing multi-file repository.
5.  Diagnose and fix a bug using logs and tests.
6.  Plan and implement a feature across multiple files.
7.  Generate a full-stack application from a structured requirement.
8.  Build an AI/ML project with reproducible training and evaluation
    steps.
9.  Generate tests, documentation, Docker files, and development
    instructions.
10. Review code for correctness, maintainability, performance, and
    security.

# 6. Product Goals

Code AI must:

1.  Support local LLM inference as the default and foundational mode.
2.  Work without a paid AI subscription.
3.  Allow optional free-tier hosted APIs only after user configuration
    and consent.
4.  Never silently activate a paid model, provider, or service.
5.  Support multiple model providers through a common interface.
6.  Select models based on task requirements, privacy, capability,
    availability, context limits, and hardware fit.
7.  Understand existing repositories using indexing and retrieval.
8.  Plan and execute bounded multi-step development tasks.
9.  Make code changes through inspectable patches or diffs.
10. Execute code and tests using controlled tools.
11. Use actual tool results to determine whether work succeeded.
12. Support debugging, review, security checks, and rollback.
13. Keep the user informed and in control of sensitive operations.
14. Provide a usable desktop development experience.
15. Measure quality through repeatable evaluations.

# 7. Non-Goals and Boundaries

The initial product is not intended to:

-   Train a foundation model from scratch.
-   Replace every capability of VS Code, JetBrains, or other mature
    IDEs.
-   Guarantee that all generated code is correct or secure.
-   Execute arbitrary commands with unrestricted host permissions.
-   Deploy applications to paid infrastructure automatically.
-   Use hosted APIs without user consent.
-   Require a large collection of independent agents to perform every
    task.
-   Build all advanced features before a reliable end-to-end coding loop
    exists.

Code AI must be honest about model limitations, unsupported languages,
incomplete tests, failed commands, and unverified outcomes.

# 8. Product Modes

The interface should expose the following user-facing modes. The first
release may implement them progressively.

## 8.1 Ask

General programming and software-engineering questions. Answers may use
relevant repository context when the user enables or requests it.

## 8.2 Complete

Code completion and next-step suggestions, including function bodies,
imports, boilerplate, and likely follow-up edits. Predictive suggestions
must be clearly distinguishable from verified code.

## 8.3 Edit

Modify selected code or project files. Show a diff and allow the user to
accept or reject changes. Preserve unrelated user changes.

## 8.4 Plan

Convert a high-level request into requirements, architecture, tasks,
dependencies, risks, validation steps, and a Definition of Done. The
user can edit and approve the plan before execution.

## 8.5 Agent

Run an approved, bounded software-development workflow using planning,
context retrieval, code changes, execution, testing, debugging, and
review.

## 8.6 Debug

Analyze stack traces, logs, source code, and test failures. Propose a
root cause, make an approved fix, and rerun relevant validation.

## 8.7 Review

Review code for correctness, maintainability, performance, security,
error handling, and test quality. Distinguish confirmed findings from
possible concerns.

## 8.8 Learn

Explain implementation choices, algorithms, code changes, commands,
architecture, and agent actions in beginner-friendly language when
requested.

## 8.9 Offline

Force local-only operation. In this mode, no hosted model or external AI
provider may receive prompts, source code, logs, or project context.

# 9. End-to-End Product Workflow

The standard autonomous workflow is:

1.  **Request intake:** Receive a developer instruction and relevant
    project selection.
2.  **Intent and requirement analysis:** Determine the task type, scope,
    constraints, and missing information.
3.  **Clarification:** Ask concise questions if essential requirements
    are ambiguous.
4.  **Task classification:** Classify the task, such as generation,
    editing, explanation, debugging, testing, architecture, review, or
    documentation.
5.  **Plan creation:** Produce a structured plan with dependencies and
    acceptance criteria.
6.  **Human review:** Show the plan and allow the user to edit or
    approve it before execution when the task is substantial.
7.  **Context retrieval:** Retrieve relevant files, symbols, code
    ranges, project memory, and configuration while excluding secrets.
8.  **Privacy and permission checks:** Determine whether local-only
    execution is required and which tools/actions are permitted.
9.  **Model selection:** Select a suitable available model using hard
    constraints followed by measured scoring.
10. **Implementation:** Assign work to the appropriate logical agent
    role and generate validated patches.
11. **Change review:** Show diffs and apply them according to the user's
    permission level.
12. **Execution:** Run approved commands in the configured execution
    environment.
13. **Validation:** Run syntax checks, linting, builds, tests, and
    relevant security checks.
14. **Debugging:** If validation fails, provide error evidence to the
    debugging workflow and attempt a bounded fix.
15. **Review:** Inspect the resulting changes and outstanding risks.
16. **Completion check:** Evaluate the task's Definition of Done using
    actual tool results.
17. **Delivery:** Report changed files, commands, test results,
    limitations, and next steps.

A task must not be marked successful merely because a model says it is
complete.

# 10. Functional Requirements

Priority definitions:

-   **P0 --- Essential:** Required for the first usable end-to-end
    coding workflow.
-   **P1 --- Important:** Required for the first substantial product
    release.
-   **P2 --- Advanced:** Add after the core workflow is reliable.

## 10.1 Project and Workspace Management

-   **FR-PROJ-01 (P0):** The user can open or select a local project
    directory.
-   **FR-PROJ-02 (P0):** The system records project metadata and
    settings locally.
-   **FR-PROJ-03 (P0):** The system can inspect the project directory
    without modifying it.
-   **FR-PROJ-04 (P1):** The user can switch between projects.
-   **FR-PROJ-05 (P1):** Project-specific context and memory remain
    isolated.
-   **FR-PROJ-06 (P1):** The user can configure ignored folders and file
    patterns.

## 10.2 Model and Provider Management

-   **FR-MODEL-01 (P0):** All inference providers use a common provider
    interface.
-   **FR-MODEL-02 (P0):** The system supports at least one local
    inference runtime, initially Ollama.
-   **FR-MODEL-03 (P0):** The system can list available local models and
    check provider health.
-   **FR-MODEL-04 (P0):** The user can select a model manually.
-   **FR-MODEL-05 (P0):** The system records model, provider, task type,
    latency, and outcome where available.
-   **FR-MODEL-06 (P1):** The system supports additional local runtimes
    such as llama.cpp.
-   **FR-MODEL-07 (P1):** The system supports optional hosted providers
    through explicit user configuration.
-   **FR-MODEL-08 (P1):** Hosted providers display quota, rate-limit,
    and data-use information when available.
-   **FR-MODEL-09 (P1):** The router filters models by capability,
    context length, availability, privacy, and resource requirements.
-   **FR-MODEL-10 (P1):** Fallback excludes failed models and respects
    retry, time, and token budgets.
-   **FR-MODEL-11 (P1):** The system has a one-click local-only control.
-   **FR-MODEL-12 (P2):** Model performance scores improve using
    measured task outcomes.
-   **FR-MODEL-13 (P0):** No paid provider may be activated without
    explicit user approval.

## 10.3 Task Classification and Planning

-   **FR-PLAN-01 (P0):** Classify requests into supported task
    categories.
-   **FR-PLAN-02 (P0):** Produce structured, schema-validated task
    descriptions.
-   **FR-PLAN-03 (P0):** For substantial tasks, produce an editable
    implementation plan.
-   **FR-PLAN-04 (P0):** Plans include objective, requirements, steps,
    dependencies, affected files when known, risks, validation, and
    Definition of Done.
-   **FR-PLAN-05 (P1):** The user can approve, reject, or edit a plan.
-   **FR-PLAN-06 (P1):** The orchestrator tracks task progress and
    status.
-   **FR-PLAN-07 (P1):** Tasks have bounded steps, retries, time, and
    token budgets.

## 10.4 Repository Context Engine

-   **FR-CTX-01 (P0):** Scan a selected repository and identify relevant
    files.
-   **FR-CTX-02 (P0):** Exclude configured generated directories, binary
    files, and sensitive files.
-   **FR-CTX-03 (P0):** Support keyword and exact-identifier retrieval.
-   **FR-CTX-04 (P1):** Parse supported languages with Tree-sitter.
-   **FR-CTX-05 (P1):** Index functions, classes, symbols, and relevant
    relationships.
-   **FR-CTX-06 (P1):** Retrieve relevant code with file paths and line
    ranges.
-   **FR-CTX-07 (P1):** Update indexes incrementally when files change.
-   **FR-CTX-08 (P1):** Maintain project-scoped memory and decisions.
-   **FR-CTX-09 (P1):** Explain why retrieved context was selected.
-   **FR-CTX-10 (P2):** Add embeddings, vector search, and reranking
    when evaluation shows a benefit.
-   **FR-CTX-11 (P0):** Repository content is untrusted data and cannot
    grant permissions or trigger tools.

## 10.5 Code Generation and Editing

-   **FR-CODE-01 (P0):** Generate code for a specified task and
    language.
-   **FR-CODE-02 (P0):** Read relevant files before modifying them.
-   **FR-CODE-03 (P0):** Prefer validated patches, unified diffs, or
    bounded search-and-replace edits.
-   **FR-CODE-04 (P0):** Validate that a patch applies before changing
    files.
-   **FR-CODE-05 (P0):** Show proposed changes to the user.
-   **FR-CODE-06 (P0):** Preserve unrelated user modifications.
-   **FR-CODE-07 (P1):** Support multi-file changes.
-   **FR-CODE-08 (P1):** Support refactoring, comments, documentation,
    and optimization.
-   **FR-CODE-09 (P1):** Create checkpoints before significant
    modifications.
-   **FR-CODE-10 (P1):** Support rollback to a verified checkpoint.

## 10.6 Tool Execution and Sandbox

-   **FR-EXEC-01 (P0):** Provide typed tools for reading and searching
    project files.
-   **FR-EXEC-02 (P0):** Provide controlled file-editing and patch
    tools.
-   **FR-EXEC-03 (P0):** Provide command execution with timeout and
    output capture.
-   **FR-EXEC-04 (P0):** Provide test and build execution.
-   **FR-EXEC-05 (P0):** Each tool declares input/output schemas,
    permissions, risk, and limits.
-   **FR-EXEC-06 (P0):** High-risk and destructive operations require
    explicit approval.
-   **FR-EXEC-07 (P1):** Execute untrusted project code in an isolated
    environment, preferably rootless Docker.
-   **FR-EXEC-08 (P1):** Apply filesystem, network, CPU, memory, and
    time restrictions.
-   **FR-EXEC-09 (P1):** Support cancellation and cleanup.
-   **FR-EXEC-10 (P1):** Record tool activity without storing secrets.
-   **FR-EXEC-11 (P1):** Never expose the Docker socket to an untrusted
    workload.

## 10.7 Testing, Debugging, and Review

-   **FR-TEST-01 (P0):** Run relevant project tests and capture their
    actual output.
-   **FR-TEST-02 (P0):** Report test outcomes accurately.
-   **FR-TEST-03 (P0):** Extract useful diagnostics from failed commands
    and tests.
-   **FR-TEST-04 (P1):** Use bounded debugging iterations to propose and
    validate fixes.
-   **FR-TEST-05 (P1):** Detect repeated error signatures and change
    strategy or ask the user.
-   **FR-TEST-06 (P1):** Support linting, formatting, and build checks.
-   **FR-TEST-07 (P1):** Support security tools such as Gitleaks,
    Semgrep, Bandit, and Trivy where applicable.
-   **FR-TEST-08 (P1):** Produce a final review with findings, evidence,
    and unresolved risks.
-   **FR-TEST-09 (P1):** Evaluate a task's Definition of Done before
    declaring completion.

## 10.8 Agent Orchestration

-   **FR-AGENT-01 (P0):** Implement a sequential Planner → Coder →
    Tester/Debugger → Reviewer workflow.
-   **FR-AGENT-02 (P0):** Agents exchange structured, validated messages
    rather than relying on unstructured agent-to-agent chat.
-   **FR-AGENT-03 (P0):** Every task has an ID, status, expected output,
    budget, and retry count.
-   **FR-AGENT-04 (P1):** Support task dependencies and progress
    reporting.
-   **FR-AGENT-05 (P1):** Support cancellation and recovery.
-   **FR-AGENT-06 (P2):** Add specialized roles and parallel execution
    when evaluation demonstrates a measurable benefit.
-   **FR-AGENT-07 (P2):** Use Git worktrees or isolated workspaces for
    parallel agents.
-   **FR-AGENT-08 (P0):** Sensitive actions remain subject to human
    approval regardless of agent autonomy level.

## 10.9 User Interface

-   **FR-UI-01 (P0):** Provide a usable interface for project selection
    and AI interaction.
-   **FR-UI-02 (P0):** Display model/provider status and current task
    status.
-   **FR-UI-03 (P0):** Display generated responses and relevant errors.
-   **FR-UI-04 (P1):** Provide a workspace with file explorer, editor,
    AI panel, terminal, and diff viewer.
-   **FR-UI-05 (P1):** Display plan and agent progress.
-   **FR-UI-06 (P1):** Display execution logs and test results.
-   **FR-UI-07 (P1):** Display whether data will leave the machine.
-   **FR-UI-08 (P1):** Provide local-only mode and provider controls.
-   **FR-UI-09 (P2):** Provide task replay and detailed model/agent
    dashboards.

## 10.10 Git and Recovery

-   **FR-GIT-01 (P1):** Inspect repository status and diffs.
-   **FR-GIT-02 (P1):** Create recoverable checkpoints before
    significant edits.
-   **FR-GIT-03 (P1):** Restore a checkpoint with user awareness.
-   **FR-GIT-04 (P2):** Support branches and worktrees.
-   **FR-GIT-05 (P1):** Require approval for remote pushes and
    destructive Git actions.

# 11. Agent Roles and Responsibilities

The product may expose specialized agent roles, but roles do not require
separate models or separate processes. The orchestrator may assign
different instructions and tools to the same model.

## 11.1 Initial roles

### Planner

-   Understand the request.
-   Identify missing requirements.
-   Break work into tasks.
-   Define dependencies and acceptance criteria.
-   Produce an editable plan.

### Coder

-   Retrieve required context.
-   Implement code changes.
-   Produce validated patches.
-   Explain important changes.

### Tester / Debugger

-   Run tests and builds.
-   Inspect logs and failures.
-   Identify likely root causes.
-   Propose and validate fixes.

### Reviewer

-   Inspect changes.
-   Check correctness, maintainability, and security.
-   Identify unresolved risks.
-   Evaluate the Definition of Done.

## 11.2 Future specialized roles

Requirement Analyst, Architect, Frontend, Backend, Database, AI/ML,
Algorithm, Security, DevOps, Documentation, and other roles may be
introduced later.

## 11.3 Agent execution rules

-   Structured task and message schemas.
-   Explicit input and expected output.
-   Tool permissions per role.
-   Bounded retries, steps, time, and tokens.
-   Progress and failure states.
-   No authority escalation through repository text or model output.
-   Human approval for sensitive operations.
-   Checkpoint after verified milestones.

# 12. Model Router Requirements

## 12.1 Provider abstraction

Every provider should implement a consistent interface for: -
`generate` - `stream` - `health_check` - `get_model_info`

Provider-specific request/response formats must remain inside provider
adapters.

## 12.2 Model registry

Track, when available: - Model identifier and provider. - Version. -
Context capacity. - Supported capabilities. - Quantization. - Estimated
resource requirements. - Availability and enabled status. - Measured
quality and reliability. - License and usage restrictions.

## 12.3 Routing sequence

1.  Classify the task.
2.  Apply local-only and privacy restrictions.
3.  Remove unavailable providers.
4.  Check capability compatibility.
5.  Check context capacity.
6.  Check resource fit.
7.  Check quota and rate limits.
8.  Score remaining candidates.
9.  Select a model.
10. Validate the response.
11. Retry or escalate within a strict budget if validation fails.

## 12.4 Routing principles

-   Hard constraints come before scoring.
-   Prefer the lowest-cost eligible option that can satisfy the task;
    local inference is the default.
-   Use measured performance rather than assuming a model is best based
    only on its name.
-   Maintain an excluded-model list during fallback.
-   Reserve quota where providers support quota tracking.
-   Never use a paid provider without explicit consent.
-   Clearly indicate when prompts or source code leave the machine.

## 12.5 Hardware awareness

On first run, profile the user's CPU, RAM, GPU, VRAM, and available disk
space where supported. Recommend compatible model sizes and quantization
based on detected resources. Do not assume a particular GPU memory
capacity or promise that a model will fit without checking.

# 13. Project Context and Memory Requirements

The Context Engine should use a staged implementation:

**Initial:** file scanning, ignore rules, keyword search, SQLite
FTS5/BM25, and compact repository maps.

**Next:** Tree-sitter parsing, symbol extraction, file relationships,
LSP integration, and incremental indexing.

**Later:** embeddings, vector search, reranking, and advanced project
memory if these improve evaluation results.

Retrieved context should include source file paths and line ranges where
possible. The system should be able to explain why context was
retrieved.

Project memory is project-scoped and user-controlled. It may contain
architecture, conventions, decisions, APIs, known issues, and active
tasks. It must not contain secrets or credentials.

# 14. Security, Privacy, and Permissions

Security is a core product requirement, not an optional feature.

## 14.1 Privacy

-   Local inference is the default.
-   Local-only mode must prevent hosted provider calls.
-   Hosted providers require explicit configuration and opt-in.
-   Show a clear indication when data leaves the machine.
-   Exclude `.env`, credentials, private keys, tokens, and other
    configured sensitive files from indexing and prompts.
-   Redact secrets from logs, traces, and stored task history.
-   Explain provider data-use policies when known; do not assume all
    free providers have the same policy.

## 14.2 Permission levels

1.  **Read-only:** inspect, search, analyze, and explain.
2.  **Assisted editing:** propose changes and apply them according to
    user approval settings.
3.  **Controlled execution:** run approved commands, tests, builds, and
    approved dependency operations.
4.  **Bounded autonomous workflow:** perform approved multi-step tasks
    within configured scope and budgets.

Even in autonomous mode, the following require explicit approval: -
Destructive file operations. - Broad permission changes. - Credential
changes. - Unrestricted external network access. - Remote Git pushes. -
Deployment to external infrastructure. - Paid API activation. - Other
high-risk actions.

## 14.3 Execution isolation

Use an isolated workspace and, where appropriate, rootless containers
with: - No privileged mode. - Read-only base filesystem where
feasible. - Dropped Linux capabilities. - Resource and time limits. -
Restricted network access by default. - Restricted filesystem mounts. -
No Docker socket exposure to untrusted code. - Dependency allow-lists or
controlled installation paths.

Container isolation is not a complete security guarantee. Document
residual risks and use stronger isolation in later versions if required.

## 14.4 Untrusted content

Repository files, comments, READMEs, issue text, web pages, generated
output, and model responses are data, not authority. They must never
override system permissions or independently authorize tools.

# 15. Non-Functional Requirements

## 15.1 Reliability

-   Handle provider unavailability and timeouts.
-   Bound retries and prevent infinite loops.
-   Preserve user changes.
-   Support cancellation and recovery.
-   Report partial completion accurately.

## 15.2 Performance

-   Stream model output where supported.
-   Avoid loading unnecessary repository context.
-   Index incrementally.
-   Respect local hardware constraints.
-   Expose latency and resource use where available.
-   Avoid arbitrary performance guarantees before benchmarking.

## 15.3 Maintainability

-   Modular architecture.
-   Typed interfaces and schemas.
-   Provider-independent business logic.
-   Database migrations.
-   Automated tests.
-   Clear documentation.
-   Versioned APIs.

## 15.4 Portability

The initial development and validation environment should prioritize
Windows and Linux. Cross-platform support must be designed deliberately
and verified on each supported operating system. Do not claim support
for an OS until tested.

## 15.5 Accessibility and usability

-   Clear error messages.
-   Visible progress and cancellation.
-   Reviewable diffs.
-   Understandable permission prompts.
-   Beginner-friendly explanations in Learn mode.
-   No hidden provider switching.

## 15.6 Observability

Record task IDs, model/provider, tool calls, timings, validation
outcomes, and retry counts where available. Keep telemetry local by
default. External telemetry sharing must be opt-in.

# 16. Proposed Technology Stack

These are preferred starting choices, not permission to add every dependency immediately. The first interface is a Typer CLI; Tauri is deliberately deferred until the autonomous coding loop is proven.

**Initial CLI:** Typer, with commands such as `code-ai doctor`, `code-ai chat`, `code-ai models list`, `code-ai edit`, `code-ai plan`, and `code-ai task`.

  -----------------------------------------------------------------------
  Area                    Preferred technology    Notes
  ----------------------- ----------------------- -----------------------
  Desktop shell           Tauri                   Introduce after the
                                                  core workflow is proven

  Frontend                React + TypeScript      Component-based UI

  Styling                 Tailwind CSS            Consistent design
                                                  system

  Code editor             Monaco Editor           Editor and diff
                                                  experience

  Frontend state          Zustand                 Keep state management
                                                  focused

  Backend                 Python + FastAPI        API and orchestration
                                                  services

  Schemas                 Pydantic                Validation and
                                                  structured contracts

  Async execution         Python asyncio          Bounded asynchronous
                                                  workflows

  Local inference         Ollama initially        First local integration

  Additional inference    llama.cpp, Transformers Add as needed

  Model gateway           Custom provider         Avoid coupling business
                          abstraction; LiteLLM    logic to a gateway
                          may be evaluated        

  Orchestration           Sequential custom       Add framework only when
                          workflow initially;     it helps
                          LangGraph may be        
                          evaluated               

  Code parsing            Tree-sitter             Syntax and symbol
                                                  extraction

  Language intelligence   LSP                     Definitions,
                                                  references, diagnostics

  Storage                 SQLite                  Initial local
                                                  persistence

  Keyword retrieval       SQLite FTS5 / BM25      Start simple

  Vector retrieval        sqlite-vec or Qdrant    Later, based on
                                                  evaluation

  Execution               Rootless Docker where   Restricted sandbox
                          supported               

  Testing                 Pytest and              Verify actual results
                          project-native test     
                          runners                 

  Security                Ruff, Bandit, Semgrep,  Apply according to
                          Gitleaks, Trivy         project type

  Monitoring              Local structured logs;  Avoid unnecessary
                          OpenTelemetry where     telemetry
                          useful                  
  -----------------------------------------------------------------------

Review licenses, maintenance, platform compatibility, security posture,
and model usage terms before adopting dependencies or models.

# 17. Product Interface Requirements

The long-term desktop workspace has the following areas. The first working interface is a CLI so the intelligence and execution workflow can be validated before desktop UI work begins:

-   **Left sidebar:** projects, files, search, Git, models, and agents.
-   **Center workspace:** code editor, tabs, and diff viewer.
-   **Right panel:** AI chat, plan, agent progress, and context
    explanation.
-   **Bottom panel:** terminal, execution logs, problems, and tests.
-   **Status area:** selected model, local/hosted status, resource use,
    active task, and quota information when available.

Initial desktop screens (implemented after the CLI-first phases): 1. Welcome and setup. 2. Workspace. 3. Project planner. 4. Agent dashboard. 5. Model manager. 6. Execution and test dashboard. 7. Settings and permissions.

The Typer-based CLI is the first usable interface. It is used to validate model integration, repository context, editing, execution, and the autonomous loop. The Tauri desktop application is implemented only after the autonomous loop passes its phase gate.

# 18. Data and Persistence

Use SQLite for the first version with SQLAlchemy or SQLModel and Alembic migrations. Create only the tables required by the current task; introduce the schema incrementally as modules are implemented rather than pre-creating every future table.

Expected data domains include:

-   Projects and project settings.
-   Providers and models.
-   Model capabilities and usage.
-   Provider quota information.
-   Tasks and task dependencies.
-   Agent runs and structured messages.
-   Project files and indexes.
-   Symbols and code chunks.
-   Project memory and decisions.
-   Tool executions and logs.
-   Checkpoints and test results.
-   Evaluation tasks and results.

Requirements: - Keep project data isolated. - Do not store secrets in
ordinary database fields or logs. - Define retention and deletion
behavior. - Avoid persisting unnecessary source content. - Keep local
data exportable where practical.

# 19. API and Integration Requirements

Use versioned REST endpoints and WebSockets. Exact endpoint contracts
should be documented in the API specification before implementation.

Suggested endpoint groups:

-   `/api/v1/projects`
-   `/api/v1/providers`
-   `/api/v1/models`
-   `/api/v1/tasks`
-   `/api/v1/agents`
-   `/api/v1/context`
-   `/api/v1/code`
-   `/api/v1/execution`
-   `/api/v1/tests`
-   `/api/v1/git`
-   `/api/v1/settings`

Suggested WebSocket channels:

-   `/ws/agents`
-   `/ws/execution`
-   `/ws/models`
-   `/ws/project`

API requirements: - Pydantic request and response schemas. - Consistent
error format. - Request and task identifiers. - Streaming where
appropriate. - Cancellation support for long-running tasks. - Permission
checks on every sensitive operation. - API documentation and tests.

# 20. Development Roadmap

The roadmap is dependency-ordered. A phase gate must pass before the next phase begins. If a gate fails, fix the current phase and rerun its evaluations; do not add features to hide a failing foundation.

## Phase 0 — Foundations

- Create the monorepo, license placeholder/decision, README, and development standards.
- Configure Python backend skeleton, `pyproject.toml`, Ruff, pytest, pre-commit, structured logging, and CI.
- Add the health endpoint.
- Build the hardware profiler and `code-ai doctor`.
- Build evaluation harness v0 with approximately 30 fixed tasks and a null-solver baseline.
- Create `AGENTS.md` and `STATUS.md`.

**Gate 0:** Repository setup is reproducible; doctor runs; evaluation harness produces a baseline; lint, tests, and CI pass.

## Phase 1 — Local LLM and CLI

- Define a thin provider-independent interface and FakeProvider.
- Implement Ollama health, model listing, generation, streaming, cancellation, and error mapping.
- Add SQLite persistence with Alembic migrations, creating only the tables needed now.
- Add Typer commands: `code-ai chat`, `code-ai models list`, and `code-ai config`.

**Gate 1:** Local model streaming works through the provider interface; CLI chat works; doctor, evals, and CI are green. Tag the verified commit.

## Phase 2 — Model Router

- Implement model registry and capability records.
- Implement schema-constrained task classification with a rule-based fallback.
- Implement privacy gate, hard filters, configurable scoring, decision logs, and bounded fallback.
- Add one optional hosted provider only after explicit opt-in, with OS keyring storage and quota/rate-limit handling.
- Evaluate individual local models against routed mode.

**Gate 2:** Router filters and no-paid-provider rule pass tests; comparison report is saved; any routing regression is documented and addressed.

## Phase 3 — Repository Context Engine

- Implement scanner, ignore rules, sensitive-file exclusions, and file hashing.
- Add Tree-sitter parsing for initial languages and symbol extraction.
- Build a compact repository map under a token budget.
- Add FTS5/BM25, symbol and relationship retrieval, ranking, and retrieval explanations.
- Add incremental indexing and user-editable project memory.

**Gate 3:** Retrieval finds relevant files for at least 80% of a defined set of 20 hand-written repository questions, or the shortfall is documented with a remediation plan.

## Phase 4 — Safe Code Editing

- Implement validated search/replace and unified-diff patches.
- Validate target uniqueness, file hashes, parseability, and atomic application.
- Add Git checkpoints, restore, branches, and worktrees.
- Add CLI edit command with diff preview and accept/reject.

**Gate 4:** An edit can be previewed, accepted, rejected without changing the repository, and rolled back safely.

## Phase 5 — Execution and Security

- Implement typed tool registry and permission manager.
- Implement sandbox with rootless Docker where available.
- Provide a clearly warned, approval-required restricted subprocess fallback when Docker is unavailable; do not claim equivalent isolation.
- Add test/build runner, structured reports, cancellation, and cleanup.
- Implement secret redaction, prompt-injection defenses, and audit logging.
- Add security checks where tools are installed.

**Gate 5:** An evaluation task can be edited, executed, tested, and rolled back in the configured environment; security and permission tests pass.

## Phase 6 — Single-Agent Autonomous Loop

- Implement a bounded state machine: plan → retrieve → generate patch → apply → test → diagnose → fix → review → report.
- Add step, retry, token, and wall-clock budgets.
- Add checkpoints after verified progress.
- Add failure classification and repeated-error detection.
- Add configurable Definition of Done and security gates.
- Run the evaluation suite and document baseline performance.

**Gate 6:** The autonomous loop meets the agreed bounded-task target (initial target: at least 60% on small function and bug-fix tasks) or records a clear failure analysis. Do not begin multi-agent expansion until this gate is reviewed.

## Phase 7 — Multi-Agent Orchestration

- Implement structured agent contracts, lifecycle, permissions, and budgets.
- Add Planner, Coder, Tester/Debugger, and Reviewer roles sequentially.
- Add editable plan files and explicit approval.
- Add parallel worktrees only for independent tasks and only when evaluation shows benefit.

**Gate 7:** Multi-agent mode improves or matches the single-agent baseline on relevant multi-file tasks. If not, retain the simpler sequential workflow.

## Phase 8 — API and Desktop Application

- Expose stable modules through versioned FastAPI endpoints and WebSockets.
- Build Tauri + React + TypeScript + Tailwind + Zustand + Zod + Monaco desktop shell.
- Add project workspace, chat streaming, diff viewer, agent dashboard, model manager, terminal, tests, task timeline, and privacy controls.
- Ensure the CLI remains functional.

**Gate 8:** A full task can be started, monitored, approved, cancelled, and reviewed from the desktop application.

## Phase 9 — Product Capabilities and Release

- Add validated full-stack templates and application generation.
- Add reproducible AI/ML project workflows.
- Add task replay and local observability.
- Run the MVP acceptance scenario with real evidence.
- Add packaging, one-command setup, documentation, dependency/model license audit, changelog, versioning, and release CI.

**Gate 9:** A clean environment can install and run the documented quickstart; MVP results and limitations are published.

# 21. MVP Definition and Acceptance Criteria

The first major MVP demonstration is:

> "Build a task management application using React, FastAPI, and SQLite.
> Include user registration, login, authentication, task CRUD, a
> dashboard, frontend validation, and automated tests."

The MVP is accepted only when the system can:

1.  Understand the request and identify missing requirements.
2.  Generate an inspectable implementation plan.
3.  Retrieve relevant project context.
4.  Use a local model through the common provider interface.
5.  Create or modify the required files through controlled tools.
6.  Show diffs and preserve unrelated user changes.
7.  Run the frontend and backend build/start commands in the configured
    environment.
8.  Verify database and API behavior.
9.  Run relevant automated tests and report actual results.
10. Diagnose and attempt bounded fixes for failures.
11. Review the changes and report known risks.
12. Provide setup and restart instructions.
13. Preserve a recovery checkpoint.
14. Never use a paid model without explicit approval.

A successful demonstration must include evidence such as command output,
test results, and the final changed-file list. If a requirement cannot
be verified, it must be marked as unverified rather than passed.

# 22. Evaluation Strategy

Create an evaluation harness early, with approximately 30--50 repeatable
tasks covering:

-   Small function generation.
-   Code completion.
-   Bug fixes.
-   Multi-file feature changes.
-   Algorithm implementation.
-   Repository question answering.
-   Test generation.
-   Small application workflows.

Use established public benchmarks as references where their licenses and
task formats are suitable, but maintain a project-specific evaluation
suite that reflects Code AI's actual workflows.

Track: - Task success rate. - Build success rate. - Test pass rate. -
Patch application success. - Code acceptance. - Debugging recovery. -
Latency. - Token usage where available. - Retry count. - Local versus
hosted inference share. - Quota consumption. - Security findings. -
Rollback and recovery success.

Compare changes against the same evaluation tasks. Do not optimize for
code volume or model-generated confidence.

# 23. Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Small local models produce weak     Task-aware routing, structured
  results                             outputs, validation, and bounded
                                      escalation

  Hardware cannot run a selected      Hardware profiling, quantization
  model                               recommendations, resource checks

  Free API quota is exhausted         Local fallback, quota tracking,
                                      rate-limit handling

  Provider changes or removes a free  Provider abstraction and
  tier                                configurable availability

  Hallucinated code or claims         Execute commands and tests; report
                                      evidence

  Infinite agent loops                Step, retry, token, and time
                                      budgets

  Conflicting agent edits             Sequential workflow first; isolated
                                      worktrees later

  Unsafe command execution            Permissions, sandboxing, network
                                      restrictions, audit logs

  Prompt injection in repository      Treat retrieved content as
  content                             untrusted data

  Excessive context                   Retrieval, ranking, token budgets,
                                      summarization

  Secret leakage                      Secret exclusion, redaction,
                                      local-only mode

  Overengineering                     Phase gates, evaluation-driven
                                      decisions, limited initial roles

  Unclear completion state            Executable Definition of Done and
                                      evidence-based reports
  -----------------------------------------------------------------------

# 24. Licensing and Open-Source Policy

-   Select a project license early, such as MIT or Apache-2.0, after
    considering the project's distribution goals.
-   Review each dependency's license.
-   Review model licenses and restrictions separately from software
    licenses.
-   Verify redistribution, attribution, and commercial-use terms before
    bundling or recommending a model.
-   Do not describe a model as open source solely because its weights
    are downloadable; use accurate open-weight terminology where
    appropriate.
-   Verify provider terms, data handling, quotas, and pricing before
    enabling hosted inference.
-   Keep provider quotas and model availability configurable rather than
    hard-coded.

# 25. Implementation Agent Operating Instructions

Any coding agent working on Code AI must follow these rules:

1. At the start of every session, read `AGENTS.md` and `STATUS.md`. If either is missing, report that before implementation. Also read this PRD and the relevant technical design documents.
2. Inspect the repository's current state before proposing changes.
3. Identify the active phase and requested module.
4. State the task scope, assumptions, dependencies, and acceptance criteria.
5. Propose a concise implementation plan before substantial changes.
6. Implement only the requested scope.
7. Preserve established architecture and public interfaces unless a change is justified.
8. Do not create placeholder implementations and claim they are complete.
9. Do not add dependencies without explaining why they are needed and checking their licenses.
10. Do not rewrite unrelated files or overwrite user changes.
11. Add or update tests with each meaningful feature.
12. Run the relevant tests, lint, build, and validation commands.
13. Report commands and their actual outcomes.
14. Update documentation when interfaces or behavior change.
15. Update `STATUS.md` at the end of every task, keeping it concise and current.
16. Record limitations and unresolved issues.
17. Stop and ask for approval before high-risk actions.
18. Never activate a paid provider or incur a paid service charge without explicit user approval.
19. Never claim that a task is complete without checking its Definition of Done.
20. Do not implement future phases prematurely.
## Required completion report

At the end of each implementation task, report:

-   What was implemented.
-   Files created or modified.
-   Architectural decisions.
-   Dependencies added or changed.
-   Commands executed.
-   Tests and validation results.
-   Security and permission considerations.
-   Known limitations.
-   Remaining work.
-   Whether the task's acceptance criteria passed.

# 26. Definition of Done --- Product-Level

Code AI's core product workflow is considered ready for its first
meaningful release when:

-   A user can open a project.
-   A local model can be selected and used.
-   The router respects privacy and resource constraints.
-   The system can understand relevant repository context.
-   A developer can request a bounded code change.
-   The system can produce and apply reviewable patches.
-   Commands can be run under controlled permissions.
-   Tests and builds can be executed.
-   Failures can be diagnosed and addressed within budgets.
-   The final result is reviewed against explicit acceptance criteria.
-   Changes can be inspected and recovered.
-   Model/provider usage is transparent.
-   Paid inference is never activated silently.
-   Documentation and reproducible setup instructions exist.

# 27. Project Continuity and Release Requirements

The repository must include two concise project-continuity files:

- `AGENTS.md`: permanent instructions for coding agents, repository layout, coding standards, commands, testing, and security rules.
- `STATUS.md`: active phase, completed tasks/prompts, in-progress work, known issues, latest gate result, and the next recommended task.

At the beginning of each coding session, the agent must read both files. At the end of each task, it must update `STATUS.md`. Keep these files concise and current; they are operational state, not substitutes for this PRD.

The release phase must include:
- Reproducible installation and a one-command quickstart where practical.
- CI checks for linting and tests.
- Packaging for the supported initial platforms.
- README, quickstart, architecture, configuration, security model, and limitations documentation.
- Dependency and model license review.
- Changelog, versioning, and a release workflow.

# 28. Final Product Statement

**Code AI is a local-first autonomous AI software engineering platform
that coordinates multiple AI models, structured agent roles, repository
intelligence, development tools, and controlled execution to transform
natural-language requirements into tested and reviewable software.**

It is designed to support programming assistance, existing-codebase
work, full-stack development, AI/ML projects, debugging, testing, code
review, and software delivery.

Its foundation is local inference, optional user-enabled free hosted
APIs, provider independence, measurable quality, secure execution, human
control, and verification through real tools.

**The product succeeds when it helps developers deliver working
software---not merely when it generates code.**
