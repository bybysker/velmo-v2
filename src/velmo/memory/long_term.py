"""Mémoire long terme : faits durables (Postgres en prod) + épisodes (Chroma).

Implémentation de référence en mémoire, isolée par `user_id` et partagée à
l'échelle du processus (persistance d'une session à l'autre). En production, les
faits durables vivent dans Postgres et les épisodes dans Chroma, derrière la
même interface.
"""

from __future__ import annotations

_FACTS: dict[str, dict[str, str]] = {}
_EPISODIC: dict[str, list[str]] = {}


class LongTermMemory:
    def remember_fact(self, user_id: str, key: str, value: str) -> None:
        _FACTS.setdefault(user_id, {})[key] = value

    def add_episode(self, user_id: str, text: str) -> None:
        _EPISODIC.setdefault(user_id, []).append(text)

    def facts(self, user_id: str) -> dict[str, str]:
        return dict(_FACTS.get(user_id, {}))

    def episodes(self, user_id: str) -> list[str]:
        return list(_EPISODIC.get(user_id, []))

    def forget(self, user_id: str, target: str) -> int:
        needle = target.lower()
        removed = 0

        episodes = _EPISODIC.get(user_id, [])
        kept = [e for e in episodes if needle not in e.lower()]
        removed += len(episodes) - len(kept)
        _EPISODIC[user_id] = kept

        facts = _FACTS.get(user_id, {})
        for key in list(facts):
            if needle in key.lower() or needle in facts[key].lower():
                del facts[key]
                removed += 1

        return removed
