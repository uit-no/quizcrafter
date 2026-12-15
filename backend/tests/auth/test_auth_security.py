"""Security tests for the Canvas OAuth flow and app JWT handling.

Covers the OAuth `state` check (login CSRF), the token in the redirect's URL
fragment, JWT revocation on logout, and 401 responses for unusable tokens.
"""

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, unquote, urlparse

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from src.auth.constants import OAUTH_STATE_COOKIE
from src.auth.models import User
from src.auth.utils import create_access_token
from src.config import settings


def _auth_header(user: User, **kwargs) -> dict[str, str]:
    token = create_access_token(
        subject=str(user.id), token_version=user.token_version, **kwargs
    )
    return {"Authorization": f"Bearer {token}"}


def _canvas_token_response() -> MagicMock:
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.json.return_value = {
        "access_token": "canvas-access",
        "refresh_token": "canvas-refresh",
        "expires_in": 3600,
        "user": {"id": 424242, "name": "OAuth Test User"},
    }
    return response


# --- OAuth state -----------------------------------------------------------


def test_login_sets_state_cookie_matching_redirect(client: TestClient):
    response = client.get("/auth/login/canvas", follow_redirects=False)

    assert response.status_code == 307
    state = parse_qs(urlparse(response.headers["location"]).query)["state"][0]
    set_cookie = response.headers["set-cookie"]
    assert f"{OAUTH_STATE_COOKIE}={state}" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "Path=/auth" in set_cookie
    assert "samesite=lax" in set_cookie.lower()


@pytest.mark.parametrize(
    ("query_state", "cookie_state"),
    [
        (None, None),  # no state at all
        ("attacker-state", None),  # callback the browser never started
        ("attacker-state", "browser-state"),  # mismatch
        (None, "browser-state"),  # state dropped from the callback
    ],
)
def test_callback_rejects_missing_or_mismatched_state(
    client: TestClient, query_state: str | None, cookie_state: str | None
):
    params = {"code": "some-code"}
    if query_state:
        params["state"] = query_state
    if cookie_state:
        client.cookies.set(OAUTH_STATE_COOKIE, cookie_state, path="/auth")

    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as token_post:
        response = client.get(
            "/auth/callback/canvas", params=params, follow_redirects=False
        )

    assert response.status_code == 307
    location = response.headers["location"]
    assert location.startswith(f"{settings.FRONTEND_HOST}/login?error=")
    assert "Invalid OAuth state" in unquote(location)
    assert "token=" not in location
    # The code is never exchanged with Canvas
    token_post.assert_not_called()


def test_callback_with_matching_state_returns_token_in_fragment(client: TestClient):
    client.cookies.set(OAUTH_STATE_COOKIE, "browser-state", path="/auth")

    with patch(
        "httpx.AsyncClient.post",
        new_callable=AsyncMock,
        return_value=_canvas_token_response(),
    ):
        response = client.get(
            "/auth/callback/canvas",
            params={"code": "good-code", "state": "browser-state"},
            follow_redirects=False,
        )

    assert response.status_code == 307
    location = urlparse(response.headers["location"])
    assert location.path == "/login/success"
    assert location.query == ""  # never in the query string
    token = parse_qs(location.fragment)["token"][0]

    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    assert payload["ver"] == 0
    assert "iat" in payload
    # The one-time state cookie is cleared
    assert f'{OAUTH_STATE_COOKIE}=""' in response.headers["set-cookie"]


# --- JWT validity ----------------------------------------------------------


def test_token_lifetime_default_is_eight_days():
    assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 60 * 24 * 8


def test_valid_token_is_accepted(client: TestClient, user: User):
    response = client.get("/users/me", headers=_auth_header(user))
    assert response.status_code == 200


@pytest.mark.parametrize(
    "token",
    [
        "not-a-jwt",
        jwt.encode({"sub": "x"}, "wrong-secret", algorithm="HS256"),
    ],
)
def test_invalid_token_returns_401(client: TestClient, token: str):
    response = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_expired_token_returns_401(client: TestClient, user: User):
    headers = _auth_header(user, expires_delta=timedelta(seconds=-1))
    response = client.get("/users/me", headers=headers)
    assert response.status_code == 401


def test_token_for_deleted_user_returns_401(
    client: TestClient, session: Session, user: User
):
    headers = _auth_header(user)
    session.delete(user)
    session.commit()

    response = client.get("/users/me", headers=headers)
    assert response.status_code == 401


def test_logout_revokes_previously_issued_tokens(
    client: TestClient, session: Session, user: User
):
    headers = _auth_header(user)
    other_device = _auth_header(user)

    with patch("httpx.AsyncClient.delete", new_callable=AsyncMock):
        response = client.delete("/auth/logout", headers=headers)
    assert response.status_code == 200

    session.refresh(user)
    assert user.token_version == 1
    # Every token issued before the logout is now rejected
    assert client.get("/users/me", headers=headers).status_code == 401
    assert client.get("/users/me", headers=other_device).status_code == 401
    # A token issued after the logout (a new login) works
    assert client.get("/users/me", headers=_auth_header(user)).status_code == 200
