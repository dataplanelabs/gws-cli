import pytest

from gws_cli.auth import AuthError, GOOGLE_TOKEN_URI, load_credentials_from_env


def _set_env(monkeypatch, **kwargs):
    for k in ("GWS_REFRESH_TOKEN", "GWS_CLIENT_ID", "GWS_CLIENT_SECRET", "GWS_TOKEN_URI"):
        monkeypatch.delenv(k, raising=False)
    for k, v in kwargs.items():
        monkeypatch.setenv(k, v)


def test_load_credentials_happy_path(monkeypatch):
    _set_env(
        monkeypatch,
        GWS_REFRESH_TOKEN="r-tok-abc",
        GWS_CLIENT_ID="cid",
        GWS_CLIENT_SECRET="csec",
    )
    creds = load_credentials_from_env()
    assert creds.refresh_token == "r-tok-abc"
    assert creds.client_id == "cid"
    assert creds.client_secret == "csec"
    assert creds.token is None  # forces in-memory refresh on first call
    assert creds.token_uri == GOOGLE_TOKEN_URI


def test_load_credentials_custom_token_uri(monkeypatch):
    _set_env(
        monkeypatch,
        GWS_REFRESH_TOKEN="r",
        GWS_CLIENT_ID="i",
        GWS_CLIENT_SECRET="s",
        GWS_TOKEN_URI="https://custom.example/token",
    )
    creds = load_credentials_from_env()
    assert creds.token_uri == "https://custom.example/token"


@pytest.mark.parametrize("missing", ["GWS_REFRESH_TOKEN", "GWS_CLIENT_ID", "GWS_CLIENT_SECRET"])
def test_load_credentials_missing_env(monkeypatch, missing):
    _set_env(
        monkeypatch,
        GWS_REFRESH_TOKEN="r",
        GWS_CLIENT_ID="i",
        GWS_CLIENT_SECRET="s",
    )
    monkeypatch.delenv(missing, raising=False)
    with pytest.raises(AuthError, match=f"missing required env var: {missing}"):
        load_credentials_from_env()


def test_load_credentials_blank_env_rejected(monkeypatch):
    _set_env(
        monkeypatch,
        GWS_REFRESH_TOKEN="   ",  # whitespace = missing
        GWS_CLIENT_ID="i",
        GWS_CLIENT_SECRET="s",
    )
    with pytest.raises(AuthError):
        load_credentials_from_env()
