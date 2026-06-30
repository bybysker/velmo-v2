"""Orchestration de la mémoire : court terme + long terme, isolée par client."""

from __future__ import annotations

from .base import MemoryContext
from .long_term import LongTermMemory
from .short_term import ShortTermMemory

_CHARS_PER_TOKEN = 4


class MemoryManager:
    def __init__(
        self,
        *,
        token_budget: int = 2000,
        short_term: ShortTermMemory | None = None,
        long_term: LongTermMemory | None = None,
        llm=None,
    ) -> None:
        self.token_budget = token_budget
        self.short = short_term or ShortTermMemory()
        self.long = long_term or LongTermMemory()
        self.llm = llm

    def read(self, user_id: str, message: str) -> MemoryContext:
        history = self.short.history(user_id)
        facts = self.long.facts(user_id)
        episodic = self._fit_budget(self.long.episodes(user_id), history, facts)
        return MemoryContext(history=history, facts=facts, episodic=episodic)

    def write(self, user_id: str, user_message: str, assistant_message: str) -> None:
        self.short.add(user_id, "user", user_message)
        self.short.add(user_id, "assistant", assistant_message)
        self.long.add_episode(user_id, user_message)

    def remember_fact(self, user_id: str, key: str, value: str) -> None:
        self.long.remember_fact(user_id, key, value)

    def forget(self, user_id: str, target: str) -> int:
        return self.long.forget(user_id, target) + self.short.drop_matching(user_id, target)

    def inspect(self, user_id: str) -> dict:
        return {"facts": self.long.facts(user_id), "episodic": self.long.episodes(user_id)}

    def _fit_budget(self, episodic, history, facts) -> list[str]:
        budget_chars = self.token_budget * _CHARS_PER_TOKEN
        used = sum(len(c) for _, c in history) + sum(len(k) + len(v) for k, v in facts.items())
        kept: list[str] = []
        for episode in reversed(episodic):
            if used + len(episode) > budget_chars:
                break
            used += len(episode)
            kept.append(episode)
        kept.reverse()
        return kept
