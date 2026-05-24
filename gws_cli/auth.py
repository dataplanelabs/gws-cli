"""OAuth2 credential loading from env vars.

Reads GWS_REFRESH_TOKEN, GWS_CLIENT_ID, GWS_CLIENT_SECRET. The refresh token is
the per-operator credential (goclaw's secure_cli_user_credentials). client_id +
secret identify the goclaw GCP project (shared across tenants).

The CLI process exits after each invocation, so any in-memory access token
refresh by google-auth is discarded — no risk of racing with the goclaw
backend refresh worker that owns long-term refresh-token rotation.
"""
from __future__ import annotations

import os

from google.oauth2.credentials import Credentials

GOOGLE_TOKEN_URI = "https://oauth2.googleapis.com/token"


class AuthError(ValueError):
    """Raised when required env vars are missing or invalid."""


def _env_required(key: str) -> str:
    value = os.environ.get(key, "").strip()
    if not value:
        raise AuthError(f"missing required env var: {key}")
    return value


def load_credentials_from_env() -> Credentials:
    """Build google.oauth2.credentials.Credentials from env.

    No access_token is set so the first API call triggers an in-memory refresh.
    """
    refresh_token = _env_required("GWS_REFRESH_TOKEN")
    client_id = _env_required("GWS_CLIENT_ID")
    client_secret = _env_required("GWS_CLIENT_SECRET")
    token_uri = os.environ.get("GWS_TOKEN_URI", "").strip() or GOOGLE_TOKEN_URI

    return Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=token_uri,
        client_id=client_id,
        client_secret=client_secret,
    )


