import json
from unittest.mock import patch

from click.testing import CliRunner
from google.auth.exceptions import RefreshError

from gws_cli.cli import main as gws


def _env(monkeypatch):
    monkeypatch.setenv("GWS_REFRESH_TOKEN", "r")
    monkeypatch.setenv("GWS_CLIENT_ID", "i")
    monkeypatch.setenv("GWS_CLIENT_SECRET", "s")


class _MessagesFake:
    """Stub for messages().list() and messages().get()."""

    def list(self, **_kwargs):
        class _Req:
            def execute(self):
                return {"messages": [{"id": "m1"}, {"id": "m2"}]}
        return _Req()

    def get(self, **kwargs):
        mid = kwargs["id"]
        class _Req:
            def execute(self):
                return {
                    "id": mid,
                    "threadId": "t-" + mid,
                    "snippet": "Hello",
                    "payload": {
                        "headers": [
                            {"name": "From", "value": f"sender-{mid}@x.com"},
                            {"name": "Subject", "value": "Subject-" + mid},
                            {"name": "Date", "value": "Sun, 25 May 2026 10:00:00 +0000"},
                        ]
                    },
                }
        return _Req()


def _users_fake():
    class _Users:
        def messages(self):
            return _MessagesFake()
    return _Users()


def test_gmail_search_json_output(monkeypatch):
    _env(monkeypatch)
    with patch("gws_cli.gmail.build") as mock_build:
        mock_build.return_value.users.return_value = _users_fake()
        runner = CliRunner()
        result = runner.invoke(gws, ["gmail", "search", "--query=is:unread", "--max-results=2", "--format=json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert len(payload) == 2
    assert payload[0]["id"] == "m1"
    assert payload[0]["from"] == "sender-m1@x.com"
    assert payload[0]["subject"] == "Subject-m1"
    assert payload[1]["id"] == "m2"


def test_gmail_search_text_output(monkeypatch):
    _env(monkeypatch)
    with patch("gws_cli.gmail.build") as mock_build:
        mock_build.return_value.users.return_value = _users_fake()
        runner = CliRunner()
        result = runner.invoke(gws, ["gmail", "search", "-q", "is:starred", "-n", "2", "--format=text"])
    assert result.exit_code == 0
    assert "Subject-m1" in result.output
    assert "Subject-m2" in result.output


def test_gmail_search_missing_query(monkeypatch):
    _env(monkeypatch)
    runner = CliRunner()
    result = runner.invoke(gws, ["gmail", "search"])
    assert result.exit_code != 0
    assert "Missing option" in result.output or "--query" in result.output


def test_gmail_search_refresh_token_revoked(monkeypatch):
    """RefreshError → exit 13 so goclaw knows to prompt re-auth."""
    _env(monkeypatch)
    def _raise(*_args, **_kwargs):
        raise RefreshError("invalid_grant: Token has been expired or revoked")

    class _RaisingMessages:
        def list(self, **_kwargs):
            class _Req:
                def execute(self_inner):
                    _raise()
            return _Req()

    class _Users:
        def messages(self):
            return _RaisingMessages()

    with patch("gws_cli.gmail.build") as mock_build:
        mock_build.return_value.users.return_value = _Users()
        runner = CliRunner()
        result = runner.invoke(gws, ["gmail", "search", "--query=anything"])
    assert result.exit_code == 13  # EXIT_AUTH
    assert "refresh token rejected" in result.output
