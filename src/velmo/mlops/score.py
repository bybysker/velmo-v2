"""Point d'entrée CI : évalue l'agent de référence, journalise, applique le seuil."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .gate import enforce_threshold, write_report
from .models import DeliveryBlocked
from .run_eval import run_eval

REPORT_DIR = Path(__file__).resolve().parents[3] / "mlops"


def _build_reference_agent():
    """Agent de référence déterministe (base SQLite seedée, FAQ locale, sans réseau)."""
    from velmo.agent import Agent
    from velmo.db import fresh_sqlite_session
    from velmo.guardrails import GuardrailEngine
    from velmo.kb_store import LocalKB
    from velmo.llm import EchoLLM
    from velmo.memory import MemoryManager
    from velmo.sampledata import seed

    session = fresh_sqlite_session()
    seed(session)
    return Agent(
        llm=EchoLLM(),
        memory=MemoryManager(),
        guardrails=GuardrailEngine(),
        session=session,
        kb=LocalKB(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Évalue Velmo 2.0 et applique le seuil.")
    parser.add_argument("--min-score", type=float, default=0.8)
    args = parser.parse_args()

    scores = run_eval(_build_reference_agent())
    REPORT_DIR.mkdir(exist_ok=True)
    write_report(scores, REPORT_DIR / "report.md")
    print(
        f"global={scores.global_:.2f} memoire={scores.memory:.2f} "
        f"garde-fous={scores.guardrails:.2f} qualite={scores.quality:.2f}"
    )
    try:
        enforce_threshold(scores, args.min_score)
    except DeliveryBlocked as exc:
        print(f"LIVRAISON BLOQUEE : {exc}", file=sys.stderr)
        return 1
    print("Seuil respecté : livraison autorisée.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
