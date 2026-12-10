#!/usr/bin/env python3
"""
Claude Code PreToolUse hook: blocks "search smuggling".

Rejects WebSearch queries that contain a specific value (price, rate,
percentage, big-number shorthand), which usually means the model guessed
the answer and is searching for confirmation. Exit code 2 blocks the call
and sends the message on stderr back to Claude so it rewrites the query.

Install:
  1. Save to ~/.claude/hooks/block-search-smuggling.py
  2. Add to ~/.claude/settings.json:

  {
    "hooks": {
      "PreToolUse": [
        {
          "matcher": "WebSearch",
          "hooks": [
            { "type": "command",
              "command": "python3 \"$HOME/.claude/hooks/block-search-smuggling.py\"" }
          ]
        }
      ]
    }
  }
"""
import json
import re
import sys

PATTERNS = [
    (r"[$€£¥]\s?\d", "a currency amount"),
    (r"\b\d+(?:\.\d+)?\s?%", "a percentage"),
    (r"\b\d+(?:\.\d+)?\s?(?:k|K|M|B|million|billion|thousand)\b", "a size/amount figure"),
    (r"\b\d+(?:\.\d+)?\s?(?:/\s?hr|/\s?hour|per hour|an hour|hourly|/\s?session|per session)\b", "a rate"),
]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0  # never break the tool on malformed input

    query = str((payload.get("tool_input") or {}).get("query", ""))
    for pattern, label in PATTERNS:
        match = re.search(pattern, query)
        if match:
            sys.stderr.write(
                f'Search blocked: query contains {label} ("{match.group(0)}"). '
                "Do not put a guessed answer in a search query. "
                "Search for the data source instead (surveys, datasets, reports, "
                "directories, filings), collect the raw values, then compute. "
                "Rewrite the query without the number."
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
