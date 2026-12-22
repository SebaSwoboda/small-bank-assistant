"""
LangGraph node and routing functions for the banking assistant workflow.

Coordinates intent handling, customer verification, card operations, and
response generation while delegating model and API calls to other modules.
"""

import json

from openai import APIError
from openai.types.chat import ChatCompletionMessageParam

from small_bank_assistant.llm import send_LLM_Request
from small_bank_assistant.prompts.intent_recognition import (
    PROMPT_INTENT_RECOGNITION,
)
from small_bank_assistant.state import CardState
from small_bank_assistant.tools import (
    BLOCK_CARD_TOOL,
    CARD_STATUS_TOOL,
    check_card_status,
    block_card,
    validate_and_check_pesel,
)

INTENTS_REQUIRING_VERIFICATION = {"check_card_status", "block_card"}
INTENTS_NOT_REQUIRING_VERIFICATION: set[str] = set()
SUPPORTED_INTENTS = (INTENTS_REQUIRING_VERIFICATION | INTENTS_NOT_REQUIRING_VERIFICATION)
INTENT_TO_NODE = {
    "check_card_status": "check_card",
    "block_card": "block_card",
}

INTENT_CLARIFICATION = (
    "I can currently check card statuses or block your card. "
    "Please tell me if you would like to check your card status or block your card."
)

MAX_INVALID_INTENTS = 2
MAX_VERIFICATION_FAILURES = 2


# Node function for identifying card-status intent and validating the proposed tool call
def analyze_intent_node(state: CardState) -> CardState:
    update: CardState = {
        "intent": "retry",
        "status": "",
        "tool_call_id": "",
        "messages": [],
    }

    if not state["question"].strip():
        return {**update, "response": "Please enter your question."}

    messages: list[ChatCompletionMessageParam] = [
        {
            "role": "system",
            "content": PROMPT_INTENT_RECOGNITION,
        },
        {
            "role": "user", 
            "content": state["question"]
        }
    ]

    try:
        message = send_LLM_Request(messages, [BLOCK_CARD_TOOL, CARD_STATUS_TOOL])
    except (APIError, ValueError):
        return {**update, "response": "LLM unavailable. Please try again later."}

    if not message.tool_calls:
        return {**update, "intent": "unsupported"}

    if len(message.tool_calls) != 1:
        return {**update, "response": "Please ask about one card at a time."}

    tool_call = message.tool_calls[0]

    if tool_call.function.name not in SUPPORTED_INTENTS:
        return {
            **update,
            "response": "Unexpected tool. Please repeat your request.",
        }

    try:
        arguments = json.loads(tool_call.function.arguments)
    except json.JSONDecodeError:
        return {
            **update,
            "response": "Invalid tool arguments. Please repeat your request.",
        }

    if not isinstance(arguments, dict) or arguments:
        return {
            **update,
            "response": "Invalid tool arguments. Please repeat your request.",
        }

    return {
        **update,
        "intent": tool_call.function.name,
        "tool_call_id": tool_call.id,
        "invalid_intent_attempts": 0,
        "messages": [
            *messages,
            {
                "role": "assistant",
                "content": message.content,
                "tool_calls": [
                    {
                        "id": tool_call.id,
                        "type": "function",
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": tool_call.function.arguments,
                        },
                    },
                ],
            },
        ],
    }


# Node function for clarifying unsupported requests and enforcing the attempt limit
def intent_clarifications_node(state: CardState) -> CardState:
    attempts = state.get("invalid_intent_attempts", 0) + 1
    response = INTENT_CLARIFICATION
    phase = "analyze_request"

    if attempts >= MAX_INVALID_INTENTS:
        response = (
            "Two unsupported requests were received. "
            "I'm closing the conversation."
        )
        phase = "finished"

    return {
        "invalid_intent_attempts": attempts,
        "response": response,
        "phase": phase,
    }


# Node function for requesting a PESEL number before the card lookup
def request_verification_node(state: CardState) -> CardState:
    return {
        "phase": "awaiting_pesel",
        "response": (
            "To fulfill your request, I need to verify your identity. "
            "Please enter your PESEL number. "
        ),
    }


