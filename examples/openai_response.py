"""Run with: uv run --env-file .env python examples/openai_response.py"""

from agentic_open_api import AgenticClient


def main() -> None:
    with AgenticClient.from_env() as model:
        response = model.complete(
            [
                {"role": "system", "content": "Answer clearly and briefly."},
                {
                    "role": "user",
                    "content": "In one sentence, what does a NIFTY option expiry date mean?",
                },
            ],
        )
        print(response.choices[0].message.content)
        if response.usage is not None:
            print(f"Total tokens: {response.usage.total_tokens}")


if __name__ == "__main__":
    main()
