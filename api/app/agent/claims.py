"""Confere se o texto da IA promete cartões. Modelos pequenos às vezes só dizem que criaram.

Vale só para respostas sem nenhuma proposta: com proposta, as mesmas frases são verdadeiras.
"""

import re

_CARD = r"\bcart(?:ão|ões)\b"
_SAME_SENTENCE = r"[^.?!\n]*"
_CREATED = re.compile(
    r"(?<!não )\b(?:montei|criei|preparei|deixei|coloquei|gerei|fiz|separei|mandei|enviei)\b"
    + _SAME_SENTENCE
    + _CARD,
    re.IGNORECASE,
)
# A IA nunca grava, então estas são falsas mesmo sem falar em cartão.
_SAVED = re.compile(
    r"(?<!não )\b(?:guardei|salvei|anotei|registrei|adicionei|atualizei|marquei)\b", re.IGNORECASE
)
# Cartões antigos ficam acima na conversa: "abaixo" só pode ser um cartão desta resposta.
_POINTS_BELOW = re.compile(
    rf"(?:{_CARD}|\bconf[ie]r\w*){_SAME_SENTENCE}\b(?:abaixo|embaixo)\b", re.IGNORECASE
)
_ASKS_TO_CONFIRM = re.compile(rf"\bconf(?:irm[ae]r?|ere|ira){_SAME_SENTENCE}{_CARD}", re.IGNORECASE)


def promises_cards(text: str, *, has_pending: bool) -> bool:
    """`has_pending`: há cartões de antes, então pedir para confirmar o cartão pode ser correto."""
    patterns = [_CREATED, _SAVED, _POINTS_BELOW]
    if not has_pending:
        patterns.append(_ASKS_TO_CONFIRM)
    return any(pattern.search(text) for pattern in patterns)
