import uuid

import pytest

from app.agent.ranking import FactorKind, Session, explain, rank, wants_company
from app.models import Game


def game(title="Jogo", genres=(), status="backlog", rating=None, hours=None, played=0.0) -> Game:
    return Game(
        id=uuid.uuid4(),
        title=title,
        platform="PC",
        genres=list(genres),
        status=status,
        rating=rating,
        hours_to_beat=hours,
        hours_played=played,
    )


def titles(ranked) -> list[str]:
    return [item.game.title for item in ranked]


def kinds(ranked) -> set[FactorKind]:
    return {factor.kind for factor in ranked.factors}


def test_prefers_liked_genres_over_dropped_ones():
    library = [
        game("Hades", ["RPG"], "finished", 10),
        game("FIFA", ["Esporte"], "dropped", 2),
    ]
    candidates = [game("A", ["Esporte"]), game("B"), game("C", ["RPG"])]
    ranked = rank(candidates, library, Session())
    assert titles(ranked) == ["C", "B", "A"]
    assert "Hades" in explain(ranked[0])


def test_finished_and_dropped_count_without_rating():
    library = [game(genres=["RPG"], status="finished"), game(genres=["Tiro"], status="dropped")]
    ranked = rank([game("A", ["Tiro"]), game("B", ["RPG"])], library, Session())
    assert titles(ranked) == ["B", "A"]


def test_a_game_is_not_evidence_for_itself():
    candidate = game("A", ["RPG"], "playing", 9)
    assert FactorKind.TASTE not in kinds(rank([candidate], [candidate], Session())[0])


@pytest.mark.parametrize(
    ("mood", "winner"),
    [
        ("tô cansado", "Puzzle"),
        ("quero um DESAFIO", "Luta"),
        ("algo com história", "RPG"),
        ("nada difícil, algo leve", "Puzzle"),
    ],
)
def test_mood_maps_to_genres(mood, winner):
    candidates = [game("Luta", ["Luta"]), game("Puzzle", ["Quebra-cabeça"]), game("RPG", ["RPG"])]
    assert titles(rank(candidates, [], Session(mood=mood)))[0] == winner


def test_negated_mood_is_ignored():
    ranked = rank([game(genres=["Luta"])], [], Session(mood="não quero nada difícil"))
    assert kinds(ranked[0]) == set()


def test_playing_beats_paused_beats_backlog():
    candidates = [game("A"), game("B", status="paused"), game("C", status="playing")]
    assert titles(rank(candidates, [], Session())) == ["C", "B", "A"]


def test_long_games_are_not_penalized_by_short_sessions():
    long_game = game(genres=["RPG"], hours=100)
    with_limit = rank([long_game], [], Session(minutes=30))[0]
    assert with_limit.score == rank([long_game], [], Session())[0].score


def test_game_that_can_be_finished_tonight_gets_a_bonus():
    candidates = [game("A", hours=20), game("B", hours=20, played=19.5)]
    ranked = rank(candidates, [], Session(minutes=60))
    assert titles(ranked) == ["B", "A"]
    assert "terminar ainda hoje" in explain(ranked[0])


def test_rejection_is_a_mild_penalty():
    rejected = game("A")
    ranked = rank([rejected, game("B")], [], Session(rejected_ids={rejected.id}))
    assert titles(ranked) == ["B", "A"]

    favorite = game("A", ["Quebra-cabeça"])
    ranked = rank([favorite, game("B")], [], Session(mood="relaxar", rejected_ids={favorite.id}))
    assert titles(ranked) == ["A", "B"]


def test_explain_without_positive_factors():
    disliked = game("A", ["Tiro"])
    ranked = rank([disliked], [game("Doom", ["Tiro"], "dropped", 1)], Session())[0]
    assert ranked.score < 0
    assert "Doom" not in explain(ranked)


def test_ties_are_deterministic():
    candidates = [game("B"), game("A"), game("C")]
    assert titles(rank(candidates, [], Session())) == ["A", "B", "C"]


@pytest.mark.parametrize(
    ("mood", "expected"),
    [
        ("Com amigos", True),
        ("algo online com a galera", True),
        ("nada online hoje", False),
        ("relaxar", False),
        (None, False),
    ],
)
def test_wants_company(mood, expected):
    assert wants_company(mood) is expected


def test_endless_game_is_never_about_to_be_finished():
    almost = {"hours": 10, "played": 9.5}
    ranked = rank([game("CS2", status="endless", **almost)], [], Session(minutes=60))
    assert FactorKind.SESSION not in kinds(ranked[0])
