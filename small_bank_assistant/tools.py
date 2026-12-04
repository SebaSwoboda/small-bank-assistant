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
            "https://69c64c93f272266f3eac4a00.mockapi.io/CardList",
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
            "https://69c64c93f272266f3eac4a00.mockapi.io/UsersList",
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


CARD_STATUS_INTENT_TOOL: ChatCompletionToolParam = {
    "type": "function",
    "function": {
        "name": "request_card_status",
        "description": (
            "Request the status of the customer's assigned card. The application verifies "
            "the customer and resolves the card ID before lookup. Takes no arguments."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
}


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

    print(
        f"PESEL_TOOL: OK ({len(responsePesel)} matching client records)"
    )

    responseCard = check_card_status("CARD001")

    assert responseCard.get("card_id") == "CARD001" and responseCard.get(
        "status"
    ) in (
        "active",
        "blocked",
        "expired",
    ), (
        "CARD_STATUS_TOOL: expected a recognized status for CARD001."
    )

    print(
        f"CARD_STATUS_TOOL: OK ({responseCard['status']})"
    )
