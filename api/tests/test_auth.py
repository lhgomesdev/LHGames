import json
import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

from app import auth
from app.config import Settings, get_settings

SUPABASE_URL = "https://projeto.supabase.co"
KEY = ec.generate_private_key(ec.SECP256R1())
CLAIMS = {"email": "Dono@Example.com", "aud": "authenticated", "iss": f"{SUPABASE_URL}/auth/v1"}


def make_token(key=KEY, algorithm="ES256", without=None, **claims) -> str:
    payload = CLAIMS | {"exp": time.time() + 60} | claims
    payload.pop(without, None)
    return jwt.encode(payload, key, algorithm=algorithm, headers={"kid": "k1"})


@pytest.fixture
def jwks(monkeypatch):
    """Troca só o download das chaves; o resto do PyJWKClient é o real."""
    public = json.loads(ECAlgorithm.to_jwk(KEY.public_key()))
    keys = {"keys": [public | {"kid": "k1", "use": "sig", "alg": "ES256"}]}
    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", lambda self: keys)


@pytest.fixture
def request_as(client):
    from app.main import app

    auth._jwks_client.cache_clear()
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, supabase_url=f"{SUPABASE_URL}/", owner_email="dono@example.com"
    )

    def _request(token=None):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        return client.get("/api/games", headers=headers)

    yield _request
    auth._jwks_client.cache_clear()


def test_login_disabled_locally(client):
    assert client.get("/api/games").status_code == 200


def test_owner_is_allowed_ignoring_email_case(request_as, jwks):
    assert request_as(make_token()).status_code == 200


def test_fresh_token_is_accepted_when_our_clock_is_behind(request_as, jwks):
    issued = time.time() + 70

    assert request_as(make_token(iat=issued, exp=issued + 3600)).status_code == 200


def test_missing_token_is_401(request_as):
    response = request_as()

    assert response.status_code == 401
    assert response.json()["detail"] == "Faça login para continuar."


@pytest.mark.parametrize("claims", [{"email": "outro@example.com"}, {"without": "email"}])
def test_other_accounts_are_403(request_as, jwks, claims):
    assert request_as(make_token(**claims)).status_code == 403


@pytest.mark.parametrize(
    "token",
    [
        "nem-é-jwt".encode().hex(),
        make_token(exp=time.time() - 60),
        make_token(without="exp"),
        make_token(aud="anon"),
        make_token(iss="https://outro.supabase.co/auth/v1"),
        make_token(key=ec.generate_private_key(ec.SECP256R1())),
        make_token(key="s" * 32, algorithm="HS256"),
    ],
    ids=["malformado", "expirado", "sem-exp", "audience", "issuer", "outra-chave", "hs256"],
)
def test_invalid_token_is_401(request_as, jwks, token):
    assert request_as(token).status_code == 401


def test_jwks_outage_is_503(request_as, monkeypatch):
    def fail(self):
        raise jwt.PyJWKClientConnectionError("sem rede")

    monkeypatch.setattr(jwt.PyJWKClient, "fetch_data", fail)

    assert request_as(make_token()).status_code == 503


def test_health_is_public(request_as, client):
    assert client.get("/api/health").status_code == 200
