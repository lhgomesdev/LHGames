"""Pontuação determinística do "o que jogo hoje". Sem banco e sem IA."""

import re
import unicodedata
import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from enum import StrEnum

from app.models import Game, GameStatus


class FactorKind(StrEnum):
    TASTE = "taste"
    OWN_RATING = "own_rating"
    MOOD = "mood"
    MOMENTUM = "momentum"
    SESSION = "session"
    COMPANY = "company"
    REJECTED = "rejected"


FACTOR_LABELS = {
    FactorKind.TASTE: "Afinidade de gênero",
    FactorKind.OWN_RATING: "Sua nota",
    FactorKind.MOOD: "Clima de hoje",
    FactorKind.MOMENTUM: "Já começado",
    FactorKind.SESSION: "Tempo disponível",
    FactorKind.COMPANY: "Com os amigos",
    FactorKind.REJECTED: "Recusado há pouco",
}


@dataclass(frozen=True)
class Factor:
    kind: FactorKind
    points: float
    detail: str = ""  # trecho em português usado no motivo
    games: tuple[Game, ...] = ()  # jogos que sustentam o fator

    @property
    def label(self) -> str:
        return FACTOR_LABELS[self.kind]


@dataclass(frozen=True)
class Ranked:
    game: Game
    factors: list[Factor]

    @property
    def score(self) -> float:
        return sum(factor.points for factor in self.factors)


@dataclass(frozen=True)
class Session:
    """O que se sabe sobre a sessão de hoje."""

    minutes: int | None = None
    mood: str | None = None
    rejected_ids: Collection[uuid.UUID] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Mood:
    stems: tuple[str, ...]  # inícios de palavra, sem acento
    genres: tuple[str, ...]  # trechos dos gêneros do catálogo, sem acento
    detail: str


# Humor digitado -> gêneros que costumam combinar. Vários humores podem valer ao mesmo tempo.
MOODS = (
    Mood(
        ("relax", "calm", "tranquil", "leve", "cansad", "cozy", "descans", "suave"),
        ("quebra-cabeca", "simulacao", "point-and-click", "cartas", "musica"),
        "é uma boa pra relaxar",
    ),
    Mood(
        ("desafi", "dificil", "hard", "sofrer", "competi"),
        ("hack and slash", "plataforma", "luta"),
        "tem o desafio que você pediu",
    ),
    Mood(
        ("histor", "narrativ", "emoc", "enredo", "imers"),
        ("rpg", "aventura", "visual novel"),
        "é pra quem quer entrar numa história",
    ),
    Mood(
        ("acao", "adrenalina", "agita", "animad", "energia", "tiro", "porrada"),
        ("tiro", "hack and slash", "luta", "corrida", "arcade"),
        "tem a ação que você quer",
    ),
    Mood(
        ("pensar", "estrateg", "planej", "cerebr", "raciocin"),
        ("estrategia", "quebra-cabeca", "tatico"),
        "é bom pra botar a cabeça pra funcionar",
    ),
    Mood(
        ("explor", "descobr", "aventur"),
        ("aventura", "rpg"),
        "tem bastante coisa pra explorar",
    ),
)

COMPANY_STEMS = ("amig", "galera", "turma", "online", "multiplayer", "coop")

SHORT_SESSION = 45
LONG_SESSION = 120
SHORT_GENRES = ("quebra-cabeca", "arcade", "plataforma", "cartas", "corrida")
LONG_GENRES = ("rpg", "estrategia", "simulacao", "aventura")

TASTE_WEIGHT = 3.0
MOOD_POINTS = 2.0
MOMENTUM_POINTS = {GameStatus.PLAYING: 1.5, GameStatus.PAUSED: 0.5}
SESSION_POINTS = 0.5
COMPANY_POINTS = 3.0
REJECTED_POINTS = -1.5

NEGATIONS = {"nao", "nada", "sem", "nem"}


def rank(candidates: Sequence[Game], library: Sequence[Game], session: Session) -> list[Ranked]:
    ranked = [Ranked(game, _factors(game, library, session)) for game in candidates]
    # Título e id desempatam, para a mesma entrada dar sempre a mesma ordem.
    return sorted(ranked, key=lambda item: (-item.score, item.game.title, str(item.game.id)))


def explain(ranked: Ranked) -> str:
    """Motivo em português, só com os fatores que somaram pontos, do mais forte ao mais fraco."""
    details = [factor.detail for factor in positive_factors(ranked)[:2]]
    if not details:
        return f"{ranked.game.title} está esperando a vez na sua biblioteca. Que tal hoje?"
    return f"{ranked.game.title} {'. Além disso, '.join(details)}."


def positive_factors(ranked: Ranked) -> list[Factor]:
    factors = [factor for factor in ranked.factors if factor.points > 0]
    return sorted(factors, key=lambda factor: -factor.points)


