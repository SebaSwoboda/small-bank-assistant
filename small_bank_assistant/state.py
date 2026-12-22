"""
Define the typed state shared by the LangGraph workflow.

CardState captures workflow inputs, intermediate results, and conversation data.
"""

from openai.types.chat import ChatCompletionMessageParam
from typing_extensions import NotRequired, TypedDict


# Shared state for card-status requests and customer verification
class CardState(TypedDict):
    question: NotRequired[str]
    card_id: NotRequired[str]
    status: NotRequired[str]
    response: NotRequired[str]
    tool_call_id: NotRequired[str]
    messages: NotRequired[list[ChatCompletionMessageParam]]
    history: NotRequired[list[ChatCompletionMessageParam]]
    intent: NotRequired[str]
    phase: NotRequired[str]
    invalid_intent_attempts: NotRequired[int]
    verification_failures: NotRequired[int]
    pesel: NotRequired[str]
    verified: NotRequired[bool]