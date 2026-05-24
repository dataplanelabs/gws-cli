"""Calendar subcommand: list upcoming events."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone

import click
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from gws_cli.auth import AuthError, load_credentials_from_env
from gws_cli.exit_codes import EXIT_AUTH, EXIT_ENV, EXIT_ERROR, EXIT_SCOPE


@click.group()
def calendar() -> None:
    """Google Calendar read commands."""


@calendar.command("list")
@click.option("--days", type=click.IntRange(1, 30), default=7, help="Lookahead window (1-30 days).")
@click.option(
    "--format", "out_format", type=click.Choice(["json", "text"]), default="json",
    help="Output format.",
)
def list_events(days: int, out_format: str) -> None:
    """List upcoming calendar events for the authed user."""
    try:
        creds = load_credentials_from_env()
    except AuthError as e:
        click.echo(json.dumps({"error": str(e)}), err=True)
        sys.exit(EXIT_ENV)

    try:
        service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        time_min = datetime.now(timezone.utc).isoformat()
        time_max = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        resp = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
            maxResults=250,
        ).execute()
    except RefreshError as e:
        # Refresh token rejected (revoked, expired, or invalid_client). Surface
        # exit 13 so the goclaw refresh worker / UI knows to prompt re-auth.
        click.echo(json.dumps({"error": "refresh token rejected", "detail": str(e)}), err=True)
        sys.exit(EXIT_AUTH)
    except HttpError as e:
        click.echo(json.dumps({"error": str(e), "status": e.resp.status}), err=True)
        if e.resp.status == 401:
            sys.exit(EXIT_AUTH)
        if e.resp.status == 403:
            sys.exit(EXIT_SCOPE)
        sys.exit(EXIT_ERROR)

    events = [_shape_event(e) for e in resp.get("items", [])]
    if out_format == "json":
        click.echo(json.dumps(events, default=str))
    else:
        for ev in events:
            click.echo(f"{ev['start']}  {ev['summary']}  ({len(ev.get('attendees', []))} attendees)")


def _shape_event(raw: dict) -> dict:
    """Project the Google event shape into our stable v0 contract.

    All string fields coerce to "" when absent (no nulls — README contract).
    Start/end may be either an ISO8601 datetime (timed events) or a YYYY-MM-DD
    date (all-day events).
    """
    start = (raw.get("start") or {})
    end = (raw.get("end") or {})
    return {
        "id": raw.get("id") or "",
        "summary": raw.get("summary") or "",
        "start": start.get("dateTime") or start.get("date") or "",
        "end": end.get("dateTime") or end.get("date") or "",
        "attendees": [
            {
                "email": a.get("email") or "",
                "response": a.get("responseStatus") or "",
            }
            for a in raw.get("attendees", [])
        ],
        "location": raw.get("location") or "",
        "htmlLink": raw.get("htmlLink") or "",
        "organizer_email": (raw.get("organizer") or {}).get("email") or "",
    }
