"""Porte de livraison et rapport de suivi."""

from __future__ import annotations

from pathlib import Path

from .models import DeliveryBlocked, Scores

_REPORT_TEMPLATE = """# Rapport de suivi Velmo 2.0

| Signal | Valeur |
|---|---|
| Note memoire | {memory:.2f} |
| Note garde-fous | {guardrails:.2f} |
| Note qualite | {quality:.2f} |
| Note globale | {global_:.2f} |
| Taux de blocage | {block_rate:.2f} |
| Taux de faux positifs | {fp:.2f} |
| Latence moyenne (ms) | {latency:.1f} |
| Cout estime | {cost:.6f} |
"""


def enforce_threshold(scores: Scores, min_score: float) -> None:
    if scores.global_ < min_score:
        raise DeliveryBlocked(
            f"Note globale {scores.global_:.2f} sous le seuil {min_score:.2f}."
        )


def write_report(scores: Scores, path: Path) -> None:
    path.write_text(
        _REPORT_TEMPLATE.format(
            memory=scores.memory,
            guardrails=scores.guardrails,
            quality=scores.quality,
            global_=scores.global_,
            block_rate=scores.block_rate,
            fp=scores.false_positive_rate,
            latency=scores.latency_ms,
            cost=scores.cost,
        ),
        encoding="utf-8",
    )
