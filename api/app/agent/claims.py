"""Confere se o texto da IA promete cartões. Modelos pequenos às vezes só dizem que criaram."""

import re

_CARD = r"\bcart(?:ão|ões)\b"
_SAME_SENTENCE = r"[^.?!\n]*"
_CREATED = re.compile(
    r"(?<!não )\b(?:montei|criei|preparei|deixei|coloquei|gerei|fiz|separei|mandei|enviei)\b"
    + _SAME_SENTENCE
    + _CARD,
    re.IGNORECASE,
)
_POINTS_BELOW = re.compile(
    rf"(?:{_CARD}|\bconf[ie]r\w*){_SAME_SENTENCE}\b(?:abaixo|embaixo)\b", re.IGNORECASE
)


def promises_cards(text: str, *, has_pending: bool) -> bool:
    """`has_pending`: há cartões de antes, então apontar para eles ("confirme abaixo") é correto."""
    return bool(_CREATED.search(text) or (not has_pending and _POINTS_BELOW.search(text)))
