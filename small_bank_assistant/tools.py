"""
Define LLM tool schemas and implement their backing banking operations.

Includes card status and blocking operations, plus PESEL-based customer lookup.
"""

from openai.types.chat import ChatCompletionToolParam
from small_bank_assistant.functions import normalize_and_validate_pesel

import requests


# FETCH CARD STATUS TOOL

## Card Status Tool Definition (send to LLM)
CARD_STATUS_TOOL: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "check_card_status",
        "description": (
            "Look up a card in the API using its exact card ID. Return an object with "
            "card_id and status. Status is active, blocked, expired, not_found (no matching "
            "card), or unavailable (failed lookup or invalid response). Read-only: does not "
            "block, activate, or otherwise change the card."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "string",
                    "description": (
                        "Exact card ID from the verified "
                        "customer's cardID field. Do not invent or alter it."
                    ),
                },
            },
            "required": ["card_id"],
            "additionalProperties": False,
        },
    },
}


## Card Status Tool Implementation (called by the graph)
def check_card_status(card_id: str) -> dict[str, str]:
    """Return a card status for the given card ID"""

    unavailable = {
        "card_id": card_id,
        "status": "unavailable",
    }

    try:
        apiResponse = requests.get(
            "https://6b18510f024dcaf4a4c1438a.mockapi.io/demoApp/api/CardsList",
            params={"cardID": card_id},
            timeout=10,
        )

        if apiResponse.status_code == 404:
            return {
                "card_id": card_id,
                "status": "not_found",
            }

        if not apiResponse.ok:
            return unavailable

        cardData = apiResponse.json()

    except (requests.exceptions.RequestException, ValueError):
        return unavailable

    if not isinstance(cardData, list) or not all(
        isinstance(client, dict) for client in cardData
    ):
        return unavailable

    matching_card = next(
        (card for card in cardData if card.get("cardID") == card_id),
        None,
    )

    if matching_card is None:
        return {
            "card_id": card_id,
            "status": "not_found",
        }

    status = matching_card.get("status")

    if status not in ("active", "blocked", "expired"):
        return unavailable

    return {
        "card_id": card_id,
        "status": status,
    }


# BLOCK CARD TOOL

## Block Card Tool Definition (send to LLM)
BLOCK_CARD_TOOL: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "block_card",
        "description": (
            "Set the status of the card with the exact card ID to blocked. "
            "Return card_id and status: blocked, not_found, or unavailable."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "card_id": {
                    "type": "string",
                    "description": "Exact card ID to block.",
                },
            },
            "required": ["card_id"],
            "additionalProperties": False,
        },
    },
}

## Block Card Tool Implementation (called by the graph)
def block_card(card_id: str) -> dict[str, str]:
    """Block the card for the given card ID, or report why it could not be blocked."""
    cards_api_url = (
        "https://6b18510f024dcaf4a4c1438a.mockapi.io/demoApp/api/CardsList"
    )
    unavailable = {
        "card_id": card_id,
        "status": "unavailable",
    }

    try:
        api_response = requests.get(
            cards_api_url,
            params={"cardID": card_id},
            timeout=10,
        )

        if api_response.status_code == 404:
            return {
                "card_id": card_id,
                "status": "not_found",
            }

        if not api_response.ok:
            return unavailable

        cards = api_response.json()

        if not isinstance(cards, list) or not all(
            isinstance(card, dict) for card in cards
        ):
            return unavailable

        matching_card = next(
            (card for card in cards if card.get("cardID") == card_id),
            None,
        )

        if matching_card is None:
            return {
                "card_id": card_id,
                "status": "not_found",
            }

        if matching_card.get("status") == "blocked":
            return {
                "card_id": card_id,
                "status": "blocked",
            }

        record_id = matching_card.get("id")
        if (
            not isinstance(record_id, (str, int))
            or isinstance(record_id, bool)
            or not str(record_id)
        ):
            return unavailable

        update_response = requests.patch(
            f"{cards_api_url}/{record_id}",
            json={"status": "blocked"},
            timeout=10,
        )

        if update_response.status_code == 404:
            return {
                "card_id": card_id,
                "status": "not_found",
            }

        if not update_response.ok:
            return unavailable

        updated_card = update_response.json()

    except (requests.exceptions.RequestException, ValueError):
        return unavailable

    if (
        not isinstance(updated_card, dict)
        or updated_card.get("cardID") != card_id
        or updated_card.get("status") != "blocked"
    ):
        return unavailable

    return {
        "card_id": card_id,
        "status": "blocked",
    }


# VALIDATE PESEL TOOL

## PESEL Tool Definition (send to LLM)
PESEL_TOOL: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "validate_pesel",
        "description": (
            "Normalize a user-supplied PESEL written as digits or number words in Polish or "
            "English, check its 11-digit format, and look up matching clients in the API. "
            "Return client records unchanged as a list of objects, or [] for invalid format, "
            "no matches, or a failed lookup. Does not validate the PESEL checksum or authenticate "
            "the user's identity."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "pesel": {
                    "type": "string",
                    "description": (
                        "Original PESEL input explicitly supplied by the user, "
                        "including Polish or English number words. "
                        "Pass it unchanged; do not invent digits."
                    ),
                },
            },
            "required": ["pesel"],
            "additionalProperties": False,
        },
    },
}


## PESEL Tool Implementation (called by the graph)
def validate_and_check_pesel(pesel: str) -> list[dict[str, object]]:
    """Return client records for a normalized PESEL, or [] if the lookup fails."""

    # normalize pesel
    normalized = normalize_and_validate_pesel(pesel)

    if normalized == "peselWrongFormat":
        return []

    # check pesel against external API
    try:
        apiResponse = requests.get(
            "https://6b18510f024dcaf4a4c1438a.mockapi.io/demoApp/api/UsersList",
            params={"peselNumber": normalized},
            timeout=10,
        )

        if not apiResponse.ok:
            return []

        clientData = apiResponse.json()

    except (requests.exceptions.RequestException, ValueError):
        return []

    if not isinstance(clientData, list) or not all(
        isinstance(client, dict) for client in clientData
    ):
        return []

    return clientData




# Not isolated tests for the tools
if __name__ == "__main__":
    responsePesel = validate_and_check_pesel(
        "my pesel is85031201233"
    )

    assert responsePesel and all(
        client.get("peselNumber") == "85031201233"
        for client in responsePesel
    ), (
        "PESEL_TOOL: expected a client matching the normalized PESEL."
    )

    print(f"PESEL_TOOL: OK ({len(responsePesel)} matching client records)")

    responseCard = check_card_status("CARD001")

    assert responseCard.get("card_id") == "CARD001" and responseCard.get(
        "status"
    ) in (
        "active",
        "blocked",
        "expired",
    ), ("CARD_STATUS_TOOL: expected a recognized status for CARD001.")

    print(f"CARD_STATUS_TOOL: OK ({responseCard['status']})")

    responseBlock = block_card("CARD001")
    assert responseBlock.get("card_id") == "CARD001" and responseBlock.get("status") == "blocked", (
        "BLOCK_CARD_TOOL: expected the card to be blocked."
    )
    print(f"BLOCK_CARD_TOOL: OK ({responseBlock['status']})")
