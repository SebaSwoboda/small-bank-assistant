from langgraph.graph import END, START, StateGraph

from small_bank_assistant.nodes_definitions import (
    analyze_intent_node,
    ask_for_clarification_node,
    check_card_node,
    block_card_node,
    generate_response_node,
    intent_clarifications_node,
    request_verification_node,
    route_entry,
    route_request,
    route_verification,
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
    route_entry,
    {
        "analyze_intent": "analyze_intent",
        "verify_pesel": "verify_pesel",
        "end": END,
    },
)

builder.add_conditional_edges(
    "analyze_intent",
    route_request,
    {
        "intent_clarifications": "intent_clarifications",
        "request_verification": "request_verification",
        "ask_for_clarification": "ask_for_clarification",
    },
)

builder.add_conditional_edges(
    "verify_pesel",
    route_verification,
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