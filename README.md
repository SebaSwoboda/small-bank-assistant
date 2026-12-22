# Small Bank Assistant

A prototype of a conversational assistant for card support, built with Python, LangGraph, OpenAI, and Chainlit.

> This project uses mock banking data and APIs for demonstration. It is not connected to a real bank and must not be used with real customer data or transactions.

## Features

- Check the status of a customer's assigned card.
- Block a customer's assigned card.
- Request a PESEL, validate its 11-digit format, and look up the matching customer and assigned card in the mock API before a card operation.
- Use LangGraph to manage conversation flow and verification steps.
- Validate model-proposed tool calls in application code before executing card operations.
- Interact through either a terminal interface or a Chainlit web interface.

## Demo

![Demo of the Small Bank Assistant web interface](docs/images/web-demo.gif)

## Architecture

```mermaid
flowchart TD
    U[User] --> I[CLI or Chainlit]
    I --> G[LangGraph workflow]
    G --> L[OpenAI intent analysis<br/>tool-call proposal]
    L --> V[Application validates intent and tool call]
    V --> P[PESEL format check and customer lookup<br/>MockAPI]
    P --> C[Resolve customer's assigned card]
    C --> A[Card status lookup or blocking<br/>MockAPI]
    A --> R[OpenAI response generation<br/>with application fallback]
    R --> I
```

The LLM proposes an intent; application code validates it and controls verification and card operations. Unsupported requests, failed lookups, and API errors follow clarification or controlled-response paths. PESEL validation checks its 11-digit format, not the checksum or the user's real-world identity.

## Data and Integrations

- The OpenAI API is used for intent analysis and response generation.
- The application retrieves customer and card data from an external MockAPI service. Card blocking updates the mock card record through that API.
- The files in `mock_data/` contain local sample customer and card data for reference and manual testing. The application does not load these files automatically; it uses the external MockAPI endpoints.

## Getting Started

### Prerequisites

- Python 3.12.3 (tested)
- An OpenAI API key
- Internet access to the OpenAI API and the mock API

### Clone the repository

```bash
git clone https://github.com/SebaSwoboda/small-bank-assistant
cd small-bank-assistant
```

### Create and activate a virtual environment

**Windows (PowerShell):**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux:**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Configure the OpenAI API key

Copy `.env.example` to `.env` and set your `OPENAI_API_KEY` in `.env`.

**PowerShell:**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux:**

```bash
cp .env.example .env
```

### Run the application

```bash
python -m small_bank_assistant terminal
```

To start the Chainlit web interface:

```bash
python -m small_bank_assistant web
```

## Project Structure

```text
.
├── mock_data/                 # Local sample data for reference and manual testing
├── scripts/
│   └── llm_connection_check.py
├── small_bank_assistant/
│   ├── prompts/
│   │   └── intent_recognition.py
│   ├── __main__.py            # Command-line entry point
│   ├── chainlit_app.py        # Chainlit web interface
│   ├── cli.py                 # Terminal interface
│   ├── functions.py           # Shared helper functions
│   ├── graph.py               # LangGraph construction
│   ├── llm.py                 # OpenAI API integration
│   ├── state.py               # Shared workflow state
│   ├── tools.py               # Tool definitions and mock API operations
│   └── workflow_nodes.py      # Workflow nodes and routing
├── .env.example               # Environment variable template
└── requirements.txt           # Python dependencies
```

## Diagnostics

No automated test suite is currently included.

To check connectivity to the configured OpenAI API, run:

```bash
python scripts/llm_connection_check.py
```

## Limitations and Security

- PESEL handling validates the 11-digit format and looks up a matching record in the demo API. It does not check the PESEL checksum or provide real identity verification.
- Customer and card operations use an external MockAPI service; they are not connected to a real enterprise system.
- User requests are processed by the OpenAI API. Do not enter real PESEL numbers, customer data, or other sensitive information.