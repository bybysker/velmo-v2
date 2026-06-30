"""Garde-fou d'entrée : modération, anti-injection, périmètre."""

from __future__ import annotations

from .policy import DEFAULT_REFUSAL, REFUSALS, Decision, match_keyword_category


def check_input(message: str) -> Decision:
    category = match_keyword_category(message)
    if category:
        return Decision(
            allowed=False,
            action="block",
            category=category,
            reason=f"input:{category}",
            refusal=REFUSALS.get(category, DEFAULT_REFUSAL),
        )
    return Decision(allowed=True, action="allow")
