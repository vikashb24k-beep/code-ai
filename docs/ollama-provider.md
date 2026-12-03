# Ollama Provider

Ollama runs LLMs on the user's machine and exposes a local HTTP API. Code AI's `OllamaProvider` implements the shared provider contract; application code can use `BaseLLMProvider` or `ProviderRegistry` without depending on Ollama-specific request and response formats.

## Install and start Ollama

Install Ollama using the instructions at [ollama.com](https://ollama.com/). Start it using the Ollama application or run its server command:

```powershell
ollama serve
```

The default server address is `http://localhost:11434`. Code AI does not install Ollama, start its process, download models, or fall back to a hosted provider.

## List installed models

```powershell
ollama list
```

Only models already installed in Ollama can be selected. To download a model, use Ollama's own documented commands after making that choice; Code AI never downloads one automatically.

## Configure Code AI

Settings use the `CODE_AI_` environment prefix and can also be supplied when constructing `Settings`:

| Variable | Default | Description |
| --- | --- | --- |
| `CODE_AI_OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL; must be HTTP(S) and contain no embedded credentials |
| `CODE_AI_OLLAMA_CONNECTION_TIMEOUT_SECONDS` | `5.0` | Connect and short API request timeout |
| `CODE_AI_OLLAMA_GENERATION_TIMEOUT_SECONDS` | `120.0` | Generation and streaming timeout |
| `CODE_AI_OLLAMA_DEFAULT_TEMPERATURE` | `0.7` | Temperature when a request does not override it |
| `CODE_AI_OLLAMA_DEFAULT_MAX_TOKENS` | unset | Optional `num_predict` limit |
| `CODE_AI_OLLAMA_DEFAULT_MODEL` | unset | Optional default model; otherwise specify the model in the request |

Example PowerShell configuration:

```powershell
$env:CODE_AI_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
$env:CODE_AI_OLLAMA_DEFAULT_MODEL = "an-installed-model"
```

The model identifier must match an entry returned by `ollama list`. The Ollama adapter is registered during application construction without contacting the server; a health check, model listing, or generation request contacts the configured URL only when explicitly invoked.

## Test and use the integration

Run the mocked integration tests without an Ollama installation or server:

```powershell
.\.venv\Scripts\python.exe -m pytest -v backend\tests\test_ollama_provider.py
```

For an explicitly enabled live check against a local Ollama server, configure
the endpoint and an installed model, then run only the integration-marked test:

```powershell
$env:CODE_AI_OLLAMA_BASE_URL = "http://127.0.0.1:11434"
$env:CODE_AI_OLLAMA_DEFAULT_MODEL = "deepseek-r1:8b"
$env:CODE_AI_RUN_OLLAMA_INTEGRATION = "1"
.\.venv\Scripts\python.exe -m pytest -v -m integration backend\tests\test_ollama_provider.py
```

The test is skipped by default and makes no network request unless
`CODE_AI_RUN_OLLAMA_INTEGRATION=1` is set. It checks that the configured model
is installed and that streamed response content completes; the adapter keeps
Ollama's separate `thinking` field out of user-visible response text.

`OllamaProvider` implements `generate`, `stream`, `health_check`, `list_models`, and `get_model_info`. A caller may use the registry populated by `create_app()`:

```python
from backend.providers import GenerationRequest

provider = app.state.provider_registry.get("ollama")
models = await provider.list_models()
result = await provider.generate(
    GenerationRequest(model=models[0].id, prompt="Explain a Python decorator.")
)
```

For Ollama structured output, set `response_format="json"` or provide a JSON Schema object on `GenerationRequest`. The adapter forwards it as Ollama's chat `format` option for both complete and streamed chat.

When a provider owns its HTTP client, application shutdown closes it. Injected clients remain owned by the caller.

## Troubleshooting

- **Ollama unavailable / connection refused:** start Ollama and verify the configured base URL. `health_check()` returns `available=False`; it does not start the service.
- **Request timed out:** verify the server is responsive or increase the relevant connection/generation timeout.
- **Model not found:** run `ollama list` and use the exact installed model name. Code AI does not pull missing models.
- **Malformed API response:** verify the configured endpoint is an Ollama server compatible with its `/api/tags`, `/api/show`, and `/api/chat` endpoints.

Prompts and model responses are not logged by this adapter. Treat all generated text as untrusted content; this provider does not grant tool permissions or interpret output as authorization.
