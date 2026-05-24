"""Exit codes — shared contract documented in README."""

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_ENV = 2
EXIT_AUTH = 13      # 401 OR RefreshError → re-auth needed
EXIT_SCOPE = 14     # 403 → user did not grant required scope
