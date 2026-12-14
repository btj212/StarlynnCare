#!/usr/bin/env python3
"""Retired entry point.

Oregon regulatory actions load from the portal with
scrapers/or_regulatory_actions_load.py. This file stays so an old caller
fails loudly. It does not read a CSV and it does not open a database.
"""

from __future__ import annotations

import sys


def main() -> None:
    print("RETIRED: use scrapers/or_regulatory_actions_load.py", file=sys.stderr)
    raise SystemExit(2)


if __name__ == "__main__":
    main()
