from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: Literal["local", "production"] = "local"
    database_url: str = "sqlite:///./lhgames.db"
    cors_origins: str = "http://localhost:5173"

    # Login. Em `local`, sem SUPABASE_URL, a API aceita chamadas sem token.
    supabase_url: str = ""
    owner_email: str = ""

    # Sem credenciais da IGDB, o catálogo usa uma lista de exemplo.
    igdb_client_id: str = ""
    igdb_client_secret: str = ""

    # Importação da Steam. steam_id é o número de 17 dígitos do perfil.
    steam_api_key: str = ""
    steam_id: str = ""

    # Qualquer modelo do LiteLLM com suporte a tools, ex.: "gemini/gemini-3.5-flash-lite".
    ai_model: str = ""
    ai_api_key: str = ""

    @property
    def auth_enabled(self) -> bool:
        return bool(self.supabase_url)

    @property
    def igdb_enabled(self) -> bool:
        return bool(self.igdb_client_id and self.igdb_client_secret)

    @property
    def steam_enabled(self) -> bool:
        return bool(self.steam_api_key and self.steam_id)

    @property
    def ai_enabled(self) -> bool:
        return bool(self.ai_model and self.ai_api_key)

    @model_validator(mode="after")
    def require_auth(self) -> "Settings":
        if self.env == "production" and not self.supabase_url:
            raise ValueError("SUPABASE_URL é obrigatório em produção")
        if self.supabase_url and not self.owner_email:
            raise ValueError("OWNER_EMAIL é obrigatório quando o login está ativo")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
