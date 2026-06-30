"""Versionnage de l'agent : version courante + aide au tag git."""

from __future__ import annotations

from pathlib import Path

from velmo import __version__

_VERSION_FILE = Path(__file__).resolve().parents[3] / "version.txt"


def current_version() -> str:
    if _VERSION_FILE.exists():
        return _VERSION_FILE.read_text(encoding="utf-8").strip()
    return __version__


def tag_command(version: str | None = None) -> str:
    version = version or current_version()
    return f"git tag -a v{version} -m 'velmo {version}'"