# Node function for resolving the customer's assigned card and limiting verification retries
def verify_pesel_node(state: CardState) -> CardState:
    clients = validate_and_check_pesel(state.get("pesel", ""))

    if clients:
        card_id = clients[0].get("cardID") if len(clients) == 1 else None

        if not isinstance(card_id, str) or not card_id.strip():
            return {
                "verified": False,
                "card_id": "",
                "pesel": "",
                "phase": "finished",
                "response": (
                    "Unable to determine the card assigned to this customer. "
                    "The conversation is now closed."
                ),
            }

        return {
            "verified": True,
            "card_id": card_id,
            "pesel": "",
            "verification_failures": 0,
            "response": "",
        }

    failures = state.get("verification_failures", 0) + 1

    if failures >= MAX_VERIFICATION_FAILURES:
        return {
            "verified": False,
            "card_id": "",
            "pesel": "",
            "verification_failures": failures,
            "phase": "finished",
            "response": (
                "Verification failed after two attempts. "
                "The conversation is now closed."
            ),
        }

    return {
        "verified": False,
        "card_id": "",
        "pesel": "",
        "verification_failures": failures,
        "phase": "awaiting_pesel",
        "response": (
            "Verification failed. Please enter your PESEL again. "
            "One attempt remains."
        ),
    }


# Node function for checking card status
def check_card_node(state: CardState) -> CardState:
    result = check_card_status(state["card_id"])

    return {
        "status": result["status"],
        "messages": [
            *state["messages"],
            {
                "role": "tool",
                "tool_call_id": state["tool_call_id"],
                "content": json.dumps(result),
            },
        ],
    }

# Node function for blocking a card
def block_card_node(state: CardState) -> CardState:
    result = block_card(state["card_id"])

    return {
        "status": result["status"],
        "messages": [
            *state["messages"],
            {
                "role": "tool",
                "tool_call_id": state["tool_call_id"],
                "content": json.dumps(result),
            },
        ],
    }


# Node function for generating the final response with lookup and LLM failure handling
def generate_response_node(state: CardState) -> CardState:
    card_id = state["card_id"]
    status = state["status"]

    if status == "not_found":
        response = f"No card was found for ID {card_id}."

    elif status == "unavailable":
        response = "Card unavailable. Please try again later."

    else:
        try:
            message = send_LLM_Request(state["messages"])
            response = (message.content or "").strip()

            if not response or message.tool_calls:
                raise ValueError("LLM returned no final text.")

        except (APIError, ValueError):
            response = (
                f"Card {card_id} has status: {status}. "
                "LLM response unavailable."
            )

    successful_status_lookup = (
        state.get("intent") == "check_card_status"
        and status in {"active", "blocked", "expired"}
    )
    successful_card_block = (
        state.get("intent") == "block_card" and status == "blocked"
    )

    if successful_status_lookup or successful_card_block:
        response = f"{response} What else Can I help you with?"
        phase = "analyze_request"
    else:
        phase = "finished"

    return {"response": response, "phase": phase}


# Node function for returning a request clarification or retry message
def ask_for_clarification_node(state: CardState) -> dict[str, str]:
    return {
        "response": state.get(
            "response",
            "Please repeat your request.",
        )
    }


# Select the next node based on the analyzed request intent
def route_after_intent_analysis(state: CardState) -> str:
    intent = state.get("intent")
    if intent == "unsupported":
        return "intent_clarifications"

    if intent is None or intent not in SUPPORTED_INTENTS:
        return "ask_for_clarification"

    if intent in INTENTS_REQUIRING_VERIFICATION and not state.get("verified", False):
        return "request_verification"

    # Skip verification if the intent does not require it or if the customer is already verified
    return INTENT_TO_NODE.get(intent, "ask_for_clarification")


# Select the graph entry point based on the current conversation phase
def route_by_conversation_phase(state: CardState) -> str:
    if state.get("phase") == "finished":
        return "end"

    if state.get("phase") == "awaiting_pesel":
        return "verify_pesel"

    return "analyze_intent"


# Continue to the card lookup only after successful customer verification
def route_after_pesel_verification(state: CardState) -> str:
    if not state.get("verified", False):
        return "end"

    if state.get("intent") == "block_card":
        return "block_card" 
    elif state.get("intent") == "check_card_status":
        return "check_card"
    else:
        return "end"