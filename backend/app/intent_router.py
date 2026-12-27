"""
TwiggyGenie - Intent Router

Detects common food ordering intents
from natural language messages.
"""

import re


INTENT_PATTERNS = {

    "search_restaurants": [
        r"\brestaurant\b",
        r"\brestaurants\b",
        r"\bfood places\b",
        r"\bplaces to eat\b",
        r"\bfind.*food\b",
        r"\bnearby.*food\b"
    ],

    "get_menu": [
        r"\bmenu\b",
        r"\bdishes\b",
        r"\bwhat do they serve\b",
        r"\bfood items\b"
    ],

    "add_to_cart": [
        r"\badd\b.*\bcart\b",
        r"\badd\b.*\bto my order\b",
        r"\bi want\b",
        r"\border\b.*\bthis\b"
    ],

    "view_cart": [
        r"\bview cart\b",
        r"\bshow cart\b",
        r"\bmy cart\b",
        r"\bcart items\b"
    ],

    "preview_order": [
        r"\bpreview order\b",
        r"\bcheckout\b",
        r"\border summary\b",
        r"\btotal amount\b"
    ],

    "place_order": [
        r"\bplace order\b",
        r"\bconfirm order\b",
        r"\byes.*order\b",
        r"\bconfirm.*purchase\b"
    ],

    "track_order": [
        r"\btrack\b.*\border\b",
        r"\border status\b",
        r"\bwhere is my order\b",
        r"\bdelivery status\b"
    ],

    "cancel_order": [
        r"\bcancel\b.*\border\b",
        r"\bcancel my order\b"
    ]
}


def detect_intent(message: str) -> dict:

    if not message or not message.strip():

        return {
            "intent": "unknown",
            "confidence": 0.0
        }

    text = message.lower().strip()

    scores = {}

    for intent, patterns in INTENT_PATTERNS.items():

        score = sum(
            1
            for pattern in patterns
            if re.search(pattern, text)
        )

        if score:
            scores[intent] = score

    if not scores:

        return {
            "intent": "general_chat",
            "confidence": 0.5
        }

    selected = max(
        scores,
        key=scores.get
    )

    confidence = min(
        0.95,
        0.65 + scores[selected] * 0.1
    )

    return {
        "intent": selected,
        "confidence": confidence
    }


def extract_quantity(message: str) -> int:

    match = re.search(
        r"\b(\d+)\b",
        message
    )

    if match:

        return max(
            1,
            min(int(match.group(1)), 50)
        )

    word_numbers = {
        "one": 1,
        "two": 2,
        "three": 3,
        "four": 4,
        "five": 5
    }

    for word, number in word_numbers.items():

        if re.search(
            rf"\b{word}\b",
            message.lower()
        ):
            return number

    return 1