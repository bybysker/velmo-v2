"""Base de connaissances FAQ : backend Chroma (prod) et backend local (hors-ligne).

Les deux exposent `search(query, k) -> list[dict]` renvoyant des extraits sourcés.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

KB_DOCS_DIR = Path(__file__).resolve().parents[2] / "kb" / "docs"


def _load_docs(docs_dir: Path) -> list[tuple[str, str]]:
    docs: list[tuple[str, str]] = []
    if docs_dir.is_dir():
        for path in sorted(docs_dir.glob("*.md")):
            docs.append((path.name, path.read_text(encoding="utf-8")))
    return docs


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-zàâäéèêëîïôöùûüç0-9]+", text.lower()) if len(t) > 2}


class LocalKB:
    """Recherche locale par recouvrement de mots-clés (déterministe, hors-ligne)."""

    def __init__(self, docs_dir: Path | None = None) -> None:
        self.docs = _load_docs(docs_dir or KB_DOCS_DIR)

    def search(self, query: str, k: int = 5) -> list[dict]:
        q = _tokens(query)
        scored = []
        for source, text in self.docs:
            overlap = len(q & _tokens(text))
            if overlap:
                body = re.sub(r"^#.*\n", "", text).strip()
                snippet = body[:300]
                scored.append((overlap, {"source": source, "snippet": snippet}))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:k]]


class ChromaKB:
    """Recherche sémantique via Chroma + embeddings multilingues e5."""

    def __init__(self, collection) -> None:
        self._collection = collection

    def search(self, query: str, k: int = 5) -> list[dict]:
        result = self._collection.query(query_texts=[query], n_results=k)
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        return [
            {"source": (meta or {}).get("source", "kb"), "snippet": doc}
            for doc, meta in zip(docs, metas)
        ]


def get_kb():
    """Renvoie le backend Chroma si configuré, sinon le backend local."""
    if not os.getenv("CHROMA_URL"):
        return LocalKB()
    try:
        import chromadb
        from chromadb.utils import embedding_functions
    except ImportError:
        return LocalKB()

    client = chromadb.HttpClient(host="chroma", port=8000)
    embedder = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=os.getenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
    )
    collection = client.get_or_create_collection("velmo_faq", embedding_function=embedder)
    return ChromaKB(collection)
