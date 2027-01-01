#!/bin/bash
# Runs on the Mac. Loads state reports for the California homes that wait for them.
# Publishes nothing. Works from a temporary copy, so the main folder is not changed.
set -euo pipefail
ROOT="/Users/blakejones/Developer/StarlynnCare"
PYTHON="/Library/Frameworks/Python.framework/Versions/3.13/bin/python3"
BRANCH="claude/unlisted-homes-check"
WORK="$(mktemp -d)/starlynncare"
git -C "$ROOT" fetch -q origin "$BRANCH"
git -C "$ROOT" worktree add -q --detach "$WORK" FETCH_HEAD
trap 'git -C "$ROOT" worktree remove --force "$WORK"' EXIT
DATABASE_URL="$(security find-generic-password -s starlynncare-database-url -a starlynncare -w)"
export DATABASE_URL
cd "$WORK"
"$PYTHON" -u scrapers/ccld_citations_ingest.py --unlisted --max-minutes 60
