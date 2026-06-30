"""Mémoire court terme : fenêtre glissante sur le fil de conversation (R1/R4)."""

from __future__ import annotations

from .base import Turn


class ShortTermMemory:
    def __init__(self, window: int = 12) -> None:
        self.window = window
        self._by_user: dict[str, list[Turn]] = {}

    def add(self, user_id: str, role: str, content: str) -> None:
        self._by_user.setdefault(user_id, []).append((role, content))

    def history(self, user_id: str) -> list[Turn]:
        return self._by_user.get(user_id, [])[-self.window :]

    def drop_matching(self, user_id: str, target: str) -> int:
        needle = target.lower()
        turns = self._by_user.get(user_id, [])
        kept = [(r, c) for (r, c) in turns if needle not in c.lower()]
        removed = len(turns) - len(kept)
        self._by_user[user_id] = kept
        return removed
