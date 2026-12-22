"""
Provide the Chainlit web interface.

Manages chat sessions and delegates incoming messages to the LangGraph workflow.
"""

import chainlit as cl

from small_bank_assistant.graph import graph
from small_bank_assistant.state import CardState


@cl.on_chat_start
async def on_chat_start() -> None:
    state: CardState = {
        "phase": "analyze_request",
        "invalid_intent_attempts": 0,
        "verification_failures": 0,
        "verified": False,
        "history": [],
    }
    cl.user_session.set("card_state", state)

    await cl.Message(
        content="Hi, I am Seb your banking assistant. How can I help you?"
    ).send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    state: CardState = cl.user_session.get("card_state")
    question = message.content.strip()
    input_phase = state.get("phase")

    if input_phase == "finished":
        await cl.Message(
            content="This conversation has ended. Please start a new chat."
        ).send()
        return

    if input_phase == "awaiting_pesel":
        graph_input = {**state, "pesel": question}
    else:
        graph_input = {**state, "question": question}

    state = await cl.make_async(graph.invoke)(graph_input)

    history = state.get("history", [])
    if input_phase != "awaiting_pesel" and question:
        history = [*history, {"role": "user", "content": question}]

    if question or input_phase == "awaiting_pesel":
        state["history"] = [
            *history,
            {"role": "assistant", "content": state["response"]},
        ]

    cl.user_session.set("card_state", state)
    await cl.Message(content=state["response"]).send()