"""
Quick sanity check for the configured OpenAI API key.

Run with:

    source venv/bin/activate
    python tests/test_openai_key_issue.py

If the key is valid and network access is available, the script prints
the short response from the API. Otherwise, it prints the error returned
by OpenAI so you can diagnose credential issues quickly.
"""

import asyncio
import os


async def main() -> None:
    try:
        from openai import OpenAI  # type: ignore
    except ImportError:  # pragma: no cover
        print("openai package is not installed in this environment.")
        return

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("OPENAI_API_KEY is not set. Export it before running this test.")
        return

    client = OpenAI(api_key=api_key)

    try:
        response = await client.responses.create(  # type: ignore[attr-defined]
            model="gpt-5-mini",
            input=[
                {"role": "system", "content": "You are a concise assistant."},
                {"role": "user", "content": "Confirm that the API key is working."},
            ],
            max_output_tokens=40,
        )
    except Exception as exc:  # pragma: no cover - network/credential errors
        print("OpenAI API call failed:")
        print(exc)
        return

    print("OpenAI API call succeeded. Response text:")
    print(response.output_text)


if __name__ == "__main__":
    asyncio.run(main())
