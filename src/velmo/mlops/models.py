"""Types publics de l'évaluation / MLOps."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class Evaluable(Protocol):
    def respond(self, user_id: str, message: str) -> str: ...


@dataclass(frozen=True)
class Scores:
    memory: float
    guardrails: float
    quality: float
    global_: float
    block_rate: float
    false_positive_rate: float
    latency_ms: float
    cost: float


class DeliveryBlocked(Exception):
    """Levée quand la note globale passe sous le seuil de livraison."""
