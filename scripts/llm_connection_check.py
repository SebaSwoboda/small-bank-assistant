"""
Check connectivity to the configured OpenAI API.

Sends a minimal chat completion request and exits with a diagnostic status code.
"""

import sys
from pathlib import Path

from openai import APIConnectionError, APIStatusError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from small_bank_assistant.llm import send_LLM_Request


# Check the LLM connection and return an exit code with a diagnostic message
def main() -> int:
    try:
        message = send_LLM_Request(
            [
                {
                    "role": "system",
                    "content": "You are a helpful assistant. Keep your answer brief.",
                },
                {"role": "user", "content": "Reply with exactly: OK"},
            ]
        )
    except APIConnectionError:
        print("Connection failed or timed out. Check network, VPN, endpoint and TLS.")
        return 1

    except APIStatusError as error:
        print(
            f"API request failed: HTTP {error.status_code}. Error details are hidden."
        )
        if error.code in (
            "DeploymentNotFound",
            "ResourceNotFound",
            "model_not_found",
        ):
            print(f"Error code: {error.code}")
        return 1

    except ValueError:
        print(
            "API responded, but returned no text. Check the model and token limit."
        )
        return 1

    response = (message.content or "").strip()
    if not response:
        print("API responded, but returned no text. Check the model and token limit.")
        return 1

    print("LLM connection OK.")
    print(response)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())