"""
Provide the application's integration with the OpenAI chat completions API.

Loads credentials from environment configuration and supports requests with
optional tool definitions.
"""

import os
from openai import OpenAI, api_key
from pathlib import Path
from dotenv import load_dotenv
from openai.types.chat import (
    ChatCompletionMessage,
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)


# Send messages to OpenAI with optional tools and return the first response message
def send_LLM_Request(
    messages: list[ChatCompletionMessageParam],
    tools: list[ChatCompletionToolParam] | None = None,
    ) -> ChatCompletionMessage:

    load_dotenv(Path(__file__).resolve().parent.parent / ".env", interpolate=False)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing.")

    with OpenAI(
        api_key=api_key,
        timeout=20.0,
        max_retries=0,
    ) as client:
        if tools:
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=tools,
                tool_choice="auto",
                parallel_tool_calls=False,
                max_completion_tokens=256,
            )
        else:
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                max_completion_tokens=256,
            )

    if not completion.choices:
        raise ValueError("LLM returned no message.")

    return completion.choices[0].message


# Deprecated function for sending LLM requests with system and user prompts separately
# def send_LLM_Request_OLD(system_prompt: str, user_prompt: str) -> str:
#     message = send_LLM_Message([
#         {"role": "system", "content": system_prompt},
#         {"role": "user", "content": user_prompt},
#     ])
#     text = (message.content or "").strip()
#     if not text:
#         raise ValueError("LLM returned no text.")
#     return text