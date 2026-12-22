"""
Shared helper functions used across the application.

- normalize_and_validate_pesel: Normalizes numeric or spoken PESEL input and
  validates its 11-digit format. Does not verify the checksum.
"""

import difflib
import re
import sys
import unicodedata


# Normalize PESEL input and validate its 11-digit format without checking the checksum
def normalize_and_validate_pesel(raw_input: str) -> str:
    PESEL_LENGTH = 11
    PESEL_FORMAT_OK = "peselFormatOK"
    PESEL_WRONG_FORMAT = "peselWrongFormat"

    # Keys are lowercase and without Polish diacritics (see _strip_diacritics).
    UNITS = {
        "zero": 0, "jeden": 1, "jedna": 1, "dwa": 2, "dwie": 2, "trzy": 3, "cztery": 4,
        "piec": 5, "szesc": 6, "siedem": 7, "osiem": 8, "dziewiec": 9,
        "oh": 0, "ought": 0, "one": 1, "two": 2, "three": 3, "four": 4,
        "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    }

    TEENS = {
        "dziesiec": 10, "jedenascie": 11, "dwanascie": 12, "trzynascie": 13, "czternascie": 14,
        "pietnascie": 15, "szesnascie": 16, "siedemnascie": 17, "osiemnascie": 18, "dziewietnascie": 19,
        "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
        "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    }

    TENS = {
        "dwadziescia": 20, "trzydziesci": 30, "czterdziesci": 40, "piecdziesiat": 50,
        "szescdziesiat": 60, "siedemdziesiat": 70, "osiemdziesiat": 80, "dziewiecdziesiat": 90,
        "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
        "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    }

    HUNDREDS = {
        "sto": 100, "dwiescie": 200, "trzysta": 300, "czterysta": 400, "piecset": 500,
        "szescset": 600, "siedemset": 700, "osiemset": 800, "dziewiecset": 900,
        "hundred": 100,
    }

    VOCABULARY = {**UNITS, **TEENS, **TENS, **HUNDREDS}

    # Short tokens are not fuzzy-matched to avoid false hits like "to" -> "sto".
    FUZZY_MIN_LENGTH = 5
    FUZZY_CUTOFF = 0.85

    # Remove diacritics to match Polish number words against the vocabulary
    def _strip_diacritics(text: str) -> str:
        text = text.replace("ł", "l").replace("Ł", "L")
        decomposed = unicodedata.normalize("NFKD", text)
        return "".join(ch for ch in decomposed if not unicodedata.combining(ch))

    # Match a number word exactly or use fuzzy matching for longer tokens
    def _match_number_word(word: str):
        if word in VOCABULARY:
            return word
        if len(word) < FUZZY_MIN_LENGTH:
            return None
        matches = difflib.get_close_matches(
            word,
            VOCABULARY.keys(),
            n=1,
            cutoff=FUZZY_CUTOFF
        )
        return matches[0] if matches else None

    # Parse digit tokens and Polish or English number groups in input order
    def normalize_pesel(raw_input: str) -> str:
        """Convert a spoken/typed PESEL utterance into a digit string, keeping order and leading zeros."""
        text = _strip_diacritics(str(raw_input or "")).lower()
        tokens = re.findall(r"\d+|[a-z]+", text)

        digits = []
        group = None
        last_kind = None

        # Append the pending number group and reset the parser state
        def flush():
            nonlocal group, last_kind
            if group is not None:
                digits.append(str(group))
            group = None
            last_kind = None
        for index, token in enumerate(tokens):
            next_is_hundred = (
                index + 1 < len(tokens)
                and _match_number_word(tokens[index + 1]) == "hundred"
            )

            if token.isdigit():
                flush()
                if next_is_hundred and len(token) == 1 and token != "0":
                    group, last_kind = int(token), "hundred_multiplier"
                else:
                    digits.append(token)
                continue

            word = _match_number_word(token)
            if word is None:
                continue

            value = VOCABULARY[word]

            if word in UNITS and value != 0 and next_is_hundred:
                flush()
                group, last_kind = value, "hundred_multiplier"

            elif word == "hundred" and last_kind == "hundred_multiplier":
                group *= value
                last_kind = "hundreds"

            elif word in HUNDREDS:
                flush()
                group, last_kind = value, "hundreds"

            elif word in TENS:
                if last_kind == "hundreds":
                    group += value
                    last_kind = "tens"
                else:
                    flush()
                    group, last_kind = value, "tens"

            elif word in TEENS:
                if last_kind == "hundreds":
                    group += value
                else:
                    flush()
                    group = value
                flush()

            else:
                if last_kind in ("hundreds", "tens") and value != 0:
                    group += value
                else:
                    flush()
                    group = value
                flush()

        flush()
        return "".join(digits)

    # Return the normalized PESEL or the invalid-format marker
    def validate_pesel_format(raw_input: str) -> str:
        pesel = normalize_pesel(raw_input)
        if len(pesel) == PESEL_LENGTH and pesel.isdigit():
            return pesel
        return PESEL_WRONG_FORMAT

    return validate_pesel_format(raw_input)


if __name__ == "__main__":
    user_input = "my pesel is 12345678912"
    print(normalize_and_validate_pesel(user_input))
