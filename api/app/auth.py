from functools import lru_cache
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings

# Só chaves assimétricas: aceitar HS256 permitiria forjar tokens com a chave pública.
ALGORITHMS = ["ES256", "RS256"]

bearer = HTTPBearer(auto_error=False)


def require_owner(
    settings: Annotated[Settings, Depends(get_settings)],
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> None:
    """Libera apenas o dono da biblioteca, autenticado pelo Supabase."""
    if not settings.auth_enabled:
        return
    if not credentials:
        raise _unauthorized("Faça login para continuar.")

    claims = _decode(credentials.credentials, settings.supabase_url.rstrip("/") + "/auth/v1")
    if str(claims.get("email", "")).casefold() != settings.owner_email.strip().casefold():
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Esta conta não tem acesso ao LHGames.")


def _decode(token: str, issuer: str) -> dict[str, Any]:
    try:
        key = _jwks_client(f"{issuer}/.well-known/jwks.json").get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            key,
            algorithms=ALGORITHMS,
            audience="authenticated",
            issuer=issuer,
            # Sem verify_iat: com o relógio daqui atrasado, um token recém-emitido viria "do futuro"
            # e seria recusado. Quem limita o uso do token é a assinatura e o exp.
            options={"require": ["exp", "aud", "iss"], "verify_iat": False},
        )
    except jwt.PyJWKClientConnectionError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Não foi possível verificar o login agora. Tente de novo em instantes.",
        ) from error
    except jwt.PyJWTError as error:
        raise _unauthorized("Sessão inválida ou expirada. Entre novamente.") from error


@lru_cache
def _jwks_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, timeout=10)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )
