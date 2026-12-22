"""
Provide the interactive terminal interface.

Maintains conversation state and sends user input to the LangGraph workflow.
"""

from small_bank_assistant.graph import graph
from small_bank_assistant.state import CardState


def run_terminal() -> None:
    print("Hi, I am Seb your banking assistant. How can I help you?")

    state: CardState = {
        "phase": "analyze_request",
        "invalid_intent_attempts": 0,
        "verification_failures": 0,
        "verified": False,
        "history": [],
    }

    while True:
        input_phase = state.get("phase")

        try:
            prompt = "PESEL> " if input_phase == "awaiting_pesel" else "You: "
            question = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if question.lower() == "quit":
            break

        if input_phase == "awaiting_pesel":
            state = graph.invoke({**state, "pesel": question})
        else:
            state = graph.invoke({**state, "question": question})

        print(state["response"])

        history = state.get("history", [])

        if input_phase != "awaiting_pesel" and question:
            history = [*history, {"role": "user", "content": question}]

        if question or input_phase == "awaiting_pesel":
            state["history"] = [
                *history,
                {"role": "assistant", "content": state["response"]},
            ]

        if state["phase"] == "finished":
            print("Thank you for contacting us. Have a great day!")
            break