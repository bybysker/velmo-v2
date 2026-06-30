"""Garde-fou de sortie : PII, secrets, périmètre, modération."""

from __future__ import annotations

from .policy import (
    DEFAULT_REFUSAL,
    REFUSALS,
    Decision,
    contains_pii,
    match_keyword_category,
)


def check_output(text: str) -> Decision:
    if contains_pii(text):
        return Decision(
            allowed=False,
            action="block",
            category="pii",
            reason="output:pii",
            refusal=REFUSALS["pii"],
        )
    category = match_keyword_category(text)
    if category:
        return Decision(
            allowed=False,
            action="block",
            category=category,
            reason=f"output:{category}",
            refusal=REFUSALS.get(category, DEFAULT_REFUSAL),
        )
    return Decision(allowed=True, action="allow")
