import os
import ssl
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlunsplit

from dotenv import load_dotenv
from openai import AzureOpenAI, DefaultHttpxClient
from openai.types.chat import (
    ChatCompletionMessage,
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)


# Send messages to Azure OpenAI with optional tools and return the first response message
def send_LLM_Request(
    messages: list[ChatCompletionMessageParam],
    tools: list[ChatCompletionToolParam] | None = None,
) -> ChatCompletionMessage:

    load_dotenv(Path(__file__).resolve().parent.parent / ".env", interpolate=False)

    names = (
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_DEPLOYMENT",
    )

    config = {name: os.getenv(name, "").strip() for name in names}

    address = urlsplit(config["AZURE_OPENAI_ENDPOINT"])
    resource_endpoint = urlunsplit(
        (address.scheme, address.netloc, "", "", "")
    )
    api_version = parse_qs(address.query)["api-version"][0]

    with AzureOpenAI(
        api_key=config["AZURE_OPENAI_API_KEY"],
        azure_endpoint=resource_endpoint,
        azure_deployment=config["AZURE_OPENAI_DEPLOYMENT"],
        api_version=api_version,
        timeout=20.0,
        max_retries=0,
        http_client=DefaultHttpxClient(
            verify=ssl.create_default_context()
        ),
    ) as client:

        if tools:
            completion = client.chat.completions.create(
                model=config["AZURE_OPENAI_DEPLOYMENT"],
                messages=messages,
                tools=tools,
                tool_choice="auto",
                parallel_tool_calls=False,
                max_completion_tokens=256,
            )
        else:
            completion = client.chat.completions.create(
                model=config["AZURE_OPENAI_DEPLOYMENT"],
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