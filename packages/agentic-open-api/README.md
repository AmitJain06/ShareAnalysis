# agentic-open-api

An independently installable sync and async Python client for providers that
implement the OpenAI-compatible **Chat Completions** API. Gemini is configured
as the current provider. The library wraps the official `openai` Python SDK and
has no dependency on FastAPI or the API application.

Gemini's OpenAI-compatible endpoint currently supports Chat Completions. The
OpenAI Responses API is not supported by that endpoint, so this package uses
Chat Completions for provider portability. [Google's compatibility guide](https://ai.google.dev/gemini-api/docs/openai)
documents the supported endpoint and request format.

## Install

From this repository, uv installs the package as a workspace dependency:

```powershell
uv sync --locked
```

From another project, add the local library:

```powershell
uv add D:/share_market/packages/agentic-open-api
```

Or build a wheel from this repository:

```powershell
uv build --package agentic-open-api
```

## Environment configuration

The package reads these provider-neutral settings:

| Variable | Gemini setting | Purpose |
| --- | --- | --- |
| `AGENTIC_PROVIDER` | `gemini` | Selects provider defaults |
| `AGENTIC_API_KEY` | Your Gemini API key | Authentication |
| `AGENTIC_BASE_URL` | `https://generativelanguage.googleapis.com/v1beta/openai/` | OpenAI-compatible endpoint |
| `AGENTIC_MODEL` | Gemini default (or your selected model) | Model name |

Gemini's base URL and model have defaults when `AGENTIC_PROVIDER=gemini`; the
API key must be set. Set `AGENTIC_MODEL` to select a specific Gemini model. For OpenAI-compatible providers, set `AGENTIC_PROVIDER`,
`AGENTIC_API_KEY`, `AGENTIC_BASE_URL`, and `AGENTIC_MODEL`. Set
`AGENTIC_PROVIDER=openai` to use the official OpenAI endpoint and key.

The client loads the nearest `.env` file from the current working directory
when settings are read. Existing process environment variables take precedence.
You can also use `uv run --env-file .env` to start a process with those values.
Never commit real API keys.

## Synchronous use

```python
from agentic_open_api import AgenticClient

with AgenticClient.from_env() as model:
    answer = model.ask(
        "Summarize this share price movement: close rose 2% today.",
        instructions="Give a short, factual summary.",
    )
    print(answer)
```

For the full response object, including usage:

```python
completion = model.complete([
    {"role": "system", "content": "Answer briefly."},
    {"role": "user", "content": "What is open interest?"},
])
print(completion.usage)
print(completion.choices[0].message.content)
```

## Asynchronous use

```python
from agentic_open_api import AsyncAgenticClient

async with AsyncAgenticClient.from_env() as model:
    answer = await model.ask("What does NIFTY 50 represent?")
```

`complete()` accepts OpenAI-format chat messages and returns the official SDK
`ChatCompletion` object. Additional compatible request options such as
`temperature`, `max_tokens`, `tools`, and `response_format` can be passed as
keyword arguments. Provider support varies; consult the selected provider's
compatibility documentation.

You can inject a configured `OpenAI` or `AsyncOpenAI` SDK client with `client=`.
The constructors also accept `api_key`, `base_url`, `model`, `provider`,
`timeout`, and `max_retries` directly. The initial `AgenticOpenAI` names remain
available as aliases; prefer the provider-neutral `AgenticClient` names.
