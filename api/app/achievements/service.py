from sqlalchemy.orm import Session

from app.steam.client import SteamClient


def refresh_counts(db: Session, client: SteamClient) -> None:
    """Atualiza a contagem de conquistas dos jogos vinculados à Steam. Não faz commit."""
