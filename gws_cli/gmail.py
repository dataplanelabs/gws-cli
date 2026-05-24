"""Gmail subcommand: search messages by query."""
from __future__ import annotations

import json
import sys

import click
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from gws_cli.auth import AuthError, load_credentials_from_env
from gws_cli.exit_codes import EXIT_AUTH, EXIT_ENV, EXIT_ERROR, EXIT_SCOPE


@click.group()
def gmail() -> None:
    """Gmail read commands."""


@gmail.command("search")
@click.option("--query", "-q", required=True, help="Gmail search query (e.g. 'is:unread').")
@click.option(
    "--max-results", "-n", type=click.IntRange(1, 100), default=10,
    help="Maximum messages to fetch (1-100).",
)
@click.option(
    "--format", "out_format", type=click.Choice(["json", "text"]), default="json",
    help="Output format.",
)
def search_messages(query: str, max_results: int, out_format: str) -> None:
    """Search Gmail messages matching the query."""
    try:
        creds = load_credentials_from_env()
    except AuthError as e:
        click.echo(json.dumps({"error": str(e)}), err=True)
        sys.exit(EXIT_ENV)

    try:
        service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        list_resp = service.users().messages().list(
            userId="me", q=query, maxResults=max_results,
        ).execute()
        ids = [m["id"] for m in list_resp.get("messages", [])]
        messages = []
        for mid in ids:
            meta = service.users().messages().get(
                userId="me", id=mid, format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            messages.append(_shape_message(meta))
    except RefreshError as e:
        # See calendar.list_events — same re-auth exit-code semantics.
        click.echo(json.dumps({"error": "refresh token rejected", "detail": str(e)}), err=True)
        sys.exit(EXIT_AUTH)
    except HttpError as e:
        click.echo(json.dumps({"error": str(e), "status": e.resp.status}), err=True)
        if e.resp.status == 401:
            sys.exit(EXIT_AUTH)
        if e.resp.status == 403:
            sys.exit(EXIT_SCOPE)
        sys.exit(EXIT_ERROR)

    if out_format == "json":
        click.echo(json.dumps(messages, default=str))
    else:
        for m in messages:
            click.echo(f"{m['date']}  {m['from']}  {m['subject']}")


def _shape_message(raw: dict) -> dict:
    """Project the Gmail metadata shape into our stable v0 contract.

    Header names are case-folded — RFC 5322 §2.2 permits any case, and Gmail
    echoes the original MIME casing from the source message.
    """
    headers = {
        h["name"].lower(): h["value"]
        for h in (raw.get("payload") or {}).get("headers", [])
    }
    return {
        "id": raw.get("id") or "",
        "threadId": raw.get("threadId") or "",
        "from": headers.get("from", ""),
        "subject": headers.get("subject", ""),
        "date": headers.get("date", ""),
        "snippet": raw.get("snippet") or "",
    }
