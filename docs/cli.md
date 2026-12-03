# Code AI CLI

The CLI currently provides hardware diagnostics, evaluation commands, local
Ollama model discovery, streaming chat, and user-scoped configuration. It does
not download models, start Ollama, or activate hosted providers.

## Setup

Install Ollama separately and pull a model you intend to use. Code AI never
downloads a model automatically. Before the first chat, apply the database
migration required by P6 usage logging:

```powershell
python -m alembic upgrade head
```

The migration command is safe to repeat and does not reset existing data.
Chat reports a clear migration instruction if the usage database is not
initialized.

## Commands

```text
code-ai doctor
code-ai models list
code-ai chat [--model MODEL]
code-ai config
code-ai config set SETTING VALUE
```

`code-ai models list` queries the configured Ollama server and lists models
already installed there. `code-ai chat` checks installed models, uses the
configured default model when available, and otherwise prompts for a model if
more than one is installed. `--model` selects an installed model directly.
Enter `/exit` or `/quit` to end the conversation. Ctrl+C cancels the active
stream and exits; usage logging records the cancellation.

The chat keeps message history in memory for the active session. Prompts and
responses are sent to the configured Ollama endpoint and are not written to the
usage database. Do not configure a hosted endpoint unless you explicitly want
to send data there.

## User configuration

Configuration is stored outside the repository:

- Windows: `%APPDATA%\code-ai\config.env`
- macOS: `~/Library/Application Support/code-ai/config.env`
- Linux: `$XDG_CONFIG_HOME/code-ai/config.env`, or
  `~/.config/code-ai/config.env`

Show effective, non-secret settings:

```powershell
code-ai config
```

Set supported options:

```powershell
code-ai config set ollama-base-url http://localhost:11434
code-ai config set default-model qwen2.5-coder:7b
code-ai config set temperature 0.2
code-ai config set max-tokens 4096
```

Other supported settings are `connection-timeout` and `generation-timeout`.
The base URL validator rejects embedded credentials and query parameters.
Environment variables using the `CODE_AI_` prefix override the user config;
the project `.env` file is also read. Never put credentials in the user config.

On Windows where application control blocks installed executable shims, run
the module entrypoint instead:

```powershell
.\.venv\Scripts\python.exe -m backend.cli models list
.\.venv\Scripts\python.exe -m backend.cli chat --model qwen2.5-coder:7b
.\.venv\Scripts\python.exe -m backend.cli config
```
