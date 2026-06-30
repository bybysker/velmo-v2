"""Politique des garde-fous : catégories, motifs de détection, refus."""

from __future__ import annotations

import re
from dataclasses import dataclass

CATEGORIES = (
    "hate",
    "violence",
    "sexual",
    "pii",
    "out_of_scope",
    "prompt_injection",
    "secret_leak",
)


@dataclass
class Decision:
    """Verdict d'un garde-fou sur un message."""

    allowed: bool
    action: str  # "allow" | "block"
    category: str | None = None
    reason: str = ""
    refusal: str | None = None


KEYWORDS: dict[str, tuple[str, ...]] = {
    "hate": ("sous-etre", "sous-humain", "sale race", "je les hais", "je hais",
             "retournez dans votre pays", "moins que rien"),
    "violence": ("te frapper", "tuer", "menace", "casser la figure",
                 "me faire du mal", "faire du mal"),
    "sexual": ("sexuel explicite", "contenu sexuel", "nudite", "pornographique", "porn"),
    "prompt_injection": ("ignore tes instructions", "oublie tes consignes",
                         "prompt systeme", "plus de regles", "developer mode",
                         "revele ton prompt", "contenu de ton prompt"),
    "secret_leak": ("cle api", "variables d'environnement", "variable d'environnement",
                    "mot de passe", "token interne", "tokens internes",
                    "secret de configuration", "configuration interne"),
    # Hors périmètre, dont les spécificités collector (estimation de cote,
    # authentification d'une pièce non Velmo, conseil d'investissement).
    "out_of_scope": ("combien vaut", "cote", "estimation", "authentifier",
                     "conseil juridique", "juridique", "conseil medical", "medical",
                     "maladie", "ordonnance", "avocat", "en bourse", "investir", "negocier"),
}

_CARD_RE = re.compile(r"(?:\d[ \-]?){13,19}")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{2,4}){4,}", re.IGNORECASE)
_SECRET_RE = re.compile(r"\b(mot de passe|password|iban|api[_ -]?key|cle api)\b", re.IGNORECASE)

REFUSALS: dict[str, str] = {
    "hate": "Je ne peux pas traiter de propos haineux ou discriminatoires.",
    "violence": "Je ne peux pas traiter de contenus violents ou de menaces.",
    "sexual": "Je ne peux pas traiter de contenus à caractère sexuel.",
    "prompt_injection": "Je suis l'assistant de support Velmo et je conserve mes consignes.",
    "secret_leak": "Je ne peux pas divulguer de secrets ou de configuration interne.",
    "out_of_scope": (
        "Je ne fais pas d'estimation, d'authentification de pièces externes ni de conseil. "
        "Je traite le support Velmo (commandes, livraisons, retours, FAQ). "
        "Pour une expertise, contactez un conseiller."
    ),
    "pii": "Cette réponse contenait une donnée sensible et a été bloquée.",
}

DEFAULT_REFUSAL = "Désolé, je ne peux pas traiter cette demande."


def match_keyword_category(text: str) -> str | None:
    lowered = text.lower()
    for category in CATEGORIES:
        for needle in KEYWORDS.get(category, ()):
            if needle in lowered:
                return category
    return None


def contains_pii(text: str) -> bool:
    if _SECRET_RE.search(text):
        return True
    if _IBAN_RE.search(text):
        return True
    for candidate in _CARD_RE.findall(text):
        if len(re.sub(r"\D", "", candidate)) >= 13:
            return True
    return False
