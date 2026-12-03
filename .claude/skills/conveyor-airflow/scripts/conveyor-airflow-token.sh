#!/usr/bin/env bash
# Fetch a Conveyor access token for calling the Conveyor-managed Airflow REST API
# and the Conveyor REST API.
#
# Prints the bearer token to stdout on success. On failure prints a diagnostic to
# stderr and exits non-zero (3: missing tool, 4: not logged in).
#
# The Conveyor CLI caches a token in ~/.conveyor after an interactive
# `conveyor auth login`. This script reuses that cached token and refreshes it
# non-interactively when possible.
#
# Usage:
#   TOKEN="$(.claude/skills/conveyor-airflow/scripts/conveyor-airflow-token.sh)"
#   curl -H "Authorization: Bearer $TOKEN" "$AIRFLOW_BASE/api/v2/dags?limit=1"
#
# Notes:
# - Requires the `conveyor` CLI and `jq` on PATH.
# - The interactive login flow needs a real terminal (TTY). Agents running
#   without a TTY cannot complete `conveyor auth login`; a human must run it once
#   in a terminal in the same environment. After that, this script works
#   headlessly until the token expires and cannot be refreshed.
set -euo pipefail

err() { printf '%s\n' "$*" >&2; }

command -v conveyor >/dev/null 2>&1 || { err "conveyor CLI not found on PATH"; exit 3; }
command -v jq >/dev/null 2>&1 || { err "jq not found on PATH"; exit 3; }

extract_token() {
  # `conveyor auth get --quiet` prints JSON: {"refresh_token":"...","access_token":"..."}
  conveyor auth get --quiet 2>/dev/null | jq -er '.access_token // empty' 2>/dev/null
}

token="$(extract_token || true)"

if [ -z "${token:-}" ]; then
  # No usable cached token. Try a non-interactive refresh; this only succeeds if a
  # refresh token is present. It fails fast (no hang) when a TTY login is needed.
  conveyor auth get </dev/null >/dev/null 2>&1 || true
  token="$(extract_token || true)"
fi

if [ -z "${token:-}" ]; then
  err "Could not obtain a Conveyor access token."
  err "A human must authenticate once in a terminal in this environment:"
  err "  conveyor auth login"
  err "Then re-run. See .claude/skills/conveyor-airflow/SKILL.md for details."
  exit 4
fi

printf '%s\n' "$token"
