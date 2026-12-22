"""
Build and compile the LangGraph workflow.

Registers workflow nodes and their transitions using the shared CardState schema.
"""

from langgraph.graph import END, START, StateGraph

from small_bank_assistant.workflow_nodes import (
    analyze_intent_node,
    ask_for_clarification_node,
    check_card_node,
    block_card_node,
    generate_response_node,
    intent_clarifications_node,
    request_verification_node,
    route_after_intent_analysis,
    route_after_pesel_verification,
    route_by_conversation_phase,
    verify_pesel_node,
)
from small_bank_assistant.state import CardState


builder = StateGraph(CardState)
builder.add_node("analyze_intent", analyze_intent_node)
builder.add_node("check_card", check_card_node)
builder.add_node("block_card", block_card_node)
builder.add_node("generate_response", generate_response_node)
builder.add_node("ask_for_clarification", ask_for_clarification_node)
builder.add_node("intent_clarifications", intent_clarifications_node)
builder.add_node("request_verification", request_verification_node)
builder.add_node("verify_pesel", verify_pesel_node)

builder.add_conditional_edges(
    START,
    route_by_conversation_phase,
    {
        "analyze_intent": "analyze_intent",
        "verify_pesel": "verify_pesel",
        "end": END,
    },
)

builder.add_conditional_edges(
    "analyze_intent",
    route_after_intent_analysis,
    {
        # Intent not supported
        "ask_for_clarification": "ask_for_clarification",
        "intent_clarifications": "intent_clarifications",
        # Intent supported | User not verified
        "request_verification": "request_verification",
        # Intent not supported | User verified
        "check_card": "check_card",
        "block_card": "block_card",
    },
)

builder.add_conditional_edges(
    "verify_pesel",
    route_after_pesel_verification,
    {
        "check_card": "check_card",
        "block_card": "block_card",
        "end": END,
    },
)

builder.add_edge("check_card", "generate_response")
builder.add_edge("block_card", "generate_response")
builder.add_edge("generate_response", END)
builder.add_edge("ask_for_clarification", END)
builder.add_edge("intent_clarifications", END)
builder.add_edge("request_verification", END)

graph = builder.compile()