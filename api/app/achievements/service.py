from collections import Counter
from math import inf

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.achievements.schemas import Achievement
from app.models import Game
from app.steam.client import AchievementCount, SteamAchievement, SteamClient

SECRET_NAME = "Conquista secreta"


class NoAchievements(Exception):
    """O jogo não tem conquistas ou não está vinculado à Steam."""


def refresh_counts(db: Session, client: SteamClient) -> None:
    """Atualiza a contagem de conquistas dos jogos vinculados à Steam. Não faz commit."""
    linked = Game.steam_app_id.is_not(None)
    counts = client.achievement_counts(db.scalars(select(Game.steam_app_id).where(linked)).all())
    # Lidos só depois da Steam, que demora: o jogo pode ter sido editado nesse meio-tempo.
    for game in db.scalars(select(Game).where(linked)):
        if game.steam_app_id in counts:
            _set_count(game, counts[game.steam_app_id])


def list_achievements(client: SteamClient, game: Game) -> list[Achievement]:
    """Desbloqueadas primeiro, da mais rara para a mais comum.

    As bloqueadas vêm depois, da mais comum para a mais rara: as próximas mais prováveis no topo.
    """
    if game.steam_app_id is None:
        raise NoAchievements
    every = client.all_achievements(game.steam_app_id)
    if not every:
        raise NoAchievements
    unlocked = client.unlocked_achievements(game.steam_app_id)
    locked = _without(every, unlocked)
    return [
        *(_to_unlocked(item) for item in sorted(unlocked, key=_rarest_first)),
        *(_to_locked(item) for item in sorted(locked, key=_most_common_first)),
    ]


def _set_count(game: Game, count: AchievementCount | None) -> None:
    unlocked, total = count or (None, None)
    if (game.achievements_unlocked, game.achievements_total) == (unlocked, total):
        return
    game.achievements_unlocked = unlocked
    game.achievements_total = total
    # Grava a data que já estava lá. Sem isto o onupdate poria o jogo em "Mexidos por último".
    flag_modified(game, "updated_at")


def _without(
    every: list[SteamAchievement], unlocked: list[SteamAchievement]
) -> list[SteamAchievement]:
    """As que faltam. As duas listas da Steam não têm um id em comum, só nome e ícone."""
    remaining = Counter((item.name, item.icon_url) for item in unlocked)
    locked = []
    for item in every:
        key = (item.name, item.icon_url)
        if remaining[key]:
            remaining[key] -= 1
        elif not item.archived:  # arquivada não pode mais ser obtida
            locked.append(item)
    return locked


def _rarest_first(item: SteamAchievement) -> float:
    return inf if item.global_percent is None else item.global_percent


def _most_common_first(item: SteamAchievement) -> float:
    return inf if item.global_percent is None else -item.global_percent


def _to_unlocked(item: SteamAchievement) -> Achievement:
    return Achievement(
        name=item.name,
        description=item.description,
        icon_url=item.icon_url,
        unlocked=True,
        hidden=item.hidden,
        global_percent=item.global_percent,
    )


def _to_locked(item: SteamAchievement) -> Achievement:
    # A Steam também esconde nome e ícone das secretas, que podem contar parte da história.
    return Achievement(
        name=SECRET_NAME if item.hidden else item.name,
        description=None if item.hidden else item.description,
        icon_url=None if item.hidden else item.locked_icon_url,
        unlocked=False,
        hidden=item.hidden,
        global_percent=item.global_percent,
    )
