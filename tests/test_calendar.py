import json
from unittest.mock import patch

from click.testing import CliRunner
from google.auth.exceptions import RefreshError

from gws_cli.cli import main as gws


def _env(monkeypatch):
    monkeypatch.setenv("GWS_REFRESH_TOKEN", "r")
    monkeypatch.setenv("GWS_CLIENT_ID", "i")
    monkeypatch.setenv("GWS_CLIENT_SECRET", "s")


def _fake_events_list(*_args, **_kwargs):
    class _Req:
        def execute(self):
            return {
                "items": [
                    {
                        "id": "ev1",
                        "summary": "Standup",
                        "start": {"dateTime": "2026-05-25T09:00:00Z"},
                        "end": {"dateTime": "2026-05-25T09:15:00Z"},
                        "attendees": [{"email": "a@x.com", "responseStatus": "accepted"}],
                        "location": "",
                        "htmlLink": "https://cal/x",
                        "organizer": {"email": "me@x.com"},
                    }
                ]
            }
    return _Req()


def test_calendar_list_json_output(monkeypatch):
    _env(monkeypatch)
    with patch("gws_cli.calendar.build") as mock_build:
        mock_build.return_value.events.return_value.list = _fake_events_list
        runner = CliRunner()
        result = runner.invoke(gws, ["calendar", "list", "--days=7", "--format=json"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert len(payload) == 1
    assert payload[0]["id"] == "ev1"
    assert payload[0]["summary"] == "Standup"
    assert payload[0]["attendees"] == [{"email": "a@x.com", "response": "accepted"}]
    assert payload[0]["organizer_email"] == "me@x.com"


def test_calendar_list_text_output(monkeypatch):
    _env(monkeypatch)
    with patch("gws_cli.calendar.build") as mock_build:
        mock_build.return_value.events.return_value.list = _fake_events_list
        runner = CliRunner()
        result = runner.invoke(gws, ["calendar", "list", "--format=text"])
    assert result.exit_code == 0
    assert "Standup" in result.output


def test_calendar_list_missing_env(monkeypatch):
    for k in ("GWS_REFRESH_TOKEN", "GWS_CLIENT_ID", "GWS_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    runner = CliRunner()
    result = runner.invoke(gws, ["calendar", "list"])
    assert result.exit_code == 2  # EXIT_ENV
    assert "missing required env var" in result.output


def test_calendar_list_refresh_token_revoked(monkeypatch):
    """RefreshError → exit 13 so goclaw knows to prompt re-auth."""
    _env(monkeypatch)
    def _raise(*_args, **_kwargs):
        raise RefreshError("invalid_grant: Token has been expired or revoked")
    with patch("gws_cli.calendar.build") as mock_build:
        mock_build.return_value.events.return_value.list.return_value.execute = _raise
        runner = CliRunner()
        result = runner.invoke(gws, ["calendar", "list"])
    assert result.exit_code == 13  # EXIT_AUTH
    assert "refresh token rejected" in result.output