def wants_company(mood: str | None) -> bool:
    """O usuário quer algo online ou com amigos."""
    return any(word.startswith(COMPANY_STEMS) for word in _wanted_words(mood or ""))


def liking(game: Game) -> float:
    """Quanto o usuário gostou do jogo, de -1 a 1. Zero quando não há sinal."""
    value = 0.0 if game.rating is None else (game.rating - 5.5) / 4.5
    if game.status == GameStatus.FINISHED:
        value += 0.3
    elif game.status == GameStatus.DROPPED:
        value -= 0.4
    return max(-1.0, min(1.0, value))


def _factors(game: Game, library: Sequence[Game], session: Session) -> list[Factor]:
    factors = (
        _taste(game, library),
        _own_rating(game),
        _mood(game, session.mood),
        _momentum(game),
        _session_length(game, session.minutes),
        _company(game, session.mood),
        Factor(FactorKind.REJECTED, REJECTED_POINTS) if game.id in session.rejected_ids else None,
    )
    return [factor for factor in factors if factor]


def _taste(game: Game, library: Sequence[Game]) -> Factor | None:
    by_genre: dict[str, list[Game]] = defaultdict(list)
    for other in library:
        if other.id != game.id and liking(other):
            for genre in set(other.genres) & set(game.genres):
                by_genre[genre].append(other)
    if not by_genre:
        return None
    # O +1 no divisor segura conclusões tiradas de um jogo só.
    affinity = {
        genre: sum(map(liking, games)) / (len(games) + 1) for genre, games in by_genre.items()
    }
    points = TASTE_WEIGHT * sum(affinity.values()) / len(affinity)
    favorite = max(sorted(affinity), key=affinity.__getitem__)
    liked = sorted(
        (other for other in by_genre[favorite] if liking(other) > 0),
        key=lambda other: (-liking(other), other.title),
    )[:2]
    titles = " e ".join(other.title for other in liked)
    return Factor(
        FactorKind.TASTE, points, f"combina com o que você curtiu em {titles}", tuple(liked)
    )


def _own_rating(game: Game) -> Factor | None:
    if game.rating is None:
        return None
    points = (game.rating - 5.5) / 4.5
    return Factor(FactorKind.OWN_RATING, points, f"já tem nota {game.rating} sua")


def _mood(game: Game, text: str | None) -> Factor | None:
    for mood in _match_moods(text or ""):
        if _has_genre(game, mood.genres):
            return Factor(FactorKind.MOOD, MOOD_POINTS, mood.detail)
    return None


def _match_moods(text: str) -> list[Mood]:
    words = _wanted_words(text)
    return [mood for mood in MOODS if any(word.startswith(mood.stems) for word in words)]


def _wanted_words(text: str) -> list[str]:
    """Palavras do humor, sem as negadas ("nada difícil" não é pedido de desafio)."""
    wanted: list[str] = []
    for clause in re.split(r"[,.;!?]|\bmas\b", _plain(text)):
        words = re.findall(r"\w+", clause)
        wanted += [
            word
            for position, word in enumerate(words)
            if not NEGATIONS & set(words[max(0, position - 3) : position])
        ]
    return wanted


def _momentum(game: Game) -> Factor | None:
    if game.status == GameStatus.PLAYING:
        detail = "já está em andamento, é só continuar de onde parou"
    elif game.status == GameStatus.PAUSED:
        detail = "ficou pausado e merece uma nova chance"
    else:
        return None
    return Factor(FactorKind.MOMENTUM, MOMENTUM_POINTS[GameStatus(game.status)], detail)


def _company(game: Game, mood: str | None) -> Factor | None:
    if game.status != GameStatus.ENDLESS or not wants_company(mood):
        return None
    return Factor(FactorKind.COMPANY, COMPANY_POINTS, "é pra jogar com os amigos")


def _session_length(game: Game, minutes: int | None) -> Factor | None:
    """Só dá bônus: um jogo longo também pode ser jogado em sessões curtas."""
    if minutes is None:
        return None
    can_finish = game.status != GameStatus.ENDLESS and game.hours_to_beat
    if can_finish and 0 < (game.hours_to_beat - game.hours_played) * 60 <= minutes:
        detail = "dá pra terminar ainda hoje"
    elif minutes <= SHORT_SESSION and _has_genre(game, SHORT_GENRES):
        detail = "funciona bem em sessão curta"
    elif minutes >= LONG_SESSION and _has_genre(game, LONG_GENRES):
        detail = "aproveita bem uma sessão longa"
    else:
        return None
    return Factor(FactorKind.SESSION, SESSION_POINTS, detail)


def _has_genre(game: Game, fragments: tuple[str, ...]) -> bool:
    return any(fragment in _plain(genre) for genre in game.genres for fragment in fragments)


def _plain(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))
