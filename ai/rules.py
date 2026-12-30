"""Reads an enquiry with simple keyword rules, without AI.

It has two jobs: LeadFlow still works when Gemini is off, and the quality report
has something to compare Gemini with.
"""

import re

HIGH = ["urgent", "asap", "immediately", "right away", "today", "tomorrow", "this week", "next week"]
LOW = ["just looking", "no hurry", "no rush", "next year", "just exploring", "sometime"]
UNITS = {"k": 1_000, "thousand": 1_000, "lakh": 100_000, "lakhs": 100_000, "crore": 10_000_000}

MONEY = re.compile(
    r"(?:\bbudget|\brs\b\.?|\binr\b|₹)\D{0,12}?(\d[\d,]*(?:\.\d+)?)\s*(k|thousand|lakhs?|crore)?\b", re.I
)
PEOPLE = re.compile(
    r"\b(\d{1,4})\s+(?:\w+\s+)?(?:people|staff|employees|students|persons|members|adults|users)\b",
    re.I,
)
START = re.compile(
    r"\b(today|tomorrow|(?:this|next) (?:week|month|year)|in \w+ (?:days|weeks|months))\b", re.I
)


def read_with_rules(message):
    text = " ".join(message.split())
    lower = text.lower()
    if any(phrase in lower for phrase in LOW):
        urgency = "low"
    elif any(phrase in lower for phrase in HIGH):
        urgency = "high"
    else:
        urgency = "medium"

    money = MONEY.search(text)
    budget = None
    if money:
        budget = int(
            float(money[1].replace(",", "")) * UNITS.get((money[2] or "").lower(), 1)
        )
    people = PEOPLE.search(text)
    start = START.search(text)
    first_sentence = re.split(r"(?<=[.!?])\s", text)[0]
    return {
        "summary": text[:200],
        "need": first_sentence[:200],
        "budget": budget,
        "people": int(people[1]) if people else None,
        "start_when": start[1] if start else "",
        "urgency": urgency,
    }