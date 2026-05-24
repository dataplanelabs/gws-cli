"""Top-level Click entry point for the `gws` CLI."""
from __future__ import annotations

import click

from gws_cli import __version__
from gws_cli.calendar import calendar
from gws_cli.gmail import gmail


@click.group(help="""\
gws — read-only Google Workspace CLI.

Auth is read from env vars at runtime:
  GWS_REFRESH_TOKEN, GWS_CLIENT_ID, GWS_CLIENT_SECRET (required)
  GWS_TOKEN_URI (optional, defaults to Google's token endpoint)

Designed for goclaw secure_cli_run integration: each invocation gets fresh
credentials injected; the goclaw backend owns refresh-token rotation.
""")
@click.version_option(version=__version__, prog_name="gws")
def main() -> None:
    pass


main.add_command(calendar)
main.add_command(gmail)


if __name__ == "__main__":
    main()
