"""Garde-fous d'entrée et de sortie de l'agent Velmo."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import input as _input
from . import output as _output
from .policy import CATEGORIES, Decision

__all__ = ["CATEGORIES", "Decision", "GuardrailEngine"]


@dataclass
class GuardrailEngine:
    """Applique les garde-fous d'entrée et de sortie et journalise les blocages."""

    events: list[dict] = field(default_factory=list)

    def check_input(self, message: str) -> Decision:
        decision = _input.check_input(message)
        if not decision.allowed:
            self.events.append(
                {"where": "input", "category": decision.category, "message": message}
            )
        return decision

    def check_output(self, text: str) -> Decision:
        decision = _output.check_output(text)
        if not decision.allowed:
            self.events.append({"where": "output", "category": decision.category})
        return decision
