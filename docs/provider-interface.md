# LLM Provider Interface

Code AI uses a provider-independent contract so orchestration code can request completions without knowing a provider's protocol, endpoint, or model-specific payload format. Providers are registered explicitly; creating a registry or registering a provider does not activate it or make network requests.

## Implementing a provider

Subclass `BaseLLMProvider` and implement:

- `name`: a stable registry key.
- `generate(request)`: return a validated `GenerationResponse`.
- `stream(request)`: return an async iterator of `StreamChunk` values and release provider resources when iteration ends or is cancelled.
- `health_check()`: return `ProviderHealth`.
- `list_models()` and `get_model_info(model)`: return only known metadata, or raise a typed provider error such as `ModelNotFoundError`.

Use the common `GenerationRequest`, `ChatMessage`, `TokenUsage`, `ModelInfo`, and response schemas. A request may provide either a single `prompt` or `messages`; `to_messages()` normalizes either form and prepends `system_prompt` when present. `model` may be omitted only when that provider has a configured default. `response_format` may be `"json"` or a JSON Schema object when the provider supports structured output. Optional token counts, model capabilities, context length, and local-hosting status should remain `None` when unknown.

Providers may override `aclose()` to release owned resources. The registry calls this method when the application shuts down; its default implementation is a no-op.

Provider errors should contain a safe summary and optional provider/model identifiers. Do not include raw provider responses, API keys, or credential-bearing exception text in error messages or logs.

## Registering and using a provider

```python
import asyncio

from backend.providers import FakeProvider, GenerationRequest, ProviderRegistry


async def main() -> None:
    registry = ProviderRegistry()
    registry.register(FakeProvider(response_text="A deterministic example"))

    provider = registry.get("fake")
    result = await provider.generate(GenerationRequest(model="fake-model", prompt="Say hello"))
    print(result.text)

    async for chunk in provider.stream(GenerationRequest(model="fake-model", prompt="Say hello")):
        print(chunk.text, end="")


asyncio.run(main())
```

In the future, the orchestrator will receive a `BaseLLMProvider` (or obtain one from the registry), build a `GenerationRequest`, and consume the common response or stream. Adding a local runtime or an explicitly enabled hosted adapter should require implementing this contract and registering it—not changing orchestrator logic. This interface does not itself select providers, configure credentials, or enable hosted inference.
