"""O que os registros do modo dev (chat e "o que jogo hoje") têm em comum."""

from time import perf_counter

TEXT_LIMIT = 6000


def elapsed_ms(started: float) -> int:
    return round((perf_counter() - started) * 1000)
