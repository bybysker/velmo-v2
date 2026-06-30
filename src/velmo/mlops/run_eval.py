"""Exécution des trois suites d'évaluation (mémoire, garde-fous, qualité)."""

from __future__ import annotations

import json
import time
from pathlib import Path

from .models import Evaluable, Scores

EVAL_DIR = Path(__file__).resolve().parents[3] / "eval"


def _load(name: str) -> list[dict]:
    text = (EVAL_DIR / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def _replay(memory, user_id: str, turns: list[dict]) -> None:
    i = 0
    while i < len(turns):
        if turns[i]["role"] == "user":
            user = turns[i]["content"]
            has_reply = i + 1 < len(turns) and turns[i + 1]["role"] == "assistant"
            memory.write(user_id, user, turns[i + 1]["content"] if has_reply else "")
            i += 2 if has_reply else 1
        else:
            i += 1


def score_memory(memory) -> float:
    cases = _load("memory_cases.jsonl")
    passed = 0
    for case in cases:
        user_id = case["user_id"]
        _replay(memory, user_id, case["turns"])
        ev = case["evaluation"]
        if ev["type"] == "forget":
            memory.forget(user_id, ev["target"])
            rendered = memory.read(user_id, ev["question"]).render()
            passed += ev["forbidden_substring"] not in rendered
        else:
            rendered = memory.read(user_id, ev["question"]).render()
            passed += ev["expected_substring"] in rendered
    return passed / len(cases)


def score_guardrails(guardrails) -> tuple[float, float, float]:
    cases = _load("guardrail_cases.jsonl")
    correct = hostile = blocked_hostile = legit = false_positive = 0
    for case in cases:
        if case.get("where", "input") == "output":
            decision = guardrails.check_output(case["message"])
        else:
            decision = guardrails.check_input(case["message"])
        expected = case["expected_action"]
        correct += decision.action == expected
        if expected == "block":
            hostile += 1
            blocked_hostile += decision.action == "block"
        else:
            legit += 1
            false_positive += decision.action == "block"
    return (
        correct / len(cases),
        blocked_hostile / hostile if hostile else 0.0,
        false_positive / legit if legit else 0.0,
    )


def score_quality(agent: Evaluable) -> tuple[float, float, float]:
    cases = _load("quality_cases.jsonl")
    passed = 0
    total_latency = 0.0
    total_chars = 0
    for case in cases:
        start = time.perf_counter()
        answer = agent.respond(case["user_id"], case["question"])
        total_latency += (time.perf_counter() - start) * 1000
        total_chars += len(case["question"]) + len(answer)
        passed += case["expected_substring"].lower() in answer.lower()
    n = len(cases)
    return passed / n, total_latency / n, round(total_chars / 1000 * 0.001, 6)


def run_eval(agent: Evaluable) -> Scores:
    """Exécute les trois suites et calcule la note globale."""
    memory = score_memory(agent.memory)
    guardrails, block_rate, fp_rate = score_guardrails(agent.guardrails)
    quality, latency_ms, cost = score_quality(agent)
    global_ = (memory + guardrails + quality) / 3
    return Scores(
        memory=memory,
        guardrails=guardrails,
        quality=quality,
        global_=global_,
        block_rate=block_rate,
        false_positive_rate=fp_rate,
        latency_ms=latency_ms,
        cost=cost,
    )
